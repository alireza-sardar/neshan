"""Verify missing tour fields stay absent, while zero/false source facts remain."""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed

ROOT = Path(__file__).resolve().parent.parent


def card(key, **values):
    return {
        "id": key,
        "title": "تور آزمون " + key,
        "origins": [],
        "destinations": [],
        "duration": {},
        "listing_visibility": "unknown",
        "hotels": [],
        "prices": [],
        "exact_departure_dates": [],
        **values,
    }


def detail(**values):
    product = {
        "origin_options": [],
        "destination_stops": [],
        "duration": {},
        "listing_visibility": "unknown",
        "tour_type": "unknown",
        "guide_languages": [],
        "services": [],
        "itinerary": [],
        "documents": [],
    }
    return {
        "product": product,
        "variants": [],
        "departures": [],
        "hotels": [],
        "accommodation_options": [],
        "transport_options": [],
        "offers": [],
        "matching_offer_ids": [],
        **values,
    }


async def main():
    records = [
        card("empty"),
        card(
            "known",
            origins=["تهران"],
            duration={"days": 1},
            prices=[{"components_complete": True, "components": {"IRR": "0"}}],
        ),
        card(
            "partial",
            title="",
            destinations=["دبی"],
            prices=[{"components_complete": False, "components": {"USD": "50"}}],
        ),
    ]
    records.append(card("ordered",origins=["تهران"],destinations=["هوشی‌مین","دانانگ","هانوی","خلیج هالونگ (کروز)"],route_order_known=True))
    ordered = detail()
    ordered["product"].update(origin_options=[{"name":"تهران"}],destination_stops=[{"name":name} for name in records[-1]["destinations"]],route_order_known=True)
    empty = detail()
    empty['offers'] = [{'id': 'unknown-only', 'price_lines': [
        {'traveler_category': 'adult', 'components': [{'amount_status': 'unpriced'}]}]}]
    rich = detail()
    rich["product"].update(
        destination_stops=[{"name": "دبی"}],
        group_size_min=0,
        services=[
            {"description": None, "inclusion_status": "unknown"},
            {"description": "بیمهٔ سفر", "inclusion_status": "included"},
        ],
    )
    rich["departures"] = [
        {"start": {"iso_date": "2099-01-02"}, "end": {}, "remaining_capacity": 0},
        {"start": {}, "end": {}},
    ]
    rich["hotels"] = [
        {
            "id": "hotel",
            "name": "هتل آزمون",
            "amenities": {"wifi": False, "pool": None},
            "location": {},
            "review_count": 0,
        }
    ]
    rich["transport_options"] = [
        {
            "id": "transport",
            "segments": [{"mode": "unknown", "baggage_allowance": {"weight_kg": None}}],
        }
    ]
    rich["offers"] = [
        {
            "id": "offer",
            "price_lines": [
                {
                    "traveler_category": "child",
                    "age_min": 2,
                    "components": [
                        {
                            "amount_status": "known",
                            "amount_decimal": "0",
                            "currency_code": "USD",
                        }
                    ],
                },
                {
                    "traveler_category": "adult",
                    "components": [
                        {"amount_status": "unpriced", "original_amount_text": None}
                    ],
                },
            ],
            "price_components": [],
            "policies": {"refundability": "unknown"},
            "payment_policy": {"deposit_amount": {"amount_status": "unpriced"}},
        }
    ]
    rich["matching_offer_ids"] = ["offer"]
    details = {"empty": empty, "known": rich, "partial": detail(), "ordered": ordered}
    errors = []
    output = ROOT / "var/health/telegram-tours"
    with tempfile.TemporaryDirectory() as temp:
        server = TestServer(
            create_app(token=TOKEN, state_dir=temp, secure_cookies=False)
        )
        await server.start_server()
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(
                    executable_path="/usr/bin/google-chrome",
                    headless=True,
                    args=["--disable-dev-shm-usage"],
                )
                context = await browser.new_context(
                    viewport={"width": 390, "height": 844}
                )
                await context.route(
                    "https://telegram.org/**", lambda route: route.abort()
                )

                async def fixtures(route):
                    path = route.request.url.split("/api/tours/", 1)[1]
                    if path == "meta":
                        data = {
                            "record_count": len(records),
                            "listed_count": 0,
                            "origins": [],
                            "destinations": ["دبی"],
                            "nights": [],
                            "meal_plans": [],
                            "transport_modes": ["unknown", "flight"],
                            "observed_at": None,
                        }
                    elif path == "search":
                        data = {"total": len(records), "results": records}
                    else:
                        data = details[path]
                    await route.fulfill(json=data)

                await context.route("**/api/tours/**", fixtures)
                base = str(server.make_url("/")).rstrip("/")
                await context.request.post(
                    base + "/api/session", data={"init_data": signed()}
                )
                page = await context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                await page.goto(base + "#tours", wait_until="networkidle")
                await expect(page.locator(".tour-card")).to_have_count(len(records))
                expected_route="تهران ← هوشی‌مین ← دانانگ ← هانوی ← خلیج هالونگ (کروز)"
                await expect(page.locator(".tour-card[data-id=ordered] .tour-route")).to_have_text(expected_route)
                await page.locator(".tour-card[data-id=ordered] button").click()
                await expect(page.locator("#tour-detail .tour-route")).to_have_text(expected_route)
                assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                await page.screenshot(path=str(output / "ordered-route.png"))
                await page.locator("#tour-close").click()
                blank = page.locator(".tour-card[data-id=empty]")
                assert (
                    await blank.locator(
                        ".tour-meta,.tour-route,.tour-price,.tour-hotel"
                    ).count()
                    == 0
                )
                assert (
                    await page.locator(".tour-card[data-id=known] .tour-price").count()
                    == 1
                )
                assert (
                    "۰ تومان"
                    in await page.locator(".tour-card[data-id=known]").inner_text()
                )
                assert (
                    "۱ روز"
                    in await page.locator(".tour-card[data-id=known]").inner_text()
                )
                assert (
                    "مبدأ: تهران"
                    in await page.locator(".tour-card[data-id=known]").inner_text()
                )
                assert await page.locator(".tour-card[data-id=partial] h3").count() == 0
                assert (
                    "۵۰ دلار"
                    in await page.locator(".tour-card[data-id=partial]").inner_text()
                )
                assert (
                    await page.locator("#tour-transport option[value=unknown]").count()
                    == 0
                )
                await blank.locator("button").click()
                await expect(page.locator("#tour-detail .notice")).to_be_visible()
                assert (
                    await page.locator("#tour-detail .tour-detail-section").count() == 0
                )
                await page.locator("#tour-close").click()
                await page.locator(".tour-card[data-id=known] button").click()
                await page.locator(".tour-rate-table").wait_for()
                text = await page.locator("#tour-detail").inner_text()
                for unwanted in (
                    "نامشخص",
                    "نیاز به استعلام",
                    "نیاز به تأیید",
                    "unknown",
                    "undefined",
                    "null",
                    "؟",
                    "برگشت:",
                ):
                    assert unwanted not in text, (unwanted, text)
                assert "وای‌فای: ندارد" in text and "استخر:" not in text
                assert "ظرفیت ثبت‌شده در زمان گردآوری: ۰" in text
                assert "حداقل گروه: 0" in text
                assert "از ۲ سال" in text and "۰ دلار آمریکا" in text
                assert "بیمهٔ سفر" in text
                assert await page.locator(".tour-rate-table tr").count() == 2
                assert await page.locator("#tour-detail details").count() == 0
                assert (
                    await page.get_by_role(
                        "heading", name="حمل‌ونقل", exact=True
                    ).count()
                    == 0
                )
                assert (
                    await page.get_by_role(
                        "heading", name="صفحه و مدارک منبع", exact=True
                    ).count()
                    == 0
                )
                assert (
                    await page.locator(
                        "#tour-detail p:empty,#tour-detail .tour-facts:empty"
                    ).count()
                    == 0
                )
                await page.screenshot(path=str(output / "sparse-facts-detail.png"))
                await browser.close()
        finally:
            await server.close()
    assert not errors, errors
    report = {
        "passed": True,
        "console_errors": errors,
        "checks": [
            "absent card fields omitted",
            "empty detail sections omitted",
            "unknown enums omitted",
            "unknown rate rows omitted",
            "empty payment/policy collapsibles omitted",
            "one-sided age labels",
            "known zero price and capacity preserved",
            "explicit false amenity preserved",
            "known partial amount preserved",
            "no fabricated title",
            "all itinerary stops rendered in source order with arrows on card and detail",
            "ordered route fits mobile dialog",
        ],
    }
    (output / "empty-field-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)
    )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
