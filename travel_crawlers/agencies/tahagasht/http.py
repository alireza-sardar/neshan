"""Pooled anonymous public source requests with strict resource/scope bounds."""

import asyncio
import json
import time
from decimal import Decimal
from urllib.parse import urljoin, urlsplit

import aiohttp

from neshan_transport import retry_after
from travel_crawlers.core.pacing import Pacer
from .config import ORIGIN

BODY_LIMIT = 8_000_000
HOSTS = {"www.tahagasht.com", "tahagasht.com"}


class SourceError(RuntimeError):
    """Safe error reason; never contains request bodies or source context."""


class PublicHTTP:
    def __init__(self, *, workers=2, delay=.8, max_requests=10000, body_limit=BODY_LIMIT):
        if not 1 <= workers <= 4 or delay < .5 or max_requests < 1 or not 1 <= body_limit <= BODY_LIMIT:
            raise ValueError("Invalid public request bounds")
        self.workers, self.body_limit = workers, body_limit
        self.max_requests, self.requests, self.bytes = max_requests, 0, 0
        self.pacer = Pacer(delay)
        self.session = None
        self.started = time.monotonic()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(limit=self.workers, limit_per_host=self.workers),
            cookie_jar=aiohttp.DummyCookieJar(), trust_env=False,
            timeout=aiohttp.ClientTimeout(total=60, connect=15),
        )
        return self

    async def __aexit__(self, *args):
        await self.session.close()

    def metrics(self):
        return {"transport": "anonymous_http", "requests": self.requests,
                "response_bytes": self.bytes, "concurrency_limit": self.workers,
                "body_limit": self.body_limit, "elapsed_seconds": round(time.monotonic()-self.started, 3)}

    async def request(self, method, path, *, data=None, json_data=None, retries=1):
        url = urljoin(ORIGIN, path)
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username or parsed.password:
            raise SourceError("outside_source_scope")
        if method not in {"GET", "POST"}:
            raise SourceError("unsupported_method")
        if method == "POST" and parsed.path not in {
            "/inc/blocks/tours2_filter_handler.php", "/api/rest/airhotelsearch", "/api/rest/hotelrooms"
        }:
            raise SourceError("unsupported_public_endpoint")
        for attempt in range(retries+1):
            await self.pacer.wait()
            if self.requests >= self.max_requests:
                raise SourceError("request_budget_exhausted")
            self.requests += 1
            # Follow only same-site redirects; do not send source requests to an arbitrary origin.
            target = url
            for redirect in range(5):
                async with self.session.request(method, target, data=data, json=json_data, allow_redirects=False) as r:
                    if r.status in {301, 302, 303, 307, 308}:
                        if method == 'POST': raise SourceError('unexpected_api_redirect')
                        target = urljoin(target, r.headers.get("Location", ""))
                        p = urlsplit(target)
                        if p.hostname not in HOSTS or p.scheme != "https" or p.username or p.password:
                            raise SourceError("outside_source_redirect")
                        if redirect == 4 or self.requests >= self.max_requests:
                            raise SourceError("redirect_budget_exhausted")
                        self.requests += 1
                        await self.pacer.wait()
                        continue
                    if r.status == 429 or r.status >= 500:
                        wait = min(60, max(2, retry_after(r.headers.get("Retry-After")) or 10))
                        self.pacer.next = max(self.pacer.next, time.monotonic()+wait)
                        if attempt < retries:
                            break
                    body = bytearray()
                    if r.content_length and r.content_length > self.body_limit:
                        raise SourceError("response_body_limit")
                    async for chunk in r.content.iter_chunked(65536):
                        self.bytes += len(chunk)
                        if len(body)+len(chunk) > self.body_limit:
                            raise SourceError("response_body_limit")
                        body.extend(chunk)
                    return {"status": r.status, "url": str(r.url), "type": r.headers.get("Content-Type", ""),
                            "body": bytes(body).decode("utf-8", errors="replace"), "retry": r.headers.get("Retry-After")}
        raise SourceError("upstream_retry_exhausted")

    async def get(self, path):
        return await self.request("GET", path)

    async def post_json(self, path, payload):
        response = await self.request("POST", path, json_data=payload, retries=0)
        if response["status"] != 200:
            raise SourceError("upstream_http_"+str(response["status"]))
        try:
            value = json.loads(response["body"], parse_float=Decimal)
        except (ValueError, TypeError):
            raise SourceError("upstream_json_drift") from None
        if not isinstance(value, dict) or value.get("status") != "success" or not isinstance(value.get("items"), dict):
            raise SourceError("upstream_result_error")
        return value["items"]
