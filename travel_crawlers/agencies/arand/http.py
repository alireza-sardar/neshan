"""Paced anonymous public HTTP collection, with streamed response caps."""
import asyncio
import time
from urllib.parse import urljoin

import aiohttp

from .scope import public_url


class SourceError(ValueError):
    pass


class Client:
    def __init__(self, *, max_requests=1000, seconds=1800, delay=.8, max_bytes=4*1024*1024, concurrency=2):
        if not 1 <= max_requests <= 1500 or not 1 <= seconds <= 3600 or not .8 <= delay <= 60 or not 1 <= max_bytes <= 4*1024*1024 or concurrency not in {1, 2}:
            raise ValueError('invalid_arand_transport_bounds')
        self.max_requests, self.seconds, self.delay, self.max_bytes, self.concurrency = max_requests, seconds, delay, max_bytes, concurrency
        self.session = None
        self.requests = self.response_bytes = self.peak_active_requests = self.active_requests = 0
        self.started = None
        self.next_at = 0
        self.lock = asyncio.Lock()
        self.slots = asyncio.Semaphore(concurrency)

    async def get(self, url):
        async with self.slots:
            if not public_url(url):
                raise SourceError('out_of_scope')
            if self.started is None:
                self.started = time.monotonic()
            if self.session is None:
                self.session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=self.concurrency),
                    cookie_jar=aiohttp.DummyCookieJar(), timeout=aiohttp.ClientTimeout(total=30),
                    headers={'User-Agent': 'Neshan-Arand-Public-Crawler/1.0'})
            for _ in range(5):
                async with self.lock:
                    wait = max(0, self.next_at - time.monotonic())
                    if wait:
                        await asyncio.sleep(wait)
                    if self.requests >= self.max_requests or time.monotonic() - self.started >= self.seconds:
                        raise SourceError('operation_budget_exhausted')
                    self.requests += 1
                    self.next_at = time.monotonic() + self.delay
                self.active_requests += 1
                self.peak_active_requests = max(self.peak_active_requests, self.active_requests)
                try:
                    async with self.session.get(url, allow_redirects=False) as r:
                        if r.status in {301, 302, 303, 307, 308}:
                            target = urljoin(url, r.headers.get('Location', ''))
                            if not public_url(target):
                                raise SourceError('out_of_scope_redirect')
                            url = target
                            continue
                        if r.status in {404, 410}:
                            raise SourceError('http_missing')
                        if r.status != 200 or r.content_type not in {'text/html', 'application/xhtml+xml', 'text/plain', 'text/xml', 'application/xml', 'application/octet-stream'}:
                            raise SourceError('unexpected_http_response')
                        chunks = bytearray()
                        async for chunk in r.content.iter_chunked(65536):
                            if len(chunks) + len(chunk) > self.max_bytes:
                                raise SourceError('response_byte_limit')
                            chunks.extend(chunk)
                        self.response_bytes += len(chunks)
                        return chunks.decode(r.charset or 'utf-8', errors='replace'), url
                except (aiohttp.ClientError, TimeoutError) as exc:
                    raise SourceError(type(exc).__name__) from None
                finally:
                    self.active_requests -= 1
            raise SourceError('redirect_hop_limit')

    async def close(self):
        if self.session:
            await self.session.close()
            self.session = None

    def metrics(self):
        return dict(requests=self.requests, response_bytes=self.response_bytes, peak_active_requests=self.peak_active_requests,
            pool_limit=self.concurrency, delay_seconds=self.delay, response_byte_cap=self.max_bytes,
            request_budget=self.max_requests, seconds_budget=self.seconds)
