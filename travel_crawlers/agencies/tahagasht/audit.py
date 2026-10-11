"""Rendered public-template and network audit using the existing Chrome CDP.

Collects sanitized HAR and DOM snapshots separately from the bulk crawl.
Run `travel-crawl tahagasht audit`, then `... --import-only` after crawl.
"""

import argparse
import asyncio
import gzip
import hashlib
import json
import re
from contextlib import suppress
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from playwright.async_api import Error, async_playwright

from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.serialization import (
    jsdump,
    json_body,
    redact,
    safe_url,
    utc,
    write_private,
)
from travel_crawlers.core.sitemap import parse_sitemap

from .config import DEFAULT_DB, ORIGIN
from .crawl import browser_fetch
from .extract import EXTRACT
from .scope import normalize_url
from .store import Store

HOSTS = {"www.tahagasht.com", "tahagasht.com"}
TEMPLATES = [
    ("home", "/"), ("tour_listing", "/tours/europe-tour"),
    ("tour_detail", "/tours/item/spain-barcelonmadrid-8nights-individual"),
    ("domestic_tours", "/tours/inboard-tours"),
    ("visa_listing", "/visas/germany"), ("visa_detail", "/visas/item/schengen-visa"),
    ("flight_search", "/flight"), ("flight_destination", "/flight/istanbul-airplane-ticket"),
    ("flight_route", "/flight/tehran-istanbul-airplane-ticket"),
    ("hotel_search", "/hotel/booking"), ("hotel_city", "/hotel/isfahan"),
    ("hotel_landing", "/hotels/رزرو-هتل-دبی"),
    ("magazine", "/weblog/"), ("article", "/weblog/sights-of-istanbul/"),
    ("attraction_detail", "/weblog/sigiriya-rock-fortress/"),
    ("package_hotel_prices", "/tours/item/atlantis-the-palm-mahan-airlines-3n"),
    ("rules", "/page/rules"), ("about", "/page/درباره-ما"),
    ("contact", "/contact"), ("train", "/train"), ("legacy_blog", "/blog/tourism"),
]


class Recorder:
    def __init__(self):
        self.entries = []
        self.tasks = set()
        self.errors = []

    def listen(self, response):
        host = urlsplit(response.url).hostname or ""
        if host not in HOSTS and not host.endswith(".tahagasht.com"):
            return
        task = asyncio.create_task(self.capture(response))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def capture(self, response):
        request = response.request
        page_url = request.frame.url
        url = response.url
        kind = request.resource_type
        headers = response.headers
        mime = headers.get("content-type", "")
        request_headers = await request.all_headers()
        allowed_headers = {"accept", "accept-language", "content-type", "origin", "referer", "x-requested-with", "user-agent", "sec-fetch-mode", "sec-fetch-site"}
        sanitized_headers = [{"name": k, "value": safe_url(v) if k in ("origin", "referer") else v if k in allowed_headers else "<redacted>"} for k, v in request_headers.items()]
        body = None
        omitted = None
        path = urlsplit(url).path
        is_private = kind in ("xhr", "fetch") and bool(re.search(r"auth|/profile|/users/|/user/|reservation|book$|payment|offline", path))
        if not is_private and (kind in ("xhr", "fetch", "script") or "json" in mime):
            try:
                raw = await response.body()
                if len(raw) <= 8_000_000:
                    body = raw.decode("utf-8", errors="replace")
                    if "json" in mime or body.lstrip().startswith(("{", "[")):
                        try:
                            body = jsdump(redact(json.loads(body)))
                        except ValueError:
                            omitted = "invalid_json"
                            body = None
                else:
                    omitted = "body_over_8MB"
            except Error:
                omitted = "response_body_unavailable"
        timing = request.timing
        start_ms = timing.get("startTime", -1)
        started = datetime.fromtimestamp(start_ms / 1000, timezone.utc).isoformat() if start_ms > 0 else utc()
        wait = max(-1, timing.get("responseStart", -1) - timing.get("requestStart", 0))
        entry = {
            "startedDateTime": started, "time": timing.get("responseEnd", -1), "_observed_at": utc(),
            "request": {"method": request.method, "url": safe_url(url),
                        "httpVersion": "", "cookies": [], "headers": sanitized_headers,
                        "queryString": [{"name": k, "value": v} for k, v in parse_qsl(urlsplit(safe_url(url)).query)],
                        "headersSize": -1, "bodySize": -1},
            "response": {"status": response.status, "statusText": response.status_text,
                         "httpVersion": "", "cookies": [],
                         "headers": [{"name": k, "value": v} for k, v in headers.items()
                                     if k in ("content-type", "cache-control", "retry-after", "content-length", "x-wp-total", "x-wp-totalpages")],
                         "content": {"size": len(body.encode()) if body else 0, "mimeType": mime,
                                     **({"text": body} if body is not None else {})},
                         "redirectURL": safe_url(headers.get("location", "")), "headersSize": -1, "bodySize": -1},
            "cache": {}, "timings": {"send": -1, "wait": wait, "receive": -1},
            "_page_url": safe_url(page_url), "_resource_type": kind,
            "_body_omitted": omitted or ("private_flow" if is_private else "metadata_only" if body is None else None),
        }
        if request.post_data and not is_private:
            entry["request"]["postData"] = {"mimeType": request.headers.get("content-type", ""),
                                            "text": jsdump(json_body(request.post_data))}
        self.entries.append(entry)

    async def flush(self):
        if self.tasks:
            results = await asyncio.gather(*list(self.tasks), return_exceptions=True)
            self.errors.extend(type(r).__name__ for r in results if isinstance(r, Exception))


