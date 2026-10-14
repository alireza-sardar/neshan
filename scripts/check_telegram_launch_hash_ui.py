"""Check a real signed Telegram launch in an owned, fresh operator-CDP context.

Run only for an authorized live deployment check. No pre-login, SDK shim, booking,
quote, Maps job access, trace or HAR. Never output signed fragments or raw errors.
"""
import asyncio
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from neshan_transport import BrowserLane
from playwright.async_api import async_playwright
from scripts.check_telegram_tours_public import authentication
from travel_crawlers.core.browser import validate_cdp_url

CDP = validate_cdp_url("http://127.0.0.1:9339")
OUT = ROOT / "var/health/telegram-launch-hash/verification.json"
ALLOWED = {
    ("GET", "/api/meta"), ("POST", "/api/session"), ("GET", "/api/me"),
    ("GET", "/api/tours/v2/meta"), ("POST", "/api/tours/v2/search"),
}


def launch_url(public_url, init_data):
    """The SDK parses the outer fragment, then the nested signed initData query."""
    parsed = urlsplit(public_url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.password or parsed.query or parsed.fragment):
        raise ValueError("Public URL must be HTTPS without credentials/query/fragment")
    return public_url.rstrip("/") + "/#" + urlencode({
        "tgWebAppData": init_data, "tgWebAppVersion": "8.0",
        "tgWebAppPlatform": "web", "tgWebAppThemeParams": "{}",
    })


def permitted(method, url, origin):
    parsed = urlsplit(url)
    return (f"{parsed.scheme}://{parsed.netloc}" == origin
            and not parsed.query and (method, parsed.path) in ALLOWED)


async def check_launch(browser, public_url, init_data, report):
    existing = [page for context in browser.contexts for page in context.pages]
    origin = urlsplit(public_url)
    origin = f"{origin.scheme}://{origin.netloc}"
    report["stage"] = "owned-context"
    context = await browser.new_context(viewport={"width": 390, "height": 844},
                                        color_scheme="light")
    statuses, counts = {}, {}
    try:
        async def guard(route):
            request = route.request
            path = urlsplit(request.url).path
            if not permitted(request.method, request.url, origin):
                # Avoid reading saved/job data, or any unrelated protected endpoint.
                await route.abort()
                return
            counts[path] = counts.get(path, 0) + 1
            if counts[path] > 1:  # One bootstrap/search attempt; no automatic retries.
                await route.abort()
                return
            await route.continue_()

        await context.route("**/api/**", guard)
        page = await context.new_page()
        def response_seen(response):
            request = response.request
            if permitted(request.method, response.url, origin):
                statuses.setdefault(urlsplit(response.url).path, []).append(response.status)
        page.on("response", response_seen)
        report["stage"] = "signed-navigation"
        await page.goto(launch_url(public_url, init_data), wait_until="domcontentloaded",
                        timeout=30000)
        report["stage"] = "sdk-and-login"
        await page.wait_for_function("""() => Boolean(window.Telegram?.WebApp?.initData)
          && document.getElementById('guest')?.hidden === true
          && document.querySelector('#unified-form')
          && document.getElementById('tours-tab')?.getAttribute('aria-disabled') === 'false'""",
                                     timeout=30000)
        report["stage"] = "unified-results"
        await page.locator("#tours-tab").click(timeout=5000)
        await page.locator(".unified-card").first.wait_for(timeout=15000)
        report.update(await page.evaluate("""() => ({
          init_data_present:Boolean(window.Telegram?.WebApp?.initData),
          guest_hidden:document.getElementById('guest')?.hidden === true,
          unified_rendered:document.querySelectorAll('#unified-form').length === 1,
          legacy_rendered:document.querySelectorAll('#tour-form').length > 0,
          card_count:document.querySelectorAll('.unified-card').length,
          tours_visible:document.getElementById('tours-view')?.hidden === false,
          boot_ready:document.body.dataset.bootTours === 'ready'
        })"""))
        if not (report["init_data_present"] and report["guest_hidden"]
                and report["unified_rendered"] and not report["legacy_rendered"]
                and report["card_count"] > 0 and report["tours_visible"]
                and report["boot_ready"]
                and all(statuses.get(path) == [200] for _, path in ALLOWED)):
            raise AssertionError("Signed-launch postconditions failed")
        report.update(passed=True, stage="complete")
    finally:
        report["api_statuses"] = statuses
        report["api_request_counts"] = counts
        try:
            await context.close()
        finally:
            report["operator_tabs_preserved"] = all(not page.is_closed() for page in existing)


async def run_check(public_url=None, signer=authentication, playwright=async_playwright,
                    lane_factory=BrowserLane):
    start, cpu = time.monotonic(), time.process_time()
    report = {"passed": False, "stage": "public-url", "width": 390,
              "scope": "real SDK; fresh owned context; one signed launch/search; no quote/booking/Maps"}
    lane = None
    try:
        public_url = public_url or json.loads((ROOT / "var/telegram/public-url.json").read_text())["url"]
        # Validate public input before acquiring the lane or signing.
        launch_url(public_url, "validation-only")
        report["public_url"] = public_url
        report["stage"] = "cdp-lane"
        lane = lane_factory(Path.home() / ".local/state/neshan-cdp", CDP)
        async with playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(CDP, timeout=10000)
            report["stage"] = "signing"
            init_data = signer()  # Existing authorized signer; never output its result.
            await asyncio.wait_for(check_launch(browser, public_url, init_data, report), timeout=45)
    except Exception as error:
        # Playwright navigation errors include the credential-bearing URL.
        # Record only class and current safe stage, never str(error)/tracebacks.
        report.update(passed=False, error_type=type(error).__name__)
    finally:
        if lane is not None:
            lane.close()
        report.update(elapsed_seconds=round(time.monotonic() - start, 2),
                      python_cpu_seconds=round(time.process_time() - cpu, 2),
                      python_peak_rss_kib=int(next(line for line in Path('/proc/self/status').read_text().splitlines()
                                                   if line.startswith('VmHWM:')).split()[1]),
                      memory_measurement="/proc/self/status VmHWM; Python only, not Chrome/driver")
    return report


if __name__ == "__main__":
    result = asyncio.run(run_check())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result["passed"] else 1)
