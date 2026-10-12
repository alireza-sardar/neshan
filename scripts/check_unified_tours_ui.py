"""Capture the real worktree backend in one owned operator-Chrome tab."""
import asyncio
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.async_api import async_playwright

from neshan_transport import BrowserLane
from travel_crawlers.core.browser import validate_cdp_url

CDP = validate_cdp_url("http://127.0.0.1:9339")
URL = "http://127.0.0.1:8790/#tours"
V1_URL = "http://127.0.0.1:8791/#tours"
OUT = Path("var/health/unified-tours-ui")


def contrast(a, b):
    def light(value):
        value = value.strip().lstrip("#")
        if len(value) == 3:
            value = "".join(c * 2 for c in value)
        parts = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        parts = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]
    x, y = sorted((light(a), light(b)), reverse=True)
    return round((x + .05) / (y + .05), 2)


async def main():
    OUT.mkdir(parents=True, exist_ok=True, mode=0o700)
    start, cpu = time.monotonic(), time.process_time()
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", CDP)
    observations = []
    navigations = 0
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(CDP)
            context = browser.contexts[0]
            existing = set(context.pages)
            page = await context.new_page()
            try:
                async def theme(mode):
                    await page.emulate_media(color_scheme=mode)
                    await page.wait_for_function("mode => document.documentElement.dataset.uiTheme === mode", arg=mode)
                    assert await page.locator("html").get_attribute("data-ui-theme") == mode

                async def visit(url=URL):
                    nonlocal navigations
                    await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    navigations += 1
                    await page.locator(".unified-card").first.wait_for(timeout=30000)

                await visit()
                assert await page.locator("#unified-form").count() == 1
                assert await page.locator("#tour-form").count() == 0
                assert await page.locator("#u-date-note").is_hidden()
                assert (await page.evaluate("async () => (await (await fetch('/api/me')).json()).features.tours_v2_enabled")) is True
                for width in (320, 390, 1280):
                    await page.set_viewport_size({"width": width, "height": 850})
                    for mode in ("light", "dark"):
                        await theme(mode)
                        await page.evaluate("window.scrollTo(0, 0)")
                        await page.screenshot(path=str(OUT / f"default-{width}-{mode}.png"))
                        data = await page.evaluate("""() => {
                          const root = getComputedStyle(document.documentElement);
                          const visible = [...document.querySelectorAll('#tours-view button')]
                            .filter(e => e.getClientRects().length && !e.disabled);
                          return {width:innerWidth, scrollWidth:document.documentElement.scrollWidth,
                            bg:root.getPropertyValue('--bg').trim(),surface:root.getPropertyValue('--surface').trim(),
                            text:root.getPropertyValue('--text').trim(),muted:root.getPropertyValue('--muted').trim(),
                            accent:root.getPropertyValue('--accent').trim(),
                            bodyFont:getComputedStyle(document.querySelector('.unified-card')).fontSize,
                            inputFont:getComputedStyle(document.querySelector('#u-destination')).fontSize,
                            cardCount:document.querySelectorAll('.unified-card').length,
                            minButtonHeight:Math.min(...visible.map(e=>e.getBoundingClientRect().height))};
                        }""")
                        data["theme"] = mode
                        data["contrast"] = {"text/surface": contrast(data["text"], data["surface"]),
                                            "muted/surface": contrast(data["muted"], data["surface"]),
                                            "accent/surface": contrast(data["accent"], data["surface"])}
                        observations.append(data)
                        assert data["scrollWidth"] <= width, data
                        assert data["minButtonHeight"] >= 44, data
                        assert min(data["contrast"].values()) >= 4.5, data
                        if width == 390:
                            cta = await page.locator(".unified-submit").bounding_box()
                            assert cta and cta["y"] + cta["height"] <= 844, cta

                await page.set_viewport_size({"width": 390, "height": 600})
                await theme("light")
                await page.locator(".unified-card").first.scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT / "results-390-light.png"))
                bar = await page.locator("#u-compact-bar").bounding_box()
                assert bar and bar["height"] <= 56 and bar["y"] >= 0, bar
                await page.locator(".unified-card").first.screenshot(path=str(OUT / "unknown-card-390-light.png"))
                await page.locator(".card-open").first.click()
                await page.locator("#tour-detail .detail-summary").wait_for()
                await page.screenshot(path=str(OUT / "detail-grouped-dates-390-light.png"))
                await page.locator("#tour-close").click()
                for mode in ("light", "dark"):
                    await theme(mode)
                    await page.locator("#u-advanced-open").click()
                    assert await page.locator(".facet-option input[type=checkbox]").count() == 0
                    await page.screenshot(path=str(OUT / f"filters-390-{mode}.png"))
                    await page.locator('[data-close="u-filters"]').click()
                await theme("light")
                await page.locator("#u-date-open").click()
                await page.screenshot(path=str(OUT / "calendar-390-light.png"))
                last = await page.locator("#u-cal-grid .calendar-day").last.bounding_box()
                footer = await page.locator("#u-calendar .sheet-footer").bounding_box()
                if last and footer and last["y"] + last["height"] > footer["y"]:
                    await page.locator("#u-cal-grid .calendar-day").last.scroll_into_view_if_needed()
                    last = await page.locator("#u-cal-grid .calendar-day").last.bounding_box()
                    assert last["y"] + last["height"] <= footer["y"] + 1, (last, footer)
                await page.screenshot(path=str(OUT / "calendar-last-week-390-light.png"))
                await page.locator('[data-close="u-calendar"]').click()
                unknown_state = quote(json.dumps({"agency_ids": ["tahagasht"], "date_from": "2099-01-01",
                                                  "include_on_request_dates": False, "match_mode": "relaxed"}))
                await page.goto("http://127.0.0.1:8790/#tours?state=" + unknown_state, wait_until="domcontentloaded")
                navigations += 1
                await theme("light")
                await page.locator(".unified-card").first.wait_for()
                assert await page.locator(".unified-card").first.get_by_text("تاریخ نامشخص").count()
                assert await page.locator(".unified-card").first.get_by_text("؟ تاریخ", exact=True).count()
                assert await page.locator("#u-compact-text bdi").count() == 3
                assert await page.locator("#u-compact-text bdi").nth(1).inner_text() == "۱۲ دی ۱۴۷۷"
                assert await page.locator("#u-date-note").inner_text() == "۱۲ دی ۱۴۷۷"
                await page.locator(".unified-card").first.scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT / "unknown-date-390-light.png"))
                await visit()
                await page.set_viewport_size({"width": 390, "height": 600})
                await theme("light")
                await page.locator("#u-agency-chips button").filter(has_text="طاهاگشت").click()
                await page.locator(".unified-card").first.wait_for()
                await page.locator(".unified-card").first.scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT / "tahagasht-filter-390-light.png"))
                await page.locator(".card-open").first.click()
                await page.locator("#tour-detail .detail-summary").wait_for()
                await page.screenshot(path=str(OUT / "detail-offers-390-light.png"))
                await page.locator(".unified-quote-form").wait_for(timeout=15000)
                assert "استعلام آنی" in await page.locator("#tour-detail .live-quote h3").inner_text()
                await page.locator(".unified-quote-form").scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT / "quote-form-390-light.png"))
                quote_requests = []

                async def sample_quote(route):
                    quote_requests.append(json.loads(route.request.post_data))
                    await route.fulfill(status=200, content_type="application/json", body=json.dumps({
                        "quote": {"status": "partial", "offers": [],
                                  "expires_at": "2026-10-12T14:42:51.435818+00:00"},
                        "hotels": [], "flights": [],
                    }))

                await page.route("**/api/tours/**/quote", sample_quote)
                await page.locator(".quote-date-open").click()
                dates = await page.evaluate("""() => {const today=new Date().toISOString().slice(0,10);return [UnifiedToursCore.shiftIso(today,11),UnifiedToursCore.shiftIso(today,14)];}""")
                for date in dates:
                    for _ in range(14):
                        if await page.locator(f'#u-cal-grid .calendar-day[data-iso="{date}"]').count():
                            break
                        await page.locator("#u-cal-next").click()
                    await page.locator(f'#u-cal-grid .calendar-day[data-iso="{date}"]').click()
                await page.locator("#u-cal-apply").click()
                await page.locator(".unified-quote-form button[type=submit]").click()
                await page.locator(".quote-output").get_by_text("اعتبار این نتیجه تا دوشنبه ۲۰ مهر ۱۴۰۵، ساعت ۱۸:۱۲ به وقت تهران است.").wait_for()
                assert quote_requests and quote_requests[0]["agency_id"] == "tahagasht"
                assert quote_requests[0]["origin"]["code_system"] == "IATA"
                assert "offer_id" not in quote_requests[0]
                await page.locator(".quote-output").scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT / "quote-expiry-fixture-390-light.png"))
                await page.unroute("**/api/tours/**/quote", sample_quote)
                await page.locator("#tour-close").click()
                empty_state = quote(json.dumps({"date_from": "2099-01-01", "date_to": "2099-01-03",
                                                "include_on_request_dates": False, "match_mode": "strict"}))
                await page.goto("http://127.0.0.1:8790/#tours?state=" + empty_state, wait_until="domcontentloaded")
                navigations += 1
                await theme("light")
                await page.locator("#u-empty").wait_for(state="visible")
                await page.screenshot(path=str(OUT / "empty-390-light.png"))
                await visit()
                await page.set_viewport_size({"width": 1280, "height": 850})
                await theme("light")
                for _ in range(7):
                    if await page.locator(".unified-card .offer-top").filter(has_text="طاهاگشت").count():
                        break
                    if await page.locator("#u-more").is_visible():
                        await page.locator("#u-more").evaluate("button => button.click()")
                        await page.wait_for_timeout(300)
                assert await page.locator(".unified-card .offer-top").filter(has_text="طاهاگشت").count()
                assert await page.evaluate("""() => [...document.querySelectorAll('.unified-card')]
                    .filter(card => card.querySelector('.offer-top')?.textContent.includes('طاهاگشت'))
                    .every(card => !card.querySelector('.offer-image'))""")
                await page.locator(".unified-card .offer-top").filter(has_text="طاهاگشت").first.scroll_into_view_if_needed()
                for image in await page.locator(".unified-card .offer-image").all():
                    box = await image.bounding_box()
                    assert box and box["height"] <= 140.5 and abs(box["width"] / box["height"] - 16 / 9) < .02, box
                await page.screenshot(path=str(OUT / "mixed-agencies-1280-light.png"))
                await page.set_viewport_size({"width": 390, "height": 600})
                await page.locator(".unified-card .offer-top").filter(has_text="طاهاگشت").first.evaluate(
                    "element => window.scrollTo(0, window.scrollY + element.closest('.unified-card').getBoundingClientRect().top - 280)")
                await page.screenshot(path=str(OUT / "mixed-agencies-390-light.png"))
                for mode, target in (("warning", "#u-warning"), ("stale", "#u-warning"),
                                     ("network_error", "#u-error")):
                    await page.goto(f"http://127.0.0.1:8790/?preview=1&demo={mode}#tours", wait_until="domcontentloaded")
                    navigations += 1
                    await theme("light")
                    await page.locator(target).wait_for(state="visible")
                    await page.locator(target).scroll_into_view_if_needed()
                    await page.screenshot(path=str(OUT / f"{mode}-fixture-390-light.png"))
                await page.goto("http://127.0.0.1:8790/?preview=1&demo=catalog_changed#tours", wait_until="domcontentloaded")
                navigations += 1
                await theme("light")
                await page.locator(".unified-card").first.wait_for()
                await page.locator("#u-more").evaluate("button => button.click()")
                await page.locator("#u-error").wait_for(state="visible")
                await page.locator("#u-error").scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT / "catalog-changed-fixture-390-light.png"))
                await page.goto("http://127.0.0.1:8790/?preview=1&demo=projection_rebuild_needed#tours", wait_until="domcontentloaded")
                navigations += 1
                await theme("light")
                await page.locator("#u-error").get_by_text("در حال به‌روزرسانی نتایج", exact=False).wait_for()
                await page.locator("#u-error").scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT / "projection-rebuild-fixture-390-light.png"))
                await page.goto(V1_URL, wait_until="domcontentloaded")
                navigations += 1
                await page.set_viewport_size({"width": 390, "height": 850})
                await page.emulate_media(color_scheme="light")
                assert await page.evaluate("matchMedia('(prefers-color-scheme: light)').matches")
                await page.locator("#tour-form").wait_for()
                assert await page.locator("#unified-form").count() == 0
                assert await page.locator('script[src="/assets/tours.js"]').count() == 1
                assert await page.locator('script[src="/assets/unified-tours.js"]').count() == 0
                assert (await page.evaluate("async () => (await (await fetch('/api/me')).json()).features.tours_v2_enabled")) is False
                await page.screenshot(path=str(OUT / "flag-off-v1-390-light.png"))
                print(json.dumps({"observations": observations, "navigations": navigations,
                    "elapsed_seconds": round(time.monotonic() - start, 3),
                    "cpu_seconds": round(time.process_time() - cpu, 3),
                    "vmhwm": next(x.strip() for x in Path("/proc/self/status").read_text().splitlines() if x.startswith("VmHWM")),
                    "preexisting_tab_count": len(existing),
                    "operator_tabs_preserved": all(not p.is_closed() for p in existing)}, ensure_ascii=False))
            finally:
                await page.close()
    finally:
        lane.close()


if __name__ == "__main__":
    asyncio.run(main())
