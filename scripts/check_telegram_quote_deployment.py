"""Scoped authenticated deployment check; emits only public aggregate facts."""

import asyncio
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.check_telegram_tours_public import authentication


async def browser_ui():
    """Render production controls without another upstream inventory request."""
    from playwright.async_api import async_playwright
    from neshan_transport import BrowserLane
    from travel_crawlers.core.browser import validate_cdp_url

    cdp = validate_cdp_url("http://127.0.0.1:9339")
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", cdp)
    url = json.loads((ROOT / "var/telegram/public-url.json").read_text())["url"]
    errors = []
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(cdp)
            operator_context = browser.contexts[0]
            operator_pages = list(operator_context.pages)
            context = await browser.new_context(viewport={"width": 390, "height": 844})
            try:
                await context.route("https://telegram.org/**", lambda route: route.abort())
                login = await context.request.post(url + "/api/session", data={"init_data": authentication()}, headers={"Origin": url})
                assert login.status == 200
                page = await context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                await page.goto(url + "/#tours", wait_until="networkidle")
                await page.locator(".tour-card").first.wait_for()
                await page.locator("#tour-query").fill("تکسیم هیل")
                async with page.expect_response(lambda r: "/api/tours/search" in r.url):
                    await page.locator("#tour-submit").click()
                await page.locator(".tour-card button").first.click()
                await page.locator(".tour-quote-form").wait_for()
                assert await page.locator(".tour-quote-form input[type=date]").count() == 2
                for width in [320, 390, 1280]:
                    await page.set_viewport_size({"width": width, "height": 844})
                    assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                assert not errors
                assert all(p in operator_context.pages for p in operator_pages), "Pre-existing browser tabs changed during the check"
                report = {"passed": True, "checked_at": datetime.now(timezone.utc).isoformat(),
                          "widths": [320, 390, 1280], "quote_form_rendered": True,
                          "quote_submissions": 0, "operator_tabs_preserved": True, "page_errors": 0}
                target = ROOT / "var/health/tahagasht-live-quotes/deployment-ui.json"
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                target.write_text(json.dumps(report, indent=2)); os.chmod(target, 0o600)
                print(json.dumps(report))
            finally:
                await context.close()
    finally:
        lane.close()


async def main():
    url = json.loads((ROOT / "var/telegram/public-url.json").read_text())["url"]
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "checks": []}
    async with ClientSession(timeout=ClientTimeout(total=180)) as client:
        async def call(method, path, expected=200, **kwargs):
            async with client.request(method, url + path, **kwargs) as response:
                assert response.status == expected, (path, response.status)
                return await response.json()

        health = await call("GET", "/api/health")
        assert health["ready"] and health["worker"] and health["bot"] == "polling"
        report["checks"].append("public HTTPS health, worker and bot")
        await call("GET", "/api/tours/meta", expected=401)
        await call("POST", "/api/tours/unknown/quote", expected=401, json={})
        await call("POST", "/api/session", json={"init_data": authentication()}, headers={"Origin": url})
        before = await call("GET", "/api/me")
        headers = {"Origin": url, "X-CSRF-Token": before["csrf"]}
        meta = await call("GET", "/api/tours/meta")
        assert meta["current_only"] and meta["record_count"] > 0
        report["current_offers"] = meta["record_count"]
        result = await call("POST", "/api/tours/search", json={"query": "تکسیم هیل"}, headers=headers)
        assert result["total"] == 1, "Expected one current hotel-specific source package"
        tour_id = result["results"][0]["id"]
        detail = await call("POST", "/api/tours/" + tour_id, json={}, headers=headers)
        assert detail["live_quote"]["supported"]
        origin = detail["live_quote"]["origins"][0]
        today = datetime.now(timezone.utc).date()
        body = {"start_date": (today + timedelta(days=2)).isoformat(),
                "end_date": (today + timedelta(days=5)).isoformat(),
                "origin": {"code": origin["code"], "code_system": "IATA"},
                "party": {"travelers": [{"id": "a", "category": "adult"},
                                        {"id": "b", "category": "adult"}]},
                "nationality": "IR", "requested_currency": "IRR"}
        path = "/api/tours/" + tour_id + "/quote"
        await call("POST", path, expected=403, json=body)
        await call("POST", "/api/tours/unknown/quote", expected=404, json=body, headers=headers)
        report["checks"].append("session authentication, CSRF and inactive tour gates")
        started = time.monotonic()
        response = await call("POST", path, json=body, headers=headers)
        quote = response["quote"]
        assert quote["status"] in {"success", "partial"}, quote["errors"]
        assert quote["offers"] and response["hotels"] and response["flights"]
        assert quote["requires_confirmation"] and quote["complete_total"] is None
        assert datetime.fromisoformat(quote["expires_at"]) > datetime.fromisoformat(quote["observed_at"])
        for offer in quote["offers"]:
            assert "extra_attributes" not in offer
            live = offer["live_details"]
            assert live["hotel"]["constraint_match"] and live["nights"] == 3 and live["rooms_count"] == 1
            assert len(offer["price_components"]) == 2
            assert all(p["charge_basis"] == "per_booking" for p in offer["price_components"])
        assert "hotelCodeContext" not in json.dumps(response) and "bookingData" not in json.dumps(response)
        report["quote"] = {"status": quote["status"], "offers": len(quote["offers"]),
                           "hotels": len(response["hotels"]), "flights": len(response["flights"]),
                           "observed_at": quote["observed_at"], "expires_at": quote["expires_at"],
                           "elapsed_seconds": round(time.monotonic() - started, 3), "errors": quote["errors"]}
        cached = await call("POST", path, json=body, headers=headers)
        assert cached["cached"] and cached["quote"]["observed_at"] == quote["observed_at"]
        report["checks"].append("real tagged hotel, rooms, exact flight dates, price bases, expiry and reused cache")
        after = await call("GET", "/api/me")
        assert before["search_count"] == after["search_count"]
        report["checks"].append("Maps quota unchanged")
        for asset in ["tours.js", "tours.css"]:
            async with client.get(url + "/assets/" + asset) as r:
                assert r.status == 200
                content = await r.read()
                assert hashlib.sha256(content).digest() == hashlib.sha256((ROOT / "telegram_web/assets" / asset).read_bytes()).digest()
        report["checks"].append("public quote assets match checkout")
    report["passed"] = True
    output = ROOT / "var/health/tahagasht-live-quotes/deployment.json"
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    os.chmod(output, 0o600)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ui-only", action="store_true", help="Render controls in attached Chrome without another live quote")
    args = parser.parse_args()
    asyncio.run(browser_ui() if args.ui_only else main())