async def audit(args):
    out = args.db.parent / "audit"
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    recorder = Recorder()
    summaries = []
    interactions = []
    async with async_playwright() as pw:
        browser = await pw.chromium.connect_over_cdp(args.cdp_url, timeout=15000)
        context = browser.contexts[0]
        original = list(context.pages)
        page = await context.new_page()
        page.on("response", recorder.listen)
        try:
            for name, route in TEMPLATES:
                try:
                    response = await page.goto(ORIGIN + route, wait_until="domcontentloaded", timeout=60000)
                    await page.wait_for_timeout(1200)
                    snapshot = await page.evaluate(EXTRACT, {"url": page.url, "rendered": True})
                    framework = await page.evaluate("""()=>({angular:window.angular?.version?.full,jquery:window.jQuery?.fn?.jquery,react:window.React?.version,logged_in:window._is_login})""")
                    status = response.status if response else None
                    write_private(out / (name + ".json.gz"), {"name": name, "url": safe_url(page.url), "status": status,
                                  "observed_at": utc(), "frameworks": framework, "snapshot": snapshot}, True)
                    summaries.append({"name": name, "url": safe_url(page.url), "status": status, "title": snapshot["title"],
                                      "frameworks": framework, "elements": snapshot["domStats"]["elements"],
                                      "sections": len(snapshot["sections"]), "tables": len(snapshot["tables"]),
                                      "faqs": len(snapshot["faqs"]), "offers": len(snapshot["tourPackages"]),
                                      "forms": [{"id": f["id"], "fields": len(f["fields"])} for f in snapshot["forms"]]})
                    if name == "flight_search":
                        await exercise(page, "airport_autocomplete", "#SearchFlightorigin", "#flightAirportsAutofillInput_oneway_departure", "تهران", interactions)
                    if name == "hotel_search":
                        await exercise(page, "hotel_city_autocomplete", "#SearchHotelcity", "#hotelCitiesAutofillInput", "Istanbul", interactions)
                    await recorder.flush()
                    print(jsdump(summaries[-1]), flush=True)
                except Error as exc:
                    summaries.append({"name": name, "route": route, "error": type(exc).__name__})
            # Public WordPress discovery links are advertised in magazine HTML.
            await page.goto(ORIGIN + "/weblog/", wait_until="domcontentloaded")
            public_refs = await page.locator('link[rel="https://api.w.org/"],link[rel="alternate"][type="application/json"]').evaluate_all("els=>els.map(e=>e.href)")
            for url in public_refs[:2]:
                if urlsplit(url).hostname in HOSTS:
                    with suppress(Error):
                        await browser_fetch(page, url)
            for url in ["https://tahagasht.com/weblog/sitemap_index.xml", "https://tahagasht.com/weblog/wp-sitemap.xml"]:
                with suppress(Error):
                    result = await browser_fetch(page, url)
                    if result["status"] == 200 and "<loc>" in result["body"]:
                        write_private(out / ("wordpress-" + url.rsplit("/", 1)[-1]), result["body"])
            await recorder.flush()
        finally:
            await page.close()
            preserved = all(p in context.pages for p in original)
            await browser.close()
    write_private(out / "network.har.json.gz", {"log": {"version": "1.2", "creator": {"name": "Tahagasht CDP audit", "version": "1"}, "entries": recorder.entries}}, True)
    write_private(out / "templates.json", {"observed_at": utc(), "operator_tabs_preserved": preserved, "templates": summaries, "interactions": interactions, "capture_errors": recorder.errors})


