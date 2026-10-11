"""Resumable Tahagasht public page inventory through existing Chrome CDP.

Run: travel-crawl tahagasht crawl --workers 3 --delay 0.6
Read: travel-crawl tahagasht status
Archive: var/tahagasht/tahagasht.sqlite3, or TRAVEL_CRAWL_DATA_DIR/tahagasht.
"""

import argparse
import asyncio
import base64
import gzip
import hashlib
import json
import os
import re
import sqlite3
import time
from contextlib import suppress
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.pacing import Pacer
from travel_crawlers.core.serialization import jsdump, utc
from travel_crawlers.core.sitemap import parse_sitemap

from .config import DEFAULT_DB, ORIGIN
from .extract import EXTRACT
from .scope import wire_url
from .store import Store


async def browser_fetch(page, url):
    parsed = urlsplit(url)
    # WordPress redirects slashless permalinks to the non-www host. Browser
    # fetch then hits CORS, even though the destination page is public. Request
    # the trailing-slash permalink on the current host directly; the inventory
    # key remains normalized independently from its wire representation.
    if parsed.path.startswith("/weblog") and "/wp-" not in parsed.path and not re.search(r"\.(xml|php|txt|json)$", parsed.path):
        url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip("/") + "/", parsed.query, ""))
    return await page.evaluate("""async url=>{const c=new AbortController();const t=setTimeout(()=>c.abort(),30000);try {const r=await fetch(url,{signal:c.signal,credentials:'same-origin'});return {status:r.status,url:r.url,type:r.headers.get('content-type')||'',retry:r.headers.get('retry-after'),body:await r.text()}}finally{clearTimeout(t)}}""", url)


FETCH_EXTRACT = r"""async url=>{
 const c=new AbortController(), t=setTimeout(()=>c.abort(),30000);
 try{
  const r=await fetch(url,{signal:c.signal,credentials:'same-origin'});
  const result={status:r.status,url:r.url,type:r.headers.get('content-type')||'',retry:r.headers.get('retry-after')};
  if(result.status<400&&result.type.includes('html')){
   const html=await r.text();
   const extract=__EXTRACT__;
   const data=extract({html,url:r.url});
   const bytes=new TextEncoder().encode(data.html);
   const sha=await crypto.subtle.digest('SHA-256',bytes);
   result.html_sha256=[...new Uint8Array(sha)].map(b=>b.toString(16).padStart(2,'0')).join('');
   async function compress(bytes){
    const buffer=await new Response(new Blob([bytes]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer();
    const array=new Uint8Array(buffer), chunks=[];
    for(let i=0;i<array.length;i+=32768)chunks.push(String.fromCharCode(...array.subarray(i,i+32768)));
    return btoa(chunks.join(''));
   }
   result.html_gzip_b64=await compress(bytes);
   delete data.html;
   result.snapshot_gzip_b64=await compress(new TextEncoder().encode(JSON.stringify(data)));
  }
  if(!result.snapshot_gzip_b64 && r.body)await r.body.cancel();
  return result;
 }finally{clearTimeout(t)}
}""".replace("__EXTRACT__", EXTRACT)

async def seed(store, page):
    robots = await browser_fetch(page, ORIGIN + "/robots.txt")
    if robots["status"] != 200:
        raise RuntimeError("robots.txt is unavailable; inventory not started")
    store.meta("robots", robots["body"])
    store.robots.parse(robots["body"].splitlines())
    pending = [ORIGIN + "/sitemap.xml"]
    visited = set()
    planned = 0
    while pending:
        url = pending.pop()
        if url in visited:
            continue
        visited.add(url)
        data = await browser_fetch(page, url)
        if data["status"] != 200:
            raise RuntimeError("sitemap unavailable")
        store.db.execute("INSERT OR REPLACE INTO assets VALUES(?,?,?,?,?,?)", (url, data["status"], data["type"], hashlib.sha256(data["body"].encode()).hexdigest(), gzip.compress(data["body"].encode()), utc()))
        is_index, urls = parse_sitemap(data["body"])
        if is_index:
            pending.extend(u for u in urls if urlsplit(u).hostname == "www.tahagasht.com")
        else:
            planned += len(urls)
            for item in urls:
                store.enqueue(item, "sitemap")
    for url in (ORIGIN, ORIGIN + "/weblog", ORIGIN + "/flight", ORIGIN + "/hotel/booking", ORIGIN + "/contact", ORIGIN + "/visas/item/schengen-visa"):
        store.enqueue(url, "seed")
    store.db.commit()
    store.meta("sitemap_urls_observed", planned)
    store.meta("seeded_at", utc())


async def crawl(args):
    if getattr(args, 'transport', 'http') == 'http':
        from .http_crawl import run
        return await run(args)
    from neshan_transport import BrowserLane
    lane = BrowserLane(Path.home()/'.local/state/neshan-cdp', args.cdp_url)
    try:
        return await browser_crawl(args)
    finally:
        lane.close()


