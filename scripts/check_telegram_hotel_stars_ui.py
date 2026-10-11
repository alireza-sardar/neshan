"""Inspect hotel rating bidi/wrapping with compact saved data and mixed-name fixtures."""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from check_telegram_tour_date_duration_ui import ROOT, saved_detail
from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed


async def main():
    before = "--before" in sys.argv
    real = saved_detail()
    names = ["PINE BAY HOLIDAY RESORT", "هتل ساحلی پنج ستاره", "هتل DoubleTree by Hilton کوش‌آداسی",
             "هتل بدون درجه", "هتل بدون ستاره", "VeryLongHotelNameWithoutSpaces" * 4]
    stars = [5, 4, 4.5, None, 0, 5]
    fixture = {"product": {"duration": {}, "services": [], "itinerary": [], "documents": []},
               "variants": [], "departures": [], "accommodation_options": [],
               "transport_options": [], "offers": [], "matching_offer_ids": [],
               "hotels": [{"id": str(i), "name": name, "star_rating": star}
                          for i, (name, star) in enumerate(zip(names, stars))]}
    details = {"saved": real, "mixed": fixture}
    cards = [{"id": key, "title": "تور کوش آداسی" if key == "saved" else "نام‌های فارسی و انگلیسی",
              "duration": {}, "prices": [], "origins": [], "destinations": [],
              "hotels": [{"name": h["name"], "stars": h.get("star_rating")} for h in data["hotels"]]}
             for key, data in details.items()]
    output = ROOT / "var/health/telegram-tours/hotel-stars"
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    with tempfile.TemporaryDirectory() as temp:
        server = TestServer(create_app(token=TOKEN, state_dir=temp, secure_cookies=False,
                                      catalog_db=Path(temp) / "unused.sqlite3"))
        await server.start_server()
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                                                   args=["--disable-dev-shm-usage"])
                context = await browser.new_context(viewport={"width": 390, "height": 844})
                await context.route("https://telegram.org/**", lambda route: route.abort())

                async def fixtures(route):
                    key = route.request.url.split("/api/tours/", 1)[1]
                    data = {"record_count": 2} if key == "meta" else {"total": 2, "results": cards} if key == "search" else details[key]
                    await route.fulfill(json=data)

                await context.route("**/api/tours/**", fixtures)
                base = str(server.make_url("/")).rstrip("/")
                assert (await context.request.post(base + "/api/session", data={"init_data": signed()})).status == 200
                page = await context.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                await page.goto(base + "#tours", wait_until="networkidle")
                await page.locator('.tour-card[data-id="mixed"]').wait_for()
                prefix = "before" if before else "after"
                await page.locator("#tour-cards").screenshot(path=str(output / (prefix + "-cards.png")))
                for key in details:
                    await page.locator(f'.tour-card[data-id="{key}"] button').click()
                    hotels = page.locator("#tour-detail .tour-detail-section").filter(
                        has=page.get_by_role("heading", name="هتل‌ها و اقامت", exact=True))
                    await hotels.locator("h4").first.wait_for()
                    await hotels.screenshot(path=str(output / (prefix + "-" + key + ".png")))
                    if not before:
                        expected = sum(h.get("star_rating") is not None for h in details[key]["hotels"])
                        await expect(hotels.locator(".tour-star-rating")).to_have_count(expected)
                        if key == "mixed":
                            await expect(hotels.locator("h4").nth(3).locator(".tour-star-rating")).to_have_count(0)
                            await expect(hotels.locator("h4").nth(4).get_by_role("img", name="۰ ستاره", exact=True)).to_have_count(1)
                            await expect(hotels.locator("h4").nth(2).get_by_role("img", name="۴٫۵ ستاره", exact=True)).to_have_count(1)
                            for i, name in enumerate(names):
                                await expect(hotels.locator("h4").nth(i).locator("bdi")).to_have_text(name)
                        for theme in ["light", "dark"]:
                            await page.emulate_media(color_scheme=theme)
                            for width in [320, 390, 1280]:
                                await page.set_viewport_size({"width": width, "height": 900})
                                geometry = await hotels.locator(".tour-star-rating").evaluate_all("""ratings => ratings.map(r => {
                                    const n=r.querySelector('.tour-star-count').getBoundingClientRect();
                                    const s=r.querySelector('.tour-star-icon').getBoundingClientRect();
                                    return {order:n.right<=s.left, gap:s.left-n.right,
                                            aligned:Math.abs((n.top+n.bottom-s.top-s.bottom)/2)<1,
                                            digits:/^[۰-۹٫٬]+$/.test(r.querySelector('.tour-star-count').textContent)};
                                })""")
                                assert all(g["order"] and 0 < g["gap"] < 8 and g["aligned"] and g["digits"] for g in geometry), geometry
                                assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                                assert await page.locator("#tour-dialog").evaluate("d=>d.scrollWidth<=d.clientWidth")
                            if key == "mixed":
                                await page.set_viewport_size({"width": 320, "height": 900})
                                await hotels.screenshot(path=str(output / ("after-mixed-320-" + theme + ".png")))
                    await page.locator("#tour-close").click()
                if not before:
                    for theme in ["light", "dark"]:
                        await page.emulate_media(color_scheme=theme)
                        for width in [320, 390, 1280]:
                            await page.set_viewport_size({"width": width, "height": 900})
                            await expect(page.locator('.tour-card[data-id="mixed"] .tour-star-rating')).to_have_count(3)
                            assert await page.locator(".tour-card .tour-star-rating").evaluate_all("""rs=>rs.every(r=>{
                                const n=r.querySelector('.tour-star-count').getBoundingClientRect(),s=r.querySelector('.tour-star-icon').getBoundingClientRect();
                                return n.right<=s.left && Math.abs(n.top-s.top)<1 && Math.abs(n.bottom-s.bottom)<1;
                            })""")
                            assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    await page.set_viewport_size({"width": 390, "height": 844})
                    await page.emulate_media(color_scheme="light")
                    await page.locator("#tour-cards").screenshot(path=str(output / "after-cards.png"))
                assert (await (await context.request.get(base + "/api/me")).json())["search_count"] == 0
                await browser.close()
        finally:
            await server.close()
    assert not errors, errors
    report = {"passed": True, "mode": prefix, "saved_hotel_count": len(real["hotels"]), "console_errors": errors,
              "checks": ["saved Kusadasi and mixed-language hotel rendering", "Persian digits and count/star geometry",
                         "320/390/1280px light/dark layout", "long name wrapping", "missing/zero/fractional stars",
                         "accessible labels", "unchanged names", "no horizontal overflow", "no Maps quota used"] if not before else ["before screenshots captured"]}
    (output / (prefix + "-verification.json")).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
