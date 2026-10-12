"""Check the isolated unified quote form in one owned operator-Chrome tab."""

import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.async_api import async_playwright

from neshan_transport import BrowserLane
from travel_crawlers.core.browser import validate_cdp_url


CDP = validate_cdp_url("http://127.0.0.1:9339")
URL = "http://127.0.0.1:8790/#tours"
OUT = Path("var/health/unified-tours-polish")


async def main():
    OUT.mkdir(parents=True, exist_ok=True, mode=0o700)
    start = time.monotonic()
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", CDP)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(CDP)
            context = browser.contexts[0]
            preexisting = set(context.pages)
            page = await context.new_page()
            requests = []
            try:
                await page.set_viewport_size({"width": 390, "height": 844})
                for mode in ("light", "dark"):
                    await page.emulate_media(color_scheme=mode)
                    await page.goto(URL, wait_until="domcontentloaded", timeout=30000)
                    await page.locator(".unified-card").first.wait_for(timeout=30000)
                    await page.wait_for_function("mode => document.documentElement.dataset.uiTheme === mode", arg=mode)
                    assert await page.locator(".brand .source").is_hidden()
                    await page.locator("#map-tab").click()
                    assert await page.locator(".brand .source").is_visible()
                    assert await page.locator(".brand .source").inner_text() == "Google Maps"
                    await page.locator("#tours-tab").click()
                    assert await page.locator(".brand .source").is_hidden()
                    await page.locator("#u-agency-chips button").filter(has_text="طاهاگشت").click()
                    await page.locator(".unified-card").first.wait_for()
                    await page.locator(".card-open").first.click()
                    form = page.locator(".unified-quote-form")
                    await form.wait_for(timeout=15000)
                    assert await form.locator("input[type=date]").count() == 0
                    assert await form.locator(".quote-adults").first.input_value() == "۲"
                    original_hash = await page.evaluate("location.hash")
                    await form.locator(".quote-date-open").click()
                    assert await page.locator("#u-calendar-title").inner_text() == "تاریخ رفت و برگشت"
                    assert await page.locator("#u-cal-apply").is_disabled()
                    assert await page.locator("#u-cal-grid .calendar-day:disabled").count() > 0
                    dates = await page.evaluate("""() => {
                      const today=new Date().toISOString().slice(0,10);
                      return [UnifiedToursCore.shiftIso(today,11),UnifiedToursCore.shiftIso(today,14)];
                    }""")
                    for date in dates:
                        for _ in range(14):
                            if await page.locator(f'#u-cal-grid .calendar-day[data-iso="{date}"]').count():
                                break
                            await page.locator("#u-cal-next").click()
                        day = page.locator(f'#u-cal-grid .calendar-day[data-iso="{date}"]')
                        assert await day.count() == 1 and await day.is_enabled()
                        await day.click()
                    assert await page.locator("#u-cal-apply").is_enabled()
                    await page.screenshot(path=str(OUT / f"quote-calendar-390-{mode}.png"))
                    await page.locator("#u-cal-apply").click()
                    assert await form.locator('input[name="start_date"]').input_value() == dates[0]
                    assert await form.locator('input[name="end_date"]').input_value() == dates[1]
                    assert await page.evaluate("location.hash") == original_hash
                    assert "تا" in await form.locator(".quote-date-note").inner_text()
                    await form.locator(".quote-adults").first.fill("3")
                    assert await form.locator(".quote-adults").first.input_value() == "۳"
                    await form.locator(".quote-adults").first.fill("٣")
                    assert await form.locator(".quote-adults").first.input_value() == "۳"
                    await form.locator(".quote-adults").first.scroll_into_view_if_needed()
                    await page.screenshot(path=str(OUT / f"quote-form-390-{mode}.png"))
                    await form.screenshot(path=str(OUT / f"quote-form-full-390-{mode}.png"))

                    async def quote_response(route):
                        requests.append(json.loads(route.request.post_data))
                        await route.fulfill(status=200, content_type="application/json", body=json.dumps({
                            "quote": {"status": "partial", "offers": []}, "hotels": [], "flights": []
                        }))

                    await page.route("**/api/tours/**/quote", quote_response)
                    await form.locator('button[type="submit"]').click()
                    await page.locator(".quote-output").get_by_text("بخشی از نتیجه نیازمند تأیید است.").wait_for()
                    request = requests[-1]
                    assert request["start_date"] == dates[0] and request["end_date"] == dates[1]
                    assert len(request["party"]["travelers"]) == 3
                    assert len(request["party"]["rooms"]) == 1
                    assert request["agency_id"] == "tahagasht" and "offer_id" not in request
                    await page.unroute("**/api/tours/**/quote", quote_response)
                    await page.locator("#tour-close").click()
                print(json.dumps({"screenshots": [str(p) for p in sorted(OUT.glob("*.png"))],
                                  "quote_requests_intercepted": len(requests),
                                  "operator_tabs_preserved": all(not p.is_closed() for p in preexisting),
                                  "elapsed_seconds": round(time.monotonic() - start, 2)}, ensure_ascii=False))
            finally:
                await page.close()
    finally:
        lane.close()


if __name__ == "__main__":
    asyncio.run(main())
