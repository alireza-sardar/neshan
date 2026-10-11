"""Exercise the actual Mini App UI against an isolated, labelled fake crawler."""

import asyncio
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright

from google_maps_ranking import rank_result
from telegram_app import APP_STATE, create_app
from tests.test_telegram_app import TOKEN, result, signed

ROOT = Path(__file__).resolve().parent.parent


async def main():
    output = ROOT / "var/health/telegram-ui"
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    calls = []
    with tempfile.TemporaryDirectory() as temporary:
        app = None

        async def fake(**kwargs):
            calls.append(
                {"city_bounds": str(kwargs["bounds"]), "query": kwargs["query"]}
            )
            data = result()
            data["locations"][0].update(
                title="کافه آزمایشی برای بررسی رابط",
                address="داده نمایشی فقط برای آزمون رابط",
                reviews=[
                    {
                        "author_name": "کاربر آزمایشی",
                        "rating": 5,
                        "original_text": "متن نظر آزمایشی",
                    }
                ],
                opening_hours=[{"day": "Thursday", "hours": ["09:00–23:00"]}],
            )
            data = rank_result(data)
            ident = Path(kwargs["checkpoint"]).stem
            app[APP_STATE]["jobs"].save_result(ident, data)
            kwargs["progress"](
                {"phase": "discovery", "actions": 1, "locations": 1, "pending_tiles": 2}
            )
            await asyncio.sleep(1.5)
            kwargs["progress"](
                {
                    "phase": "enrichment",
                    "actions": 3,
                    "locations": 1,
                    "pending_tiles": 2,
                }
            )
            await asyncio.sleep(1.5)
            return data

        app = create_app(
            token=TOKEN, state_dir=temporary, searcher=fake, secure_cookies=False
        )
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
                    viewport={"width": 390, "height": 844}, device_scale_factor=1
                )
                page = await context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                # Loading the SDK is external and unneeded for this server-authenticated UI check.
                await page.route("https://telegram.org/**", lambda route: route.abort())
                base = str(server.make_url("/")).rstrip("/")
                login = await context.request.post(
                    base + "/api/session", data={"init_data": signed()}
                )
                assert login.status == 200
                await page.goto(base, wait_until="networkidle")
                await page.locator("#submit:not([disabled])").wait_for()
                assert "کسب" not in await page.locator("body").inner_text()
                assert await page.locator("footer>div").all_text_contents() == [
                    "داده ها از اطلاعات عمومی گوگل مپ گردآوری می‌شوند.",
                    "توسعه داده شود توسط: علیرضا",
                ]
                assert "۵ از ۵" in await page.locator("#quota").inner_text()
                await page.screenshot(
                    path=str(output / "mobile-form.png"), full_page=True
                )
                await page.set_viewport_size({"width": 320, "height": 700})
                assert await page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                )
                label = await page.locator(".button-label").bounding_box()
                icon = await page.locator(".button-icon").bounding_box()
                assert icon["x"] + icon["width"] <= label["x"]
                await page.screenshot(
                    path=str(output / "narrow-form.png"), full_page=True
                )
                await page.locator("#other-city").click()
                await page.locator("#other-input").fill("Paris")
                assert await page.locator("#other-panel .notice").is_visible()
                await page.locator("#other-city").click()
                await page.locator("#query").fill("کافه با نام دقیق مورد نظر")
                await page.locator("#submit").click()
                await page.locator(".place").wait_for()
                assert await page.locator("#progress").is_visible()
                assert await page.locator("#submit").is_disabled()
                assert "۴ از ۵" in await page.locator("#quota").inner_text()
                heading = await page.locator(".progress-copy").bounding_box()
                radar = await page.locator(".radar").bounding_box()
                elapsed = await page.locator(".elapsed").bounding_box()
                assert heading["x"] + heading["width"] <= radar["x"]
                assert elapsed["x"] + elapsed["width"] <= heading["x"]
                assert await page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                )
                await page.screenshot(
                    path=str(output / "mobile-streaming.png"), full_page=True
                )
                await page.locator("#progress.finished").wait_for()
                assert not await page.locator("#progress-note").is_visible()
                assert await page.locator("#progress-note").inner_text() == ""
                assert calls[0]["query"] == "کافه با نام دقیق مورد نظر"
                await page.locator(".place summary").click()
                await page.wait_for_selector(".review-card")
                assert await page.get_by_text(
                    "متن نظر آزمایشی", exact=True
                ).is_visible()
                assert not await page.locator('a[href^="javascript:"]').count()
                await page.locator("#sort").select_option("nearby")
                await (
                    page.locator(".badge")
                    .filter(has_text="کیلومتر از مرکز شهر")
                    .wait_for()
                )
                await page.screenshot(
                    path=str(output / "mobile-results.png"), full_page=True
                )
                assert not await page.locator("#download").count()
                me = await (await context.request.get(base + "/api/me")).json()
                denied = await context.request.get(
                    base + f"/api/jobs/{me['last_job_id']}/download"
                )
                assert denied.status == 403
                assert (await denied.json())["error"] == "demo_download_disabled"
                await page.reload(wait_until="networkidle")
                await page.wait_for_selector(".place")
                assert await page.locator("#submit").is_disabled()
                await page.set_viewport_size({"width": 1280, "height": 900})
                await page.screenshot(
                    path=str(output / "desktop-results.png"), full_page=True
                )
                assert await page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                )
                # Simulate an exhausted durable quota in this isolated server only.
                jobs = app[APP_STATE]["jobs"]
                jobs.db.execute("UPDATE users SET search_count=5,next_at=0 WHERE id=1")
                jobs.db.commit()
                await page.set_viewport_size({"width": 320, "height": 700})
                await page.reload(wait_until="networkidle")
                await page.get_by_text("سقف جست‌وجو تکمیل شد", exact=True).wait_for()
                assert await page.locator("#submit").is_disabled()
                assert "۵ نوبت" in await page.locator("#quota").inner_text()
                assert await page.locator(".place").is_visible()
                assert not await page.locator("#download").count()
                assert await page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth"
                )
                await page.screenshot(
                    path=str(output / "narrow-quota-exhausted.png"), full_page=True
                )
                await context.close()
                guest = await browser.new_page(viewport={"width": 390, "height": 844})
                await guest.route(
                    "https://telegram.org/**", lambda route: route.abort()
                )
                await guest.goto(base, wait_until="networkidle")
                assert await guest.locator("#guest").is_visible()
                assert await guest.locator("#submit").is_disabled()
                await guest.screenshot(
                    path=str(output / "mobile-guest.png"), full_page=True
                )
                await browser.close()
        finally:
            await server.close()
    assert not errors, errors
    report = {
        "ok": True,
        "console_errors": errors,
        "checks": [
            "390px mobile form",
            "320px text and icon separation",
            "exact two-line footer and location assistant copy",
            "remaining lifetime quota and exhausted button after reload",
            "successful completion note removed",
            "unsupported city message",
            "literal query passthrough",
            "streaming cards during loading",
            "cooldown button",
            "full details",
            "unsafe URL rejected",
            "offline nearby ranking",
            "demo download button absent and direct download blocked",
            "reload restores results",
            "desktop layout",
            "guest cannot search",
        ],
        "data": "isolated fake records; never served publicly",
    }
    (output / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2)
    )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