async def exercise(page, name, opener, input_selector, query, results):
    try:
        await page.locator(opener).click(timeout=6000)
        await page.locator(input_selector).fill(query, timeout=6000)
        await page.wait_for_timeout(2200)
        results.append({"name": name, "query": query, "status": "exercised"})
        await page.keyboard.press("Escape")
    except Error as exc:
        results.append({"name": name, "status": "not_exercised", "error": type(exc).__name__})


def import_audit(args):
    out = args.db.parent / "audit"
    store = Store(args.db)
    try:
        store.db.executescript("""CREATE TABLE IF NOT EXISTS rendered_snapshots(name TEXT PRIMARY KEY,url TEXT,status INTEGER,observed_at TEXT,data_gzip BLOB);
        CREATE TABLE IF NOT EXISTS api_field_observations(endpoint TEXT,field_path TEXT,value_type TEXT,example_json TEXT,PRIMARY KEY(endpoint,field_path,value_type));
        CREATE TABLE IF NOT EXISTS wordpress_entities(kind TEXT,wordpress_id INTEGER,canonical_url TEXT,name TEXT,data_json TEXT,observed_at TEXT,PRIMARY KEY(kind,wordpress_id));
        CREATE TABLE IF NOT EXISTS rest_route_schemas(path TEXT PRIMARY KEY,namespace TEXT,methods_json TEXT,schema_json TEXT);
        CREATE TABLE IF NOT EXISTS dated_search_examples(kind TEXT PRIMARY KEY,observed_at TEXT,parameters_json TEXT,result_url TEXT,title TEXT,observations_json TEXT);
        """)
        for path in out.glob("*.json.gz"):
            if path.name not in {name + ".json.gz" for name, _ in TEMPLATES} | {"flight-search-result.json.gz", "hotel-search-result.json.gz"}:
                continue
            data = json.loads(gzip.decompress(path.read_bytes()))
            store.db.execute("INSERT OR REPLACE INTO rendered_snapshots VALUES(?,?,?,?,?)", (data["name"], data["url"], data["status"], data["observed_at"], path.read_bytes()))
            for link in data["snapshot"]["links"]:
                store.enqueue(link["url"], "rendered_audit", normalize_url(data["url"]))
        har = json.loads(gzip.decompress((out / "network.har.json.gz").read_bytes()))
        extra_har = out / "discovery-network.har.json.gz"
        if extra_har.exists():
            har["log"]["entries"].extend(json.loads(gzip.decompress(extra_har.read_bytes()))["log"]["entries"])
        full_har = out / "wordpress-full-network.har.json.gz"
        if full_har.exists():
            har["log"]["entries"].extend(json.loads(gzip.decompress(full_har.read_bytes()))["log"]["entries"])
        search_har = out / "search-network.har.json.gz"
        if search_har.exists():
            har["log"]["entries"].extend(json.loads(gzip.decompress(search_har.read_bytes()))["log"]["entries"])
        # Re-importing is idempotent: replace only this audit's network evidence.
        store.db.execute("DELETE FROM network_observations")
        store.db.execute("DELETE FROM reference_items")
        store.db.execute("UPDATE api_endpoints SET observed_count=0")
        for entry in har["log"]["entries"]:
            req, res = entry["request"], entry["response"]
            url = req["url"]
            body = res["content"].get("text")
            is_api = entry["_resource_type"] in ("xhr", "fetch") and not urlsplit(url).path.endswith((".html", ".js"))
            if is_api:
                endpoint_key = store.endpoint(url)
                store.db.execute("UPDATE api_endpoints SET observed_count=observed_count+1 WHERE path=?", (endpoint_key,))
            if body and entry["_resource_type"] == "script":
                store.db.execute("INSERT OR REPLACE INTO assets VALUES(?,?,?,?,?,?)", (url, res["status"], res["content"]["mimeType"], hashlib.sha256(body.encode()).hexdigest(), gzip.compress(body.encode()), entry["startedDateTime"]))
                for endpoint in set(re.findall(r"['\"]((?:/api/|/web_api/|/inc/blocks/)[^'\"\s]{1,180})['\"]", body)):
                    store.endpoint(endpoint, source="javascript_literal")
            if entry["_resource_type"] in ("xhr", "fetch"):
                store.db.execute("INSERT INTO network_observations(page_url,url,method,status,resource_type,content_type,request_json,response_sha256,response_body_gzip,observed_at) VALUES(?,?,?,?,?,?,?,?,?,?)", (entry["_page_url"], url, req["method"], res["status"], entry["_resource_type"], res["content"]["mimeType"], req.get("postData", {}).get("text"), hashlib.sha256(body.encode()).hexdigest() if body else None, gzip.compress(body.encode()) if body else None, entry["startedDateTime"]))
                if body and is_api:
                    try:
                        decoded = json.loads(body)
                    except ValueError:
                        continue
                    endpoint = urlsplit(url).path
                    observe_fields(store, endpoint, decoded)
                    extract_references(store, endpoint, decoded)
                    if endpoint.rstrip("/") == "/weblog/wp-json" and isinstance(decoded, dict):
                        for route, schema in decoded.get("routes", {}).items():
                            pattern = re.sub(r"\(\?P<(\w+)>[^)]+\)", r"{\1}", route)
                            path = "/weblog/wp-json" + pattern
                            store.endpoint(path, source="public_rest_index")
                            if not isinstance(schema, dict):
                                store.db.execute("INSERT OR REPLACE INTO rest_route_schemas VALUES(?,?,?,?)", (path,None,"[]",jsdump(schema)))
                                continue
                            store.db.execute("INSERT OR REPLACE INTO rest_route_schemas VALUES(?,?,?,?)", (path,schema.get("namespace"),jsdump(schema.get("methods", [])),jsdump(schema)))
        catalog_path = out / "wordpress-catalog.json.gz"
        if catalog_path.exists():
            catalog = json.loads(gzip.decompress(catalog_path.read_bytes()))
            for kind, entities in catalog["items"].items():
                for entity in entities:
                    url = entity.get("link")
                    name = entity.get("name", entity.get("title", {}).get("rendered"))
                    store.db.execute("INSERT OR REPLACE INTO wordpress_entities VALUES(?,?,?,?,?,?)", (kind,entity["id"],url,name,jsdump(entity),catalog["observed_at"]))
                    if url and kind != "media":
                        store.enqueue(url, "wordpress_public_catalog")
            store.meta("wordpress_catalog_errors", catalog["errors"])
            store.meta("wordpress_public_scope", catalog.get("scope"))
        dated_path = out / "dated-searches.json"
        if dated_path.exists():
            for example in json.loads(dated_path.read_text())["cases"]:
                params = {k:example[k] for k in ("route","city","date_display","checkin_display","checkout_display") if k in example}
                store.db.execute("INSERT OR REPLACE INTO dated_search_examples VALUES(?,?,?,?,?,?)", (example["kind"],example["observed_at"],jsdump(params),example.get("result_url"),example.get("title"),jsdump(redact(example))))
        sitemap_path = out / "extra-sitemaps.json.gz"
        if sitemap_path.exists():
            sitemaps = json.loads(gzip.decompress(sitemap_path.read_bytes()))
            for url, xml in sitemaps.items():
                store.db.execute("INSERT OR REPLACE INTO assets VALUES(?,?,?,?,?,?)", (url,200,"application/xml",hashlib.sha256(xml.encode()).hexdigest(),gzip.compress(xml.encode()),utc()))
                index, urls = parse_sitemap(xml)
                if not index:
                    for url in urls:
                        store.enqueue(url, "wordpress_sitemap")
        store.db.commit()
        store.meta("rendered_audit", json.loads((out / "templates.json").read_text()))
    finally:
        store.close()


