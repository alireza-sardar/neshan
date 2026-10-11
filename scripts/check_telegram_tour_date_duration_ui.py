"""Isolated UI regression for saved Kusadasi variants and date provenance."""

import asyncio
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed
from travel_crawlers.catalog import DEFAULT_CATALOG
from travel_crawlers.miniapp import public_data

ROOT = Path(__file__).resolve().parent.parent


def saved_detail():
    # Read compact projections only, avoiding full bundles/raw source payloads.
    with sqlite3.connect(Path(DEFAULT_CATALOG).resolve().as_uri() + "?mode=ro", uri=True) as db:
        row = db.execute("SELECT id,data_json FROM products WHERE canonical_url=?",
                         ("https://www.tahagasht.com/tours/item/kusadasi-iran-air-tour-6n",)).fetchone()
        if not row:
            raise RuntimeError("Saved Kusadasi regression record is unavailable")
        key, encoded = row
        data = {"product": public_data(json.loads(encoded)), "matching_offer_ids": []}
        for table in ["variants", "departures", "hotels", "accommodation_options", "transport_options", "offers"]:
            data[table] = [public_data(json.loads(r[0])) for r in db.execute(
                "SELECT data_json FROM " + table + " WHERE tour_id=?", (key,))]
        data["matching_offer_ids"] = [o["id"] for o in data["offers"]]
        return data


def mechanism_detail():
    data = {"product": {"services": [], "itinerary": [], "documents": [],
                        "duration": {"original_text": "۶ شب و ۷ روز"}},
            "hotels": [], "accommodation_options": [], "transport_options": [],
            "offers": [], "matching_offer_ids": []}
    data["variants"] = [
        {"duration": {"original_text": "6  شب و 7 روز"}},
        {"duration": {"original_text": "٦ شب و ٧ روز"}},
        {"duration": {"nights": 4, "days": 5}},
        {"duration": {"nights": 4, "days": 5}},
        {"name": "ویژه", "duration": {"nights": 6, "days": 7}},
        {"name": "ویژه", "duration": {"original_text": "6 شب و 7 روز"}},
    ]
    data["departures"] = [
        {"start_window": [{"iso_date": "2026-09-23", "value_status": "derived",
                            "original_text": "پاییز ۱۴۰۵",
                            "conversion_method": "published month/season window boundary; not an exact departure"},
                           {"iso_date": "2026-12-21", "value_status": "derived",
                            "original_text": "پاییز ۱۴۰۵",
                            "conversion_method": "published month/season window boundary; not an exact departure"}]},
        {"start": {"original_text": "۲۰ دی", "year_known": False}},
        {"start": {"iso_date": "2026-10-14", "value_status": "derived"},
         "end": {"iso_date": "2026-10-20", "value_status": "derived",
                 "original_text": "۲۸ مهر ۱۴۰۵", "conversion_method": "jdatetime.togregorian"}},
    ]
    return data


async def main():
    real = saved_detail()
    assert len(real["variants"]) > 1
    assert all(v["duration"]["nights"] == 6 and v["duration"]["days"] == 7 for v in real["variants"])
    details = {"saved": real, "mechanisms": mechanism_detail()}
    records = [{"id": key, "title": "تور کوش آداسی" if key == "saved" else "آزمون تاریخ",
                "duration": {}, "prices": [], "origins": [], "destinations": []} for key in details]
    errors = []
    output = ROOT / "var/health/telegram-tours/date-duration"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        server = TestServer(create_app(token=TOKEN, state_dir=temp, secure_cookies=False,
                                      catalog_db=Path(temp) / "unused-catalog.sqlite3"))
        await server.start_server()
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                                                   args=["--disable-dev-shm-usage"])
                context = await browser.new_context(viewport={"width": 390, "height": 844})
                await context.route("https://telegram.org/**", lambda route: route.abort())

                async def fixtures(route):
                    path = route.request.url.split("/api/tours/", 1)[1]
                    if path == "meta":
                        data = {"record_count": 2, "origins": [], "destinations": [], "nights": [],
                                "meal_plans": [], "transport_modes": []}
                    elif path == "search":
                        data = {"total": 2, "results": records}
                    else:
                        data = details[path]
                    await route.fulfill(json=data)

                await context.route("**/api/tours/**", fixtures)
                base = str(server.make_url("/")).rstrip("/")
                login = await context.request.post(base + "/api/session", data={"init_data": signed()})
                assert login.status == 200
                page = await context.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                await page.goto(base + "#tours", wait_until="networkidle")
                await page.locator('.tour-card[data-id="saved"] button').click()
                await page.locator("#tour-detail .tour-rate-table").first.wait_for()
                general = page.locator("#tour-detail .tour-detail-section").filter(has=page.get_by_role("heading", name="دربارهٔ سفر", exact=True))
                assert (await general.inner_text()).count("۶ شب و ۷ روز") == 1
                await expect(general.locator("li")).to_have_count(0)
                dates = page.locator("#tour-detail .tour-detail-section").filter(has=page.get_by_role("heading", name="زمان‌های حرکت و برگشت", exact=True))
                text = await dates.inner_text()
                assert "تبدیل از تاریخ شمسی منبع" in text
                assert "برآورد بر اساس تعداد شب؛ زمان پرواز تأیید نشده" in text
                source = real["departures"][0]["start"]["original_text"]
                assert text.count("زمان اعلام‌شده در منبع: " + source) == 1
                assert "محاسبه‌شده" not in text
                hotels = page.locator("#tour-detail .tour-detail-section").filter(has=page.get_by_role("heading", name="هتل‌ها و اقامت", exact=True))
                offers = page.locator("#tour-detail .tour-detail-section").filter(has=page.get_by_role("heading", name="گزینه‌های قیمت و شرایط", exact=True))
                await expect(hotels.locator(":scope > .tour-choice")).to_have_count(len(real["hotels"]))
                await expect(offers.locator(":scope > .tour-choice")).to_have_count(len(real["offers"]))
                await page.screenshot(path=str(output / "kusadasi-mobile.png"))
                await page.locator("#tour-close").click()
                await page.locator('.tour-card[data-id="mechanisms"] button').click()
                await expect(general.locator("li")).to_have_count(2)
                await expect(general.locator("li").nth(0)).to_have_text("۴ شب و ۵ روز")
                await expect(general.locator("li").nth(1)).to_have_text("ویژه · ۶ شب و ۷ روز")
                text = await dates.inner_text()
                assert "مرز بازهٔ اعلام‌شده؛ تاریخ حرکت دقیق نیست" in text
                assert text.count("زمان اعلام‌شده در منبع: پاییز ۱۴۰۵") == 1
                assert "حرکت: ۲۰ دی" in text
                assert "برگرفته از اطلاعات منبع؛ نیازمند تأیید" in text
                assert text.count("زمان اعلام‌شده در منبع: ۲۸ مهر ۱۴۰۵") == 1
                for width, height in [(320, 740), (1280, 900)]:
                    await page.set_viewport_size({"width": width, "height": height})
                    assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                assert (await (await context.request.get(base + "/api/me")).json())["search_count"] == 0
                await browser.close()
        finally:
            await server.close()
    assert not errors, errors
    report = {"passed": True, "saved_variant_count": len(real["variants"]), "console_errors": errors,
              "checks": ["saved Kusadasi duration once", "all saved hotel/offer choices retained",
                         "named and different durations retained", "localized duplicates removed",
                         "Jalali conversion and estimated return distinct", "source schedule text once",
                         "window boundaries not exact departure", "yearless and unknown mechanisms preserved",
                         "mobile/desktop no overflow", "no Maps quota used"]}
    (output / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
