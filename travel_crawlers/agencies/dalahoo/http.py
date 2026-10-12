"""One anonymous pooled client with streaming limits and pre-request redirect checks."""
import asyncio
import time
from urllib.parse import urljoin, urlsplit
import aiohttp
from .scope import audit_url

class SourceError(ValueError):
    pass

class Client:
    def __init__(self, *, max_requests=180, seconds=600, delay=.8, max_bytes=4*1024*1024):
        if not 1<=max_requests<=500 or not 1<=seconds<=1200 or not .8<=delay<=60 or not 1<=max_bytes<=4*1024*1024:
            raise ValueError('Invalid Dalahoo transport bounds')
        self.max_requests,self.seconds,self.delay,self.max_bytes=max_requests,seconds,delay,max_bytes
        self.session=None
        self.requests=self.decoded_bytes=0
        self.started=None
        self.next_request=0
        self.lock=asyncio.Lock()

    async def get(self,url):
        # No task fan-out; even external callers share this single active lane.
        async with self.lock:
            if not audit_url(url) or urlsplit(url).path not in {'/trip.cfm','/tourlist.cfm'}:
                raise SourceError('out_of_scope')
            if self.started is None:
                self.started=time.monotonic()
            if self.session is None:
                self.session=aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=2),
                    cookie_jar=aiohttp.DummyCookieJar(),timeout=aiohttp.ClientTimeout(total=30),
                    headers={'User-Agent':'Neshan-Dalahoo-Public-Crawler/1.0'})
            for _ in range(5):
                if not audit_url(url) or urlsplit(url).path not in {'/trip.cfm','/tourlist.cfm'}:
                    raise SourceError('out_of_scope_redirect')
                remaining=max(0,self.seconds-(time.monotonic()-self.started))
                await asyncio.sleep(min(remaining,max(0,self.next_request-time.monotonic())))
                remaining=self.seconds-(time.monotonic()-self.started)
                if self.requests>=self.max_requests or remaining<=0:
                    raise SourceError('operation_budget_exhausted')
                self.requests+=1
                self.next_request=time.monotonic()+self.delay
                try:
                    async with asyncio.timeout(remaining):
                        async with self.session.get(url,allow_redirects=False) as response:
                            if response.status in {301,302,303,307,308}:
                                url=urljoin(url,response.headers.get('Location',''))
                                continue
                            if response.status!=200 or response.content_type not in {'text/html','application/xhtml+xml'}:
                                raise SourceError('unexpected_http_response')
                            body=bytearray()
                            async for chunk in response.content.iter_chunked(65536):
                                self.decoded_bytes+=len(chunk)
                                if len(body)+len(chunk)>self.max_bytes:
                                    raise SourceError('response_byte_limit')
                                body.extend(chunk)
                            return body.decode(response.charset or 'utf-8',errors='replace'),url
                except (aiohttp.ClientError,TimeoutError) as exc:
                    raise SourceError(type(exc).__name__) from None
            raise SourceError('redirect_hop_limit')

    async def close(self):
        if self.session:
            await self.session.close()
            self.session=None

    def metrics(self):
        return {'requests':self.requests,'decoded_bytes':self.decoded_bytes,'active_concurrency':1,'pool_limit':2,
                'max_requests':self.max_requests,'seconds_budget':self.seconds,'response_byte_cap':self.max_bytes,'delay':self.delay}
