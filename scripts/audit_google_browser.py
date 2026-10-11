"""Capture sanitized network metadata and public place fields in operator Chrome.

Raw HTML, account state, headers, cookies and request parameter values are omitted.
"""

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from google_maps_fields import (
    at,
    decode_payload,
    is_place,
    normalize_place,
    search_places,
)
from neshan_search import validate_cdp_url
from neshan_transport import BrowserLane


async def audit(args):
    args.output.mkdir(parents=True, exist_ok=True, mode=0o700)
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", args.cdp_url)
    entries, tasks, places, details = [], set(), {}, {}
    async with async_playwright() as pw:
        browser = await pw.chromium.connect_over_cdp(validate_cdp_url(args.cdp_url))
        page = await browser.contexts[0].new_page()

        async def record(response):
            parsed = urlsplit(response.url)
            if parsed.hostname != "www.google.com":
                return
            params = parse_qs(parsed.query)
            search = parsed.path == "/search" and params.get("tbm") == ["map"]
            detail = parsed.path == "/maps/preview/place"
            if not (search or detail or parsed.path.startswith("/maps")):
                return
            path = parsed.path
            if path.startswith("/maps/_/"):
                path = "/".join(path.split("/")[:4])
            if path.startswith("/maps/vt/"):
                path = "/maps/vt/" + path.split("/")[3].split("=")[0]
            entry = {
                "path": path,
                "status": response.status,
                "method": response.request.method,
                "parameter_names": sorted(params),
                "content_type": response.headers.get("content-type"),
            }
            if search or detail:
                try:
                    text = await asyncio.wait_for(response.text(), 15)
                    entry.update(
                        size=len(text.encode()),
                        sha256=hashlib.sha256(text.encode()).hexdigest(),
                    )
                    data = decode_payload(text)
                    records = (
                        search_places(data)
                        if search
                        else [data[6]]
                        if is_place(at(data, 6))
                        else []
                    )
                    target = places if search else details
                    for item in records:
                        row = normalize_place(item, full=detail)
                        target[row["id"]] = row
                    entry["valid_places"] = len(records)
                except (
                    PlaywrightError,
                    RuntimeError,
                    ValueError,
                    asyncio.TimeoutError,
                ) as exc:
                    entry["parse_error"] = type(exc).__name__
            entries.append(entry)

        def schedule(response):
            task = asyncio.create_task(record(response))
            tasks.add(task)
            task.add_done_callback(tasks.discard)

        page.on("response", schedule)
        try:
            url = (
                "https://www.google.com/maps/search/"
                + quote(args.query, safe="")
                + "/@35.706,51.404,13z?hl=en"
            )
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            feed = page.locator('[role="feed"]').first
            await feed.wait_for(timeout=25000)
            for _ in range(args.scrolls):
                await feed.evaluate("x => x.scrollTop = x.scrollHeight")
                await page.wait_for_timeout(2000)
            link = page.locator('[role="feed"] a[href*="/maps/place/"]').first
            if await link.count():
                await link.click()
                await page.wait_for_timeout(3000)
            if tasks:
                await asyncio.gather(*tuple(tasks))
        finally:
            page.remove_listener("response", schedule)
            await page.close()
            if tasks:
                await asyncio.gather(*tuple(tasks), return_exceptions=True)
            await browser.close()
            lane.close()
    path = args.output / "index.json"
    fd = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(
            {
                "query": args.query,
                "responses": entries,
                "places": list(places.values()),
                "details": list(details.values()),
            },
            handle,
            ensure_ascii=False,
            indent=2,
        )
    os.chmod(path, 0o600)
    print(
        json.dumps(
            {
                "output": str(path),
                "responses": len(entries),
                "places": len(places),
                "details": len(details),
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="داروخانه تهران")
    parser.add_argument("--cdp-url", default="http://127.0.0.1:9339")
    parser.add_argument("--output", type=Path, default=Path("var/audit/google"))
    parser.add_argument("--scrolls", type=int, default=3)
    asyncio.run(audit(parser.parse_args()))
