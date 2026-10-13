"""Owned-tab CDP boot checks and before/after controlled cold-cache timelines."""
import argparse
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.async_api import async_playwright
from neshan_transport import BrowserLane
from travel_crawlers.core.browser import validate_cdp_url

URL = "http://127.0.0.1:8793"
OUT = Path("var/health/boot-loading")
CDP = validate_cdp_url("http://127.0.0.1:9339")
INSTRUMENT = """(() => {
  window.__bootTimeline={};
  const record=()=>{
    const t=window.__bootTimeline,tab=document.getElementById('tours-tab');
    if(tab&&!tab.disabled&&!tab.hasAttribute('aria-disabled')&&!t.buttonActive)t.buttonActive=performance.now();
    if(tab&&tab.getAttribute('aria-disabled')==='false'&&!t.buttonActive)t.buttonActive=performance.now();
    if(document.querySelector('#u-kind-chips button')&&!t.tabUsable)t.tabUsable=performance.now();
    if(document.querySelector('.unified-card')&&!t.firstResults)t.firstResults=performance.now();
  };
  new MutationObserver(record).observe(document,{subtree:true,childList:true,attributes:true});
})();"""


async def main(runs, states):
    OUT.mkdir(parents=True, exist_ok=True)
    start, cpu = time.monotonic(), time.process_time()
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", CDP)
    observations, defects, state_observations = [], [], []
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(CDP)
            context = browser.contexts[0]
            existing = set(context.pages)
            page = await context.new_page()
            try:
                page.on("pageerror", lambda error: defects.append(str(error)))
                await page.set_viewport_size({"width": 390, "height": 844})
                await page.add_init_script(INSTRUMENT)
                async def tap_tours():
                    # Locator.click waits on aria-disabled; a real tap must still open the boot panel.
                    box = await page.locator("#tours-tab").bounding_box()
                    await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                # Establish only the disposable loopback preview session.
                await context.request.get(URL + "/")
                cdp = await context.new_cdp_session(page)
                await cdp.send("Network.enable")
                await cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
                await cdp.send("Network.emulateNetworkConditions", {
                    "offline": False, "latency": 400, "downloadThroughput": 187500,
                    "uploadThroughput": 75000, "connectionType": "cellular3g"})
                await page.emulate_media(color_scheme="light")
                for run in range(runs):
                    for version in ("before", "after"):
                        await page.goto(URL + f"/benchmark/{version}?case=normal#tours", wait_until="commit")
                        await page.wait_for_function("() => window.__bootTimeline.firstResults > 0", timeout=45000)
                        data = await page.evaluate("""() => ({...window.__bootTimeline,
                          firstPaint:performance.getEntriesByName('first-paint')[0]?.startTime,
                          firstContentfulPaint:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,
                          marks:performance.getEntriesByType('mark').filter(x=>x.name.startsWith('miniapp:')).map(x=>({name:x.name,ms:x.startTime})),
                          resources:performance.getEntriesByType('resource').filter(x=>new URL(x.name).origin===location.origin).map(x=>({path:new URL(x.name).pathname,start:x.startTime,end:x.responseEnd,bytes:x.decodedBodySize}))})""")
                        data.update(version=version, run=run + 1)
                        observations.append(data)
                        if version == "after":
                            await page.wait_for_function("() => document.body.dataset.bootTours === 'ready'")
                            assert data["tabUsable"] <= data["firstResults"]
                            assert await page.locator("#tours-tab").get_attribute("aria-busy") == "false"
                            assets = [r for r in data["resources"] if r["path"] in {
                                "/assets/unified-tours.css", "/assets/unified-tours-core.js",
                                "/assets/unified-tours-adapter.js", "/assets/unified-tours.js"}]
                            assert len(assets) == 4
                            assert max(r["start"] for r in assets) - min(r["start"] for r in assets) < 50
                            assert sum(r["path"] == "/api/tours/v2/meta" for r in data["resources"]) == 1
                            assert sum(r["path"] == "/assets/unified-tours-place-countries.json" for r in data["resources"]) == 1
                if runs:
                    (OUT / "timelines.json").write_text(json.dumps(observations, indent=2))
                else:
                    observations = json.loads((OUT / "timelines.json").read_text())
                await cdp.send("Network.emulateNetworkConditions", {
                    "offline": False, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1})
                if states:
                    shared_hash = '#tours?state=' + quote(json.dumps({'sort': 'price_asc'}))
                    for theme in ("light", "dark"):
                        await page.emulate_media(color_scheme=theme)
                        await page.goto(URL + "/benchmark/after?case=sdk-slow" + (shared_hash if theme == 'dark' else '#map'), wait_until="commit")
                        await page.wait_for_function("() => window.MiniAppBoot?.state.status === 'pending'")
                        assert await page.evaluate("typeof window.Telegram") == "undefined"
                        if theme == 'dark':
                            assert await page.evaluate('location.hash') == shared_hash
                            box = await page.locator('#map-tab').bounding_box()
                            await page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
                        assert await page.locator("#boot-map-view").is_visible()
                        await page.screenshot(path=str(OUT / f"loading-map-390-{theme}.png"))
                        await tap_tours()
                        assert await page.locator("#boot-tours-view").is_visible()
                        assert await page.locator(".boot-card-skeletons>div").count() == 3
                        assert await page.locator("#tours-tab").evaluate("button => !button.disabled")
                        assert await page.locator("#tours-tab").get_attribute("aria-busy") == "true"
                        assert await page.locator("html").get_attribute("data-ui-theme") == theme
                        assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        await page.screenshot(path=str(OUT / f"loading-390-{theme}.png"))
                        state_observations.append(await page.evaluate("""() => ({state:'sdk-pending',theme:document.documentElement.dataset.uiTheme,
                          firstPaint:performance.getEntriesByName('first-paint')[0]?.startTime,observedAt:performance.now(),sdk:typeof window.Telegram})"""))
                        if theme == 'dark':
                            assert await page.evaluate('location.hash') == shared_hash
                        else:
                            await page.emulate_media(color_scheme='light', reduced_motion='reduce')
                            assert await page.locator('.boot-spinner').evaluate('e => getComputedStyle(e).animationName') == 'none'
                            await page.screenshot(path=str(OUT / 'loading-reduced-motion-390-light.png'))
                            await page.emulate_media(color_scheme='light', reduced_motion='no-preference')
                    await page.locator("#boot-slow").wait_for(state="visible", timeout=15000)
                    state_observations.append({"state": "slow-message", "observed_ms": await page.evaluate("performance.now()")})
                    await page.screenshot(path=str(OUT / "slow-connection-390-dark.png"))
                    box = await page.locator('#map-tab').bounding_box()
                    await page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
                    await page.wait_for_function("() => document.body.dataset.bootTours === 'ready'", timeout=15000)
                    assert await page.locator('#map-view').is_visible()
                    await page.locator('#tours-tab').click()
                    assert await page.evaluate("window.UnifiedToursCore.fromHash(location.hash).sort") == 'price_asc'
                    await page.locator(".unified-card").first.wait_for(timeout=15000)
                    await page.screenshot(path=str(OUT / "loaded-390-dark.png"))
                    await page.locator(".unified-card").first.scroll_into_view_if_needed()
                    await page.screenshot(path=str(OUT / "loaded-results-390-dark.png"))
                    await page.emulate_media(color_scheme="light")
                    await page.goto(URL + "/benchmark/after?case=error#tours", wait_until="domcontentloaded")
                    await page.locator("#boot-retry").wait_for(state="visible")
                    assert await page.locator("#tours-tab .boot-spinner").is_hidden()
                    assert "متوقف" in await page.locator("#boot-tours-note").inner_text()
                    await page.screenshot(path=str(OUT / "error-retry-390-light.png"))
                    await page.locator("#boot-retry").click()
                    await page.locator(".unified-card").first.wait_for(timeout=15000)
                    assert await page.evaluate("window.MiniAppBoot.state.id") == 2
                    assert await page.locator("#unified-form").count() == 1
                    await page.screenshot(path=str(OUT / "loaded-390-light.png"))
                    await page.locator(".unified-card").first.scroll_into_view_if_needed()
                    await page.screenshot(path=str(OUT / "loaded-results-390-light.png"))
                    await page.goto(URL + "/benchmark/after?case=timeout#tours", wait_until="domcontentloaded")
                    await page.locator("#boot-retry").wait_for(state="visible", timeout=32000)
                    assert await page.evaluate("window.MiniAppBoot.state.signal.aborted")
                    state_observations.append({"state": "timeout", "observed_ms": await page.evaluate("performance.now()")})
                    await page.screenshot(path=str(OUT / "timeout-retry-390-light.png"))
                    await page.locator("#boot-retry").click()
                    await page.locator(".unified-card").first.wait_for(timeout=15000)
                    assert await page.locator("#unified-form").count() == 1
                    for case in ("guest", "v1"):
                        await page.goto(URL + f"/benchmark/after?case={case}#tours", wait_until="domcontentloaded")
                        await page.wait_for_function("() => document.body.dataset.bootTours === 'ready'")
                        assert await page.locator("#tour-form").count() == 1
                        assert await page.locator("#unified-form").count() == 0
                        if case == "guest":
                            assert await page.locator("#tour-guest").is_visible()
                        await page.screenshot(path=str(OUT / f"{case}-390-light.png"))
                    (OUT / "states.json").write_text(json.dumps(state_observations, indent=2))
                elif (OUT / "states.json").exists():
                    state_observations = json.loads((OUT / "states.json").read_text())
                assert not defects, defects
                medians = {version: {key: round(statistics.median(row[key] for row in observations if row["version"] == version), 1)
                                     for key in ("firstPaint", "firstContentfulPaint", "buttonActive", "tabUsable", "firstResults")}
                           for version in ("before", "after")}
                result = {"conditions": {"latency_ms": 400, "download_mbps": 1.5, "cache_disabled": True,
                                          "sdk": "30 KB local synthetic shim", "maps_job": "89 KB synthetic restore; no user data",
                                          "catalog": "private read-only snapshot; real v2 HTTP responses"},
                          "medians_ms": medians, "runs": observations, "states": state_observations, "page_errors": defects,
                          "elapsed_seconds": round(time.monotonic() - start, 2),
                          "python_cpu_seconds": round(time.process_time() - cpu, 2),
                          "python_vmhwm": next(line for line in Path('/proc/self/status').read_text().splitlines() if line.startswith('VmHWM:')),
                          "operator_tabs_preserved": all(not p.is_closed() for p in existing)}
                (OUT / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
                print(json.dumps({key: value for key, value in result.items() if key != "runs"}, ensure_ascii=False))
            finally:
                await page.close()
    finally:
        lane.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, choices=range(0, 6), default=3, help="0 reuses saved timelines and checks only states")
    parser.add_argument("--skip-states", action="store_true")
    args = parser.parse_args()
    asyncio.run(main(args.runs, not args.skip_states))
