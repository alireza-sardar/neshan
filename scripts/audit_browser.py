"""Capture a protected HAR for an owned Neshan page in attached Chrome.

No cookie/auth headers are collected. The capture covers Neshan resources,
with response bodies bounded to 4 MiB each and 32 MiB total.
"""

import argparse
import asyncio
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from playwright.async_api import async_playwright
from neshan_search import MAP_URL, decode_web_envelope, request_payload_from_url, validate_cdp_url


SECRET = re.compile(r"token|authorization|cookie|password|secret|uuid|session|device|mobile|email|verification|account", re.I)


def redact(value):
    if isinstance(value, dict):
        return {k: "<redacted>" if SECRET.search(k) else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def safe_url(url):
    parsed = urlsplit(url)
    observed = request_payload_from_url(url)
    if observed is not None:
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", "")), redact(observed)
    query = [(key, "<redacted>" if SECRET.search(key) else value)
             for key, value in parse_qsl(parsed.query)]
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(query), "")), None


async def capture(args):
    entries = []
    tasks = set()
    total_bytes = 0
    api_shapes = {}
    websocket_count = 0
    details_opened = False
    async with async_playwright() as playwright:
        browser = await playwright.chromium.connect_over_cdp(validate_cdp_url(args.cdp_url))
        page = await browser.contexts[0].new_page()

        async def record(response):
            nonlocal total_bytes
            parsed = urlsplit(response.url)
            host = parsed.hostname or ""
            if not (host == "neshan.org" or host.endswith(".neshan.org") or
                    host == "neshanmap.ir" or host.endswith(".neshanmap.ir")):
                return
            request = response.request
            url, observed = safe_url(response.url)
            entry = {
                "startedDateTime": datetime.now(timezone.utc).isoformat(), "time": 0,
                "request": {"method": request.method, "url": url, "httpVersion": "unknown",
                            "headers": [], "queryString": [], "cookies": [],
                            "headersSize": -1, "bodySize": -1},
                "response": {"status": response.status, "statusText": response.status_text,
                             "httpVersion": "unknown", "headers": [], "cookies": [],
                             "redirectURL": "", "headersSize": -1, "bodySize": -1,
                             "content": {"size": 0, "mimeType": response.headers.get("content-type", "application/octet-stream")}},
                "cache": {}, "timings": {"send": 0, "wait": 0, "receive": 0},
            }
            if observed is not None:
                entry["request"]["_decodedQuery"] = observed
            for name in ("content-type", "x-client-version"):
                value = await request.header_value(name)
                if value is not None:
                    entry["request"]["headers"].append({"name": name, "value": value})
            for name in ("content-type", "content-encoding", "cache-control"):
                value = response.headers.get(name)
                if value is not None:
                    entry["response"]["headers"].append({"name": name, "value": value})
            try:
                body = await asyncio.wait_for(response.body(), timeout=10)
                content = entry["response"]["content"]
                content["size"] = len(body)
                content["_sha256"] = hashlib.sha256(body).hexdigest()
                if len(body) <= 4 * 1024 * 1024 and total_bytes + len(body) <= 32 * 1024 * 1024:
                    total_bytes += len(body)
                    try:
                        text = body.decode("utf-8")
                        content["text"] = text
                        if "/pwa-api/" in parsed.path and text:
                            try:
                                decoded = decode_web_envelope(text)
                                safe = redact(decoded)
                                content["_decodedJSON"] = safe
                                # Replace any opaque envelope that contains secret fields.
                                if decoded != safe:
                                    content["text"] = json.dumps(safe, ensure_ascii=False)
                                    content["_sanitized"] = True
                                api_shapes[parsed.path] = list(safe.keys()) if isinstance(safe, dict) else type(safe).__name__
                            except Exception:
                                content["_decoder"] = "not-a-known-web-envelope"
                                try:
                                    decoded = json.loads(text)
                                    safe = redact(decoded)
                                    if safe != decoded:
                                        content["text"] = json.dumps(safe, ensure_ascii=False)
                                        content["_sanitized"] = True
                                except ValueError:
                                    pass
                    except UnicodeDecodeError:
                        content["text"] = base64.b64encode(body).decode()
                        content["encoding"] = "base64"
                else:
                    content["_bodyOmitted"] = "capture size budget"
            except Exception:
                entry["response"]["content"]["_bodyUnavailable"] = True
            entries.append(entry)

        def schedule(response):
            task = asyncio.create_task(record(response))
            tasks.add(task)

            def done(completed):
                tasks.discard(completed)
                if not completed.cancelled():
                    completed.exception()

            task.add_done_callback(done)

        def websocket_opened(websocket):
            nonlocal websocket_count
            websocket_count += 1

        page.on("response", schedule)
        page.on("websocket", websocket_opened)
        try:
            await page.goto(MAP_URL, wait_until="domcontentloaded", timeout=60_000)
            box = page.locator('input[placeholder="جستجو در نشان"]').first
            await box.click()

            def exact_response(response):
                request = request_payload_from_url(response.url)
                return request is not None and request.get("term") == args.query

            async with page.expect_response(exact_response, timeout=30_000) as pending:
                await box.fill(args.query)
                await box.press("Enter")
            response = await pending.value
            data = decode_web_envelope(await response.text())
            if args.details and isinstance(data, dict) and data.get("items"):
                title = data["items"][0].get("title")
                if isinstance(title, str):
                    try:
                        await page.get_by_text(title, exact=True).last.locator("xpath=..").click(timeout=5000)
                        details_opened = True
                    except Exception:
                        pass
            await page.wait_for_timeout(2000)
            if tasks:
                await asyncio.gather(*tuple(tasks), return_exceptions=True)
        finally:
            await page.close()
            if tasks:
                await asyncio.gather(*tuple(tasks), return_exceptions=True)
            await browser.close()
    args.output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump({"log": {"version": "1.2", "creator": {"name": "neshan-cdp-search", "version": "0.1"},
                           "entries": entries, "_websocketConnections": websocket_count}},
                  handle, ensure_ascii=False)
    os.chmod(args.output, 0o600)
    print(json.dumps({"har": str(args.output), "entries": len(entries), "captured_body_bytes": total_bytes,
                      "websocket_connections": websocket_count, "details_opened": details_opened,
                      "api_shapes": api_shapes}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--cdp-url", default="http://127.0.0.1:9339")
    parser.add_argument("--output", type=Path, default=Path("var/audit/search.har"))
    parser.add_argument("--details", action="store_true", help="also open the first result's public details")
    asyncio.run(capture(parser.parse_args()))
