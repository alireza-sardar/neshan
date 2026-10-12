"""One anonymous pooled client with streaming limits and pre-request redirect checks."""
import asyncio
import time
import zlib
from contextlib import asynccontextmanager
from urllib.parse import urljoin, urlsplit, parse_qs
import aiohttp
from .scope import audit_url, sitemap_link, public_link

class SourceError(ValueError):
    pass

class RetiredTrip(SourceError):
    def __init__(self,target,status):
        super().__init__('trip_redirected_to_retired_target')
        self.target,self.status=target,status

def decode_body(body, url, charset, limit, *, already_decoded=False):
    if urlsplit(url).path.endswith('.gz') and not already_decoded:
        decoder=zlib.decompressobj(16+zlib.MAX_WBITS)
        try:
            body=decoder.decompress(body,limit+1)
        except zlib.error:
            raise SourceError('invalid_gzip') from None
        if len(body)>limit or decoder.unconsumed_tail:
            raise SourceError('decoded_byte_limit')
        if not decoder.eof or decoder.unused_data:
            raise SourceError('invalid_gzip')
    return body.decode(charset or 'utf-8',errors='replace')

def collection_url(url):
    return audit_url(url) and (urlsplit(url).path in {'/trip.cfm','/tourlist.cfm','/robots.txt'} or sitemap_link(url))

class Client:
    def __init__(self, *, max_requests=180, seconds=600, delay=.8, max_bytes=4*1024*1024, concurrency=1):
        if concurrency not in {1,2,4} or not 1<=max_requests<=500 or not 1<=seconds<=1200 or not .8<=delay<=60 or not 1<=max_bytes<=4*1024*1024:
            raise ValueError('Invalid Dalahoo transport bounds')
        self.max_requests,self.seconds,self.delay,self.max_bytes=max_requests,seconds,delay,max_bytes
        self.session=None
        self.requests=self.decoded_bytes=0
        self.started=None
        self.next_request=0
        self.lock=asyncio.Lock()
        self.concurrency=concurrency
        self.slots=asyncio.Semaphore(concurrency)
        self.active_requests=self.peak_active_requests=0

    async def get(self,url):
        # Qualification admits at most four references; all starts share pacing.
        async with self.slots:
            if not collection_url(url):
                raise SourceError('out_of_scope')
            if self.started is None:
                self.started=time.monotonic()
            if self.session is None:
                self.session=aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=max(2,self.concurrency)),
                    cookie_jar=aiohttp.DummyCookieJar(),timeout=aiohttp.ClientTimeout(total=30),
                    headers={'User-Agent':'Neshan-Dalahoo-Public-Crawler/1.0'})
            for _ in range(5):
                if not collection_url(url):
                    raise SourceError('out_of_scope_redirect')
                remaining=await self.admit()
                try:
                    async with asyncio.timeout(remaining):
                        async with self.response(url) as response:
                            if response.status in {301,302,303,307,308}:
                                target=urljoin(url,response.headers.get('Location',''))
                                safe=public_link(target,url)
                                replaced=bool(safe and urlsplit(safe).path=='/trip.cfm' and
                                              parse_qs(urlsplit(safe).query).get('id')!=parse_qs(urlsplit(url).query).get('id'))
                                if urlsplit(url).path=='/trip.cfm' and safe and (urlsplit(safe).path=='/destination.cfm' or replaced):
                                    raise RetiredTrip(safe,response.status)
                                url=target
                                continue
                            if response.status in {404,410}:
                                raise SourceError('http_missing')
                            accepted={'text/html','application/xhtml+xml'}
                            if urlsplit(url).path=='/robots.txt':accepted={'text/plain'}
                            elif sitemap_link(url):accepted={'application/xml','text/xml','text/plain','application/gzip','application/x-gzip','application/octet-stream'}
                            if response.status!=200 or response.content_type not in accepted:
                                raise SourceError('unexpected_http_response')
                            body=bytearray()
                            async for chunk in response.content.iter_chunked(65536):
                                self.decoded_bytes+=len(chunk)
                                if len(body)+len(chunk)>self.max_bytes:
                                    raise SourceError('response_byte_limit')
                                body.extend(chunk)
                            text=decode_body(body,url,response.charset,self.max_bytes,
                                already_decoded=response.headers.get('Content-Encoding','').lower()=='gzip')
                            if urlsplit(url).path.endswith('.gz'):
                                self.decoded_bytes+=max(0,len(text.encode())-len(body))
                            return text,url
                except (aiohttp.ClientError,TimeoutError) as exc:
                    raise SourceError(type(exc).__name__) from None
            raise SourceError('redirect_hop_limit')

    @asynccontextmanager
    async def response(self,url):
        self.active_requests+=1
        self.peak_active_requests=max(self.peak_active_requests,self.active_requests)
        try:
            async with self.session.get(url,allow_redirects=False) as response:
                yield response
        finally:self.active_requests-=1

    async def admit(self):
        async with self.lock:
            remaining=max(0,self.seconds-(time.monotonic()-self.started))
            await asyncio.sleep(min(remaining,max(0,self.next_request-time.monotonic())))
            remaining=self.seconds-(time.monotonic()-self.started)
            if self.requests>=self.max_requests or remaining<=0:
                raise SourceError('operation_budget_exhausted')
            self.requests+=1
            self.next_request=time.monotonic()+self.delay
            return remaining

    async def close(self):
        if self.session:
            await self.session.close()
            self.session=None

    def metrics(self):
        return {'requests':self.requests,'decoded_bytes':self.decoded_bytes,'active_concurrency':self.concurrency,
                'peak_active_requests':self.peak_active_requests,'pool_limit':max(2,self.concurrency),
                'max_requests':self.max_requests,'seconds_budget':self.seconds,'response_byte_cap':self.max_bytes,'delay':self.delay}

    def exhausted(self):
        return self.requests>=self.max_requests or self.started is not None and time.monotonic()-self.started>=self.seconds