async def browser_crawl(args):
    store = Store(args.db)
    if args.retry_failed:
        store.db.execute("UPDATE frontier SET status='pending',attempts=0,error=NULL WHERE status='failed'")
        store.db.commit()
    pacer = Pacer(args.delay)
    completed = 0
    scheduled = 0
    pages = []
    initial_urls = []
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(validate_cdp_url(args.cdp_url), timeout=15000)
            context = browser.contexts[0]
            initial_urls = [p.url for p in context.pages]
            try:
                # Validate the extractor before claiming URLs: a syntax error
                # must stop the run rather than retry every page in the inventory.
                check_page = await context.new_page()
                try:
                    await check_page.evaluate(EXTRACT, {"html": "<html><body></body></html>", "url": ORIGIN})
                finally:
                    await check_page.close()
                for _ in range(args.workers):
                    page = await context.new_page()
                    pages.append(page)
                    for attempt in range(3):
                        try:
                            # A lightweight same-origin document gives browser
                            # fetch the proper origin without running four copies
                            # of advertising and booking widgets in bulk workers.
                            await page.goto(ORIGIN + "/robots.txt", wait_until="domcontentloaded", timeout=30000)
                            break
                        except PlaywrightError:
                            if attempt == 2:
                                raise
                            await asyncio.sleep(1 + attempt)
                await seed(store, pages[0])
                async def worker(page):
                    nonlocal completed, scheduled
                    while True:
                        if args.max_pages and scheduled >= args.max_pages:
                            return
                        row = store.claim()
                        if not row:
                            if store.db.execute("SELECT COUNT(*) FROM frontier WHERE status IN ('pending','running')").fetchone()[0]:
                                await asyncio.sleep(1)
                                continue
                            return
                        url = row["url"]
                        scheduled += 1
                        try:
                            await pacer.wait()
                            response = await page.evaluate(FETCH_EXTRACT, wire_url(url))
                            status = response["status"]
                            if status == 429 or status >= 500:
                                retry = row["attempts"] < 2
                                wait = int(response.get("retry") or 30) if str(response.get("retry") or "30").isdigit() else 30
                                if status == 429:
                                    pacer.next = max(pacer.next, time.monotonic() + max(30, wait))
                                store.finish(url, "pending" if retry else "failed", status, "upstream_http", time.time() + max(10, wait))
                                store.event("upstream_http", url, {"status": status})
                                continue
                            if "html" in response["type"] and status < 400:
                                data = json.loads(gzip.decompress(base64.b64decode(response["snapshot_gzip_b64"], validate=True)))
                                data["_html_gzip_b64"] = response["html_gzip_b64"]
                                data["_html_sha256"] = response["html_sha256"]
                                store.save_page(url, response["url"], status, data)
                                store.finish(url, "done", status)
                            else:
                                store.finish(url, "not_found" if status in (404, 410) else "skipped", status, "not_public_html")
                            completed += 1
                            if completed % 50 == 0:
                                print(jsdump({"processed_this_run": completed, "statuses": store.report()["counts"]["frontier_statuses"]}), flush=True)
                        except asyncio.CancelledError:
                            store.finish(url, "pending", error="interrupted")
                            raise
                        except Exception as exc:  # noqa: BLE001 -- isolate failed pages; record and retry
                            store.finish(url, "pending" if row["attempts"] < 2 else "failed", error=type(exc).__name__, next_after=time.time() + 10)
                            store.event("fetch_error", url, {"type": type(exc).__name__, "message": str(exc).splitlines()[0][:300]})
                await asyncio.gather(*(worker(p) for p in pages))
            finally:
                for page in pages:
                    with suppress(Exception):
                        await page.close()
                store.meta("operator_tabs_after_crawl", [p.url for p in context.pages])
                store.meta("operator_tabs_before_crawl", initial_urls)
                # Exiting Playwright detaches; the operator owns Chrome.
    finally:
        report = store.report()
        output = store.path.parent / "crawl-report.json"
        output.write_text(jsdump(report))
        os.chmod(output, 0o600)
        print(jsdump(report), flush=True)
        store.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("crawl", "report"))
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL, type=validate_cdp_url)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--transport", choices=("http", "browser"), default="http", help="HTTP by default; explicit attached-browser compatibility")
    parser.add_argument("--max-requests", type=int, default=10000)
    parser.add_argument("--delay", type=float, default=0.6, help="Global interval between public page fetches")
    parser.add_argument("--max-pages", type=int, default=0, help="0 crawls until the discovered public frontier is exhausted")
    parser.add_argument("--retry-failed", action="store_true", help="Requeue failed URLs, retaining their upstream retry times")
    args = parser.parse_args(argv)
    if not 1 <= args.workers <= 4 or args.delay < 0.5 or args.max_pages < 0 or args.max_requests < 1:
        parser.error("Use 1–4 workers, delay >= 0.5 seconds, max-pages >= 0 and max-requests >= 1")
    if args.command == "crawl":
        asyncio.run(crawl(args))
    else:
        # Reports do not acquire the writer lock or change the crawl frontier.
        store = Store.__new__(Store)
        store.path = args.db
        store.db = sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)
        try:
            print(jsdump(store.report()))
        finally:
            store.db.close()


if __name__ == "__main__":
    main()
