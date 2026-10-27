"""Single-flight anonymous HTTP with explicit admission and decoded byte bounds."""
import asyncio
import time
from urllib.parse import urljoin, urlsplit

import aiohttp


class SourceError(ValueError):
    """Sanitized diagnostic code; never carries an upstream URL or payload."""


def public_url(url):
    try:
        u = urlsplit(url)
        if u.scheme != 'https' or u.username or u.password or u.port not in (None,443) or u.fragment:
            return False
        if u.hostname == 'ws.alibaba.ir':
            return u.path.startswith(('/api/v1/tour/available-api/available/', '/api/v3/tour/available-api/available/'))
        return u.hostname == 'www.alibaba.ir' and (u.path in {'/tour','/robots.txt','/sitemap.xml','/api/group-tours'} or
            u.path.startswith(('/tour/','/gtour/','/api/group-tour-dates','/sitemap')))
    except (TypeError,ValueError):
        return False


class Client:
    def __init__(self, *, max_requests=120, seconds=300, delay=.9, max_bytes=4*1024*1024,
            max_total_bytes=96*1024*1024):
        if (not 1 <= max_requests <= 1000 or not 1 <= seconds <= 1800 or not .9 <= delay <= 60 or
                not 1 <= max_bytes <= 4*1024*1024 or not max_bytes <= max_total_bytes <= 512*1024*1024):
            raise ValueError('invalid_alibaba_transport_bounds')
        self.max_requests,self.seconds,self.delay,self.max_bytes=max_requests,seconds,delay,max_bytes
        self.max_total_bytes=max_total_bytes
        self.session=None
        self.requests=self.response_bytes=self.active=self.peak_active=self.retries=0
        self.started=None
        self.next_at=0
        self.lock=asyncio.Lock()

    def exhausted(self):
        return self.requests>=self.max_requests or self.started is not None and time.monotonic()-self.started>=self.seconds

    async def get(self,url):
        if not public_url(url):
            raise SourceError('out_of_scope')
        async with self.lock:
            if self.started is None:
                self.started=time.monotonic()
            redirects=retries=0
            while True:
                wait=max(0,self.next_at-time.monotonic())
                remaining=self.seconds-(time.monotonic()-self.started)
                if self.exhausted() or wait>=remaining:
                    raise SourceError('operation_budget_exhausted')
                if wait:
                    await asyncio.sleep(wait)
                if self.exhausted():
                    raise SourceError('operation_budget_exhausted')
                if self.session is None:
                    self.session=aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=1),
                        cookie_jar=aiohttp.DummyCookieJar(),trust_env=False,
                        headers={'User-Agent':'Neshan-Alibaba-Public-Crawler/1.0 (bounded read-only)'})
                self.requests+=1
                self.next_at=time.monotonic()+self.delay
                self.active+=1
                self.peak_active=max(self.peak_active,self.active)
                retry=False
                try:
                    timeout=aiohttp.ClientTimeout(total=min(15,self.seconds-(time.monotonic()-self.started)))
                    async with self.session.get(url,allow_redirects=False,timeout=timeout) as response:
                        if response.status in {301,302,303,307,308}:
                            target=urljoin(url,response.headers.get('Location',''))
                            if not public_url(target):
                                raise SourceError('out_of_scope_redirect')
                            redirects+=1
                            if redirects>3:
                                raise SourceError('redirect_hop_limit')
                            url=target
                            continue
                        if response.status in {429,502,503,504} and retries<1:
                            # Do not hammer a long Retry-After; leave the unit resumable.
                            retry_after=response.headers.get('Retry-After','')
                            if retry_after and (not retry_after.isdigit() or int(retry_after)>5):
                                raise SourceError('source_throttled')
                            self.next_at=max(self.next_at,time.monotonic()+max(2,int(retry_after or 0)))
                            retry=True
                        elif response.status!=200:
                            raise SourceError('http_'+str(response.status))
                        else:
                            body=bytearray()
                            async for chunk in response.content.iter_chunked(65536):
                                if len(body)+len(chunk)>self.max_bytes:
                                    raise SourceError('response_byte_limit')
                                if self.response_bytes+len(chunk)>self.max_total_bytes:
                                    raise SourceError('operation_byte_budget_exhausted')
                                self.response_bytes+=len(chunk)
                                body.extend(chunk)
                            return body.decode('utf-8',errors='strict'),url
                except (aiohttp.ClientError,TimeoutError):
                    if retries>=1:
                        raise SourceError('network_request_failed') from None
                    retry=True
                    self.next_at=max(self.next_at,time.monotonic()+2)
                finally:
                    self.active-=1
                if retry:
                    retries+=1
                    self.retries+=1

    async def close(self):
        if self.session is not None:
            await self.session.close()
            self.session=None

    def metrics(self):
        return dict(requests=self.requests,response_bytes=self.response_bytes,retries=self.retries,
            peak_active_requests=self.peak_active,pool_limit=1,delay_seconds=self.delay,
            response_byte_cap=self.max_bytes,total_byte_budget=self.max_total_bytes,
            request_budget=self.max_requests,seconds_budget=self.seconds)
