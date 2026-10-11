"""Inspect visible public detail fields in owned Chrome pages; omit account state."""

import argparse
import asyncio
import json
import re
from pathlib import Path

from playwright.async_api import async_playwright

from google_maps_browser import ActionBudget, GoogleMapsBrowser
from google_maps_fields import strings
from neshan_search import Bounds
from neshan_transport import BrowserLane, RateController


async def audit(query):
    state = Path.home() / ".local/state/neshan-cdp"
    lane = BrowserLane(state, "http://127.0.0.1:9339")
    rate = RateController(
        Path("var/audit/google-fields-rate.sqlite3"), 3, provider="Google Maps"
    )
    async with async_playwright() as pw:
        browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9339")
        page = await browser.contexts[0].new_page()
        reader = GoogleMapsBrowser(page, rate)
        try:
            result = await reader.search(
                query,
                Bounds(51.36, 35.67, 51.45, 35.76),
                13,
                ActionBudget(1),
                max_pages=1,
            )
            for place in result["locations"][:1]:
                row = await reader.details(place, ActionBudget(1))
                record = next(
                    v[0]
                    for v in reader.detail_records.values()
                    if v[1]["id"] == row["id"]
                )
                visible = {}
                for i, value in enumerate(record):
                    if value is None or i in (
                        0,
                        1,
                        25,
                        49,
                        96,
                        105,
                        174,
                        175,
                        209,
                        226,
                        229,
                    ):
                        continue
                    visible[i] = {
                        "shape": type(value).__name__,
                        "string_count": len(list(strings(value))),
                    }
                print(
                    json.dumps(
                        {"title": row["title"], "fields": visible}, ensure_ascii=False
                    )
                )
                print("DETAILS", json.dumps(row, ensure_ascii=False))
                for index in (4, 24, 57, 82, 99, 100, 120, 153, 171, 178, 183, 203):

                    def safe(value):
                        if isinstance(value, str):
                            return {"type": "string", "length": len(value)}
                        if isinstance(value, list):
                            return [safe(x) for x in value]
                        return type(value).__name__

                    print(
                        "STRUCTURE",
                        index,
                        json.dumps(safe(record[index]), ensure_ascii=False)[:4200],
                    )
                about = page.get_by_role("tab", name=re.compile("^About"))
                if await about.count():
                    await about.click()
                    await page.wait_for_timeout(1500)
                    print("ABOUT", "tab present")
                if place == result["locations"][0]:
                    overview = page.get_by_role("tab", name=re.compile("^Overview"))
                    if await overview.count():
                        await overview.click()
                        await page.wait_for_timeout(700)
                    photos = page.get_by_role("button", name=re.compile("^See photos"))
                    if await photos.count():
                        await photos.first.click()
                        await page.wait_for_timeout(1800)
                        print(
                            "PHOTO_ELEMENTS",
                            await page.locator(
                                '[style*="googleusercontent"], [role=main] img, [role=main] button'
                            ).evaluate_all(
                                "xs=>xs.slice(0,25).map(x=>({tag:x.tagName,cls:x.className,hasLabel:!!x.getAttribute('aria-label')}))"
                            ),
                        )
        finally:
            await reader.close()
            await page.close()
            await browser.close()
            lane.close()
            rate.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query", nargs="?", default="Lamiz Coffee Tehran")
    asyncio.run(audit(p.parse_args().query))
