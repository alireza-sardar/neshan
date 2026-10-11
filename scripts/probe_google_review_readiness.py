"""Bounded public-UI probe of missing reviews in an existing export.

Uses an owned Chrome tab, the shared lock and the production provider cooldown.
Does not alter the user's export or crawl checkpoint. Records shapes and counts,
not reviewer names/text, cookies or operator tab URLs.
"""

import argparse
import asyncio
import hashlib
import json
import re
import time
from pathlib import Path

from playwright.async_api import async_playwright

from google_maps_browser import ActionBudget, GoogleMapsBrowser
from google_maps_enrichment import review_snapshot
from neshan_transport import BrowserLane, RateController


async def probe(input_path, directory):
    data = json.loads(input_path.read_text())
    targets = [
        p
        for p in data["locations"]
        if p.get("rating_vote_count") and not p.get("reviews")
    ]
    targets.sort(key=lambda p: p["rating_vote_count"], reverse=True)
    directory.mkdir(parents=True, exist_ok=True)
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", "http://127.0.0.1:9339")
    digest = hashlib.sha256(b"loopback:9339").hexdigest()[:16]
    rate = RateController(
        Path.home() / ".local/state/google-maps-cdp" / (digest + ".sqlite3"),
        3,
        max_retries=0,
        max_wait=0,
        provider="Google Maps",
    )
    results = []
    budget = ActionBudget(25)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9339")
            context = browser.contexts[0]
            before = [p for p in context.pages]
            page = await context.new_page()
            reader = GoogleMapsBrowser(page, rate, "en")
            try:
                for location in targets:
                    started = time.monotonic()
                    current = await reader.details(location, budget)
                    tab = page.get_by_role(
                        "tab", name=re.compile(r"^Reviews(?: for |$)|نظرات|مرور")
                    )
                    result = {
                        "id": location["id"],
                        "title": location["title"],
                        "displayed_total": current.get("rating_vote_count"),
                        "tab_count": await tab.count(),
                        "samples": [],
                    }
                    if await tab.count():

                        async def open_tab(tab=tab):
                            await tab.first.click()
                            await page.wait_for_timeout(1500)

                        await reader.act(open_tab, budget)
                        for wait_ms in (0, 2500, 6000):
                            if wait_ms:
                                await page.wait_for_timeout(wait_ms)
                            result["samples"].append(
                                {
                                    "elapsed_seconds": round(
                                        time.monotonic() - started, 2
                                    ),
                                    "cards": await page.locator(
                                        "div[data-review-id]"
                                    ).count(),
                                    "review_id_elements": await page.locator(
                                        "[data-review-id]"
                                    ).count(),
                                    "feeds": await page.get_by_role("feed").count(),
                                    "busy_elements": await page.locator(
                                        "[aria-busy=true]"
                                    ).count(),
                                }
                            )
                            if result["samples"][-1]["cards"]:
                                break
                        for attempt in range(3):
                            if await page.locator("div[data-review-id]").count():
                                break
                            scrollers = await page.locator(
                                "[role=main]"
                            ).first.evaluate(
                                "x=>[x,...x.querySelectorAll('*')].filter(y=>y.scrollHeight>y.clientHeight+20 && y.clientHeight>100 && /(auto|scroll)/.test(getComputedStyle(y).overflowY)).map(y=>({height:y.clientHeight,scrollHeight:y.scrollHeight,scrollTop:y.scrollTop,role:y.getAttribute('role')}))"
                            )
                            result.setdefault("scrollers", []).append(scrollers)
                            if not scrollers:
                                break

                            async def reveal():
                                await page.locator("[role=main]").first.evaluate(
                                    "x=>{const y=[x,...x.querySelectorAll('*')].find(y=>y.scrollHeight>y.clientHeight+20 && y.clientHeight>100 && /(auto|scroll)/.test(getComputedStyle(y).overflowY));if(y){y.scrollTop+=y.clientHeight*.85;y.dispatchEvent(new Event('scroll'));}}"
                                )
                                await page.wait_for_timeout(1800)

                            await reader.act(reveal, budget)
                            result.setdefault("after_panel_scroll", []).append(
                                {
                                    "cards": await page.locator(
                                        "div[data-review-id]"
                                    ).count(),
                                    "unique_reviews": len(await review_snapshot(page)),
                                }
                            )
                        if not result["samples"][-1]["cards"]:
                            result["public_structure"] = await page.locator(
                                "[role=main]"
                            ).evaluate_all(
                                "xs=>xs.map(x=>({roles:[...x.querySelectorAll('[role]')].map(y=>y.getAttribute('role')).reduce((a,r)=>(a[r]=(a[r]||0)+1,a),{}),reviewClasses:[...x.querySelectorAll('[class]')].filter(y=>/review/i.test(y.className)).map(y=>y.className).slice(0,20),tabs:[...x.querySelectorAll('[role=tab]')].map(y=>({label:y.getAttribute('aria-label'),selected:y.getAttribute('aria-selected')}))}))"
                            )
                            await page.locator("[role=main]").first.screenshot(
                                path=str(
                                    directory / f"missing-reviews-{len(results)}.png"
                                )
                            )
                    results.append(result)
                    print(json.dumps(result, ensure_ascii=False), flush=True)
                    (directory / "review-readiness.json").write_text(
                        json.dumps(
                            {"probes": results, "actions": budget.used},
                            ensure_ascii=False,
                            indent=2,
                        )
                    )
            finally:
                await reader.close()
                await page.close()
                preserved = list(context.pages) == before and all(
                    not p.is_closed() for p in before
                )
                await browser.close()
                (directory / "probe-ownership.json").write_text(
                    json.dumps(
                        {"operator_pages_preserved": preserved, "actions": budget.used}
                    )
                )
    finally:
        rate.close()
        lane.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument(
        "--directory", type=Path, default=Path("var/health/google-export-audit")
    )
    options = parser.parse_args()
    asyncio.run(probe(options.input, options.directory))
