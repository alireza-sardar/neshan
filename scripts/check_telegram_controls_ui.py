"""Isolated UI check for Stop and browsing the real saved travel-agency list."""

import asyncio
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect

from google_maps_search import GoogleStore, prepare_options
from telegram_app import APP_STATE, crawl_options, create_app
from tests.test_telegram_app import TOKEN, result, signed

ROOT = Path(__file__).resolve().parent.parent


async def main():
    output = ROOT / "var/health/telegram-controls"
    output.mkdir(parents=True, exist_ok=True)
    errors, calls, cleanup = [], [], []
    connection = sqlite3.connect(ROOT / "var/telegram/miniapp.sqlite3")
    try:
        ident = connection.execute(
            "SELECT id FROM jobs WHERE city='tehran' AND query='آژانس مسافرتی' AND status='done' ORDER BY created DESC LIMIT 1"
        ).fetchone()[0]
    finally:
        connection.close()
    cached = json.loads((ROOT / "var/telegram" / (ident + ".json")).read_text())
    with tempfile.TemporaryDirectory() as temp:

        async def crawler(**options):
            calls.append(options["query"])
            if len(calls) == 2:
                return result()
            config, *_ = prepare_options(**crawl_options("tehran", options["query"]))
            writer = GoogleStore(options["checkpoint"], config, fresh=False)
            writer._upsert("test-place", result()["locations"][0], {"kind": "search"})
            writer.db.commit()
            options["progress"]({"phase": "discovery", "locations": 1, "actions": 1})
            try:
                await asyncio.Event().wait()
            finally:
                await asyncio.sleep(0.05)
                writer.close()
                cleanup.append(True)

        app = create_app(
            token=TOKEN, state_dir=temp, searcher=crawler, secure_cookies=False
        )
        jobs = app[APP_STATE]["jobs"]
        seed = jobs.submit(999, "tehran", "آژانس مسافرتی")[0]["job_id"]
        jobs.save_result(seed, cached)
        jobs.update(seed, status="done")
        jobs.publish_travel_agencies(jobs.get(seed))
        server = TestServer(app)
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
                base = str(server.make_url("/")).rstrip("/")
                await context.request.post(
                    base + "/api/session", data={"init_data": signed(1)}
                )
                page = await context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                await page.goto(base, wait_until="networkidle")
                await page.locator(".saved-search-option").wait_for()
                assert (
                    "آژانس مسافرتی"
                    in await page.locator(".saved-search-option").inner_text()
                )
                assert (
                    str(cached["count"]).translate(
                        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
                    )
                    in await page.locator(".saved-search-option").inner_text()
                )
                await page.screenshot(
                    path=str(output / "mobile-saved-option.png"), full_page=True
                )
                await page.set_viewport_size({"width": 320, "height": 740})
                assert await page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                )
                await page.locator(".saved-search-option").click()
                await expect(page.locator("#progress-heading")).to_have_text(
                    "نتایج ذخیره‌شده"
                )
                await expect(page.locator(".place")).to_have_count(20)
                assert not await page.locator("#stop-search").is_visible()
                assert not calls and jobs.quota(1)["search_count"] == 0
                assert "ذخیره‌شده" in await page.locator("#results-context").inner_text()
                await page.locator("#sort").select_option("nearby")
                await (
                    page.locator(".badge")
                    .filter(has_text="کیلومتر از مرکز شهر")
                    .first.wait_for()
                )
                await page.locator("#filter").fill("nomatch___")
                await expect(page.locator(".place")).to_have_count(0)
                await page.locator("#filter").fill("")
                await page.locator("#query").fill("آزمون توقف جست‌وجو")
                await page.locator("#submit").click()
                await page.locator("#stop-search").wait_for()
                await expect(page.locator(".place")).to_have_count(1)
                assert await page.locator(".saved-search-option").is_disabled()
                await page.screenshot(
                    path=str(output / "mobile-stop-streaming.png"), full_page=True
                )
                await page.locator("#stop-search").click()
                await page.locator("#progress.finished").wait_for()
                await expect(page.locator("#submit")).to_be_enabled()
                assert not await page.locator("#stop-search").is_visible()
                assert await page.locator(".place").count() == 1
                assert cleanup == [True]
                assert jobs.quota(1)["search_count"] == 1
                await page.screenshot(
                    path=str(output / "mobile-stopped.png"), full_page=True
                )
                await page.locator("#query").fill("عبارت بعدی")
                await page.locator("#submit").click()
                await expect(page.locator("#progress-heading")).to_have_text(
                    "نتایج جست‌وجو آماده است"
                )
                assert calls == ["آزمون توقف جست‌وجو", "عبارت بعدی"]
                assert jobs.quota(1)["search_count"] == 2
                await page.locator(".saved-search-option").click()
                await expect(page.locator("#progress-heading")).to_have_text(
                    "نتایج ذخیره‌شده"
                )
                assert jobs.quota(1)["search_count"] == 2
                await page.set_viewport_size({"width": 1100, "height": 850})
                await page.screenshot(path=str(output / "desktop-saved.png"))
                await context.close()
                await browser.close()
        finally:
            await server.close()
    assert not errors, errors
    report = {
        "passed": True,
        "saved_results": cached["count"],
        "console_errors": errors,
        "checks": [
            "saved option at query input",
            "320px no overflow",
            "cached result ranking and filter without crawl/quota",
            "Stop during streaming",
            "collected result preserved",
            "cleanup before replacement search",
            "next term immediately accepted",
            "quota retained",
            "desktop saved results",
        ],
        "data": "real saved travel-agency list; isolated fixture crawl and user identities only",
    }
    (output / "ui-verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)
    )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