def observe_fields(store, endpoint, value, path="$", depth=0):
    if depth > 8:
        return
    kind = type(value).__name__
    example = value if not isinstance(value, (dict, list)) else None
    store.db.execute("INSERT OR IGNORE INTO api_field_observations VALUES(?,?,?,?)", (endpoint, path, kind, jsdump(example)))
    if isinstance(value, dict):
        for key, child in value.items():
            observe_fields(store, endpoint, child, path + "." + key, depth + 1)
    elif isinstance(value, list):
        for child in value:
            observe_fields(store, endpoint, child, path + "[]", depth + 1)


def extract_references(store, endpoint, value):
    if isinstance(value, dict):
        if any(k in value for k in ("code", "city_id", "airport_code")):
            identifier = str(value.get("code", value.get("city_id", value.get("airport_code"))))
            name = value.get("title", value.get("city_name", value.get("name")))
            store.db.execute("INSERT OR IGNORE INTO reference_items(endpoint,kind,identifier,name,data_json,observed_at) VALUES(?,?,?,?,?,?)", (endpoint, "airport_or_city", identifier, str(name), jsdump(value), utc()))
        for child in value.values():
            extract_references(store, endpoint, child)
    elif isinstance(value, list):
        for child in value:
            extract_references(store, endpoint, child)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL, type=validate_cdp_url)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--import-only", action="store_true")
    args = parser.parse_args(argv)
    if args.import_only:
        import_audit(args)
    else:
        asyncio.run(audit(args))


if __name__ == "__main__":
    main()
