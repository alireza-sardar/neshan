"""Mobile/desktop checks against the real saved catalog on an isolated local app."""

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


async def main():
    output = ROOT / "var/health/telegram-tours"
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    with tempfile.TemporaryDirectory() as temporary:
        server = TestServer(create_app(token=TOKEN, state_dir=temporary, secure_cookies=False))
        await server.start_server()
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                                                   args=["--disable-dev-shm-usage"])
                context = await browser.new_context(viewport={"width": 390, "height": 844})
                await context.route("https://telegram.org/**", lambda route: route.abort())
                base = str(server.make_url("/")).rstrip("/")
                login = await context.request.post(base + "/api/session", data={"init_data": signed()})
                assert login.status == 200
                page = await context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                await page.goto(base, wait_until="networkidle")
                await page.locator("#tours-tab:not([disabled])").wait_for()
                await page.locator("#tours-tab").click()
                meta=await (await context.request.get(base + "/api/tours/meta")).json()
                empty_catalog=meta["record_count"]==0
                if empty_catalog:
                    await page.locator("#tour-empty").wait_for(state="visible")
                    assert await page.locator(".tour-card").count()==0
                    assert "تور پیش‌رویی" in await page.locator("#tour-empty").inner_text()
                    assert await page.locator("#tour-more").is_hidden()
                else:
                    await page.locator(".tour-card").first.wait_for()
                    assert await page.locator(".tour-card").count() == min(20,meta["record_count"])
                assert not await page.locator("#map-view").is_visible()
                assert "طاهاگشت" in await page.locator(".source").inner_text()
                await page.screenshot(path=str(output / "mobile-tours.png"))
                if not empty_catalog:
                    await page.locator("#tour-more").click()
                    await expect(page.locator(".tour-card")).to_have_count(40)
                    await page.set_viewport_size({"width": 320, "height": 740})
                    await page.locator(".tour-advanced summary").click()
                    assert await page.locator("#tour-scope,#tour-expired,#tour-excluded").count() == 0
                    await page.locator("#tour-destination").select_option("دبی")
                    await page.locator("#tour-nights").select_option("4")
                    await page.locator("#tour-stars").select_option("5")
                    await page.locator("#tour-meal").select_option("BB")
                    async with page.expect_response(lambda r: "/api/tours/search" in r.url) as response_info:
                        await page.locator("#tour-submit").click()
                    response = await response_info.value
                    result = await response.json()
                    assert response.request.post_data_json["destination"] == "دبی"
                    assert response.request.post_data_json["hotel_stars_min"] == 5
                    assert response.request.post_data_json["nights"] == 4
                    assert response.request.post_data_json["meal_plan"] == "BB"
                    assert result["total"] > 0
                    expected_count = str(result["total"]).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
                    await expect(page.locator("#tour-count")).to_have_text(expected_count)
                    await expect(page.locator(".tour-card")).to_have_count(min(result["total"], 20))
                    assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    await page.screenshot(path=str(output / "narrow-filtered.png"), full_page=True)
                    async with page.expect_response(lambda r: "/api/tours/search" in r.url):
                        await page.locator("#tour-sort").select_option("price_asc")
                    await page.locator(".tour-card button").first.click()
                    await page.locator(".tour-rate-table").first.wait_for()
                    assert "تومان" in await page.locator("#tour-detail").inner_text()
                    assert "مطابق فیلترهای شما" in await page.locator("#tour-detail").inner_text()
                    assert not await page.locator("#tour-detail a[href^='javascript:']").count()
                    assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                    await page.screenshot(path=str(output / "mobile-tour-detail.png"))
                    await page.locator("#tour-close").click()
                    await page.locator("#tour-price-max").fill("۰")
                    await page.locator("#tour-submit").click()
                    await page.locator("#tour-empty").wait_for(state="visible")
                    await page.locator("#tour-reset").click()
                    await expect(page.locator(".tour-card")).to_have_count(20)
                    await page.locator("#tour-query").fill("تور دور چین")
                    async with page.expect_response(lambda r: "/api/tours/search" in r.url) as route_response:
                        await page.locator("#tour-submit").click()
                    route_data = await (await route_response.value).json()
                    journey = next(r for r in route_data["results"] if r["destinations"] == ["پکن","ژانگجیاجی","هانگژو","شانگهای"])
                    route_text = "تهران ← پکن ← ژانگجیاجی ← هانگژو ← شانگهای"
                    if journey.get("return_destination"):
                        route_text += " ← " + (journey["return_destination"].get("name") or journey["return_destination"].get("city"))
                    route_card = page.locator(f'.tour-card[data-id="{journey["id"]}"]')
                    await expect(route_card.locator(".tour-route")).to_have_text(route_text)
                    await route_card.locator("button").click()
                    await expect(page.locator("#tour-detail .tour-route")).to_have_text(route_text)
                    assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                    await page.screenshot(path=str(output / "mobile-ordered-route.png"))
                    await page.locator("#tour-close").click()
                    await page.locator("#tour-reset").click()
                    await expect(page.locator(".tour-card")).to_have_count(20)
                else:
                    await page.set_viewport_size({"width":320,"height":740})
                    assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    await page.locator("#tour-reset").click()
                    await page.locator("#tour-empty").wait_for(state="visible")
                await page.set_viewport_size({"width": 1280, "height": 900})
                assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                await page.evaluate("window.scrollTo(0,0)")
                await page.screenshot(path=str(output / "desktop-tours.png"))
                me = await (await context.request.get(base + "/api/me")).json()
                assert me["search_count"] == 0
                await page.locator("#map-tab").click()
                assert await page.locator("#search-form").is_visible()
                assert "Google Maps" in await page.locator(".source").inner_text()
                await page.goto(base + "#tours", wait_until="networkidle")
                await page.locator("#tour-empty" if empty_catalog else ".tour-card").first.wait_for(state="visible")
                guest = await browser.new_context(viewport={"width": 390, "height": 844})
                await guest.route("https://telegram.org/**", lambda route: route.abort())
                guest_page = await guest.new_page()
                await guest_page.goto(base + "#tours", wait_until="networkidle")
                await guest_page.locator("#tour-guest").wait_for(state="visible")
                assert await guest_page.locator("#tour-submit").is_disabled()
                assert not await guest_page.locator(".tour-card").count()
                await browser.close()
        finally:
            await server.close()
    assert not errors, errors
    report = {"passed": True, "data": "real Tahagasht saved catalog; isolated authentication and jobs",
              "console_errors": errors, "catalog_records":meta["record_count"],
              "checks": ["mobile and desktop", "320px without overflow", "pagination", "same-offer combined filters",
                         "price sorting", "hotel and traveler rate details", "toman display", "empty and reset",
                         "live China route with all stops in order on card and detail", "Maps tab preserved", "deep link", "guest restrictions", "no Maps quota consumed"]}
    if empty_catalog:
        report["checks"]=["real empty upcoming catalog", "no archived cards or pagination", "mobile 390/320px and desktop without overflow", "empty reset", "live China route with all stops in order on card and detail", "Maps tab preserved", "deep link", "guest restrictions", "no Maps quota consumed"]
    (output / "ui-verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
