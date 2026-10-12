"""One anonymous pooled client with streaming limits and pre-request redirect checks."""
import asyncio
import time
import zlib
from urllib.parse import urljoin, urlsplit
import aiohttp
from .scope import audit_url, sitemap_link

class SourceError(ValueError):
    pass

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
            if not collection_url(url):
                raise SourceError('out_of_scope')
            if self.started is None:
                self.started=time.monotonic()
            if self.session is None:
                self.session=aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=2),
                    cookie_jar=aiohttp.DummyCookieJar(),timeout=aiohttp.ClientTimeout(total=30),
                    headers={'User-Agent':'Neshan-Dalahoo-Public-Crawler/1.0'})
            for _ in range(5):
                if not collection_url(url):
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

    async def close(self):
        if self.session:
            await self.session.close()
            self.session=None

    def metrics(self):
        return {'requests':self.requests,'decoded_bytes':self.decoded_bytes,'active_concurrency':1,'pool_limit':2,
                'max_requests':self.max_requests,'seconds_budget':self.seconds,'response_byte_cap':self.max_bytes,'delay':self.delay}

    def exhausted(self):
        return self.requests>=self.max_requests or self.started is not None and time.monotonic()-self.started>=self.seconds
