"""Single-flight bounded anonymous transport for the observed public API."""
import asyncio, time
import aiohttp

class SourceError(ValueError): pass

class Client:
    def __init__(self, *, max_requests=1300, seconds=1800, delay=.9, max_bytes=3*1024*1024):
        if not (1 <= max_requests <= 1300 and 1 <= seconds <= 1800 and .9 <= delay <= 60):
            raise ValueError('invalid_eligasht_transport_bounds')
        self.max_requests,self.seconds,self.delay,self.max_bytes=max_requests,seconds,delay,max_bytes
        self.session=None; self.requests=self.response_bytes=self.active_requests=self.peak_active_requests=0
        self.started=None; self.next_at=0; self.lock=asyncio.Lock()
    async def search(self, body):
        if self.started is None: self.started=time.monotonic()
        async with self.lock:
            await asyncio.sleep(max(0,self.next_at-time.monotonic()))
            if self.requests >= self.max_requests or time.monotonic()-self.started >= self.seconds: raise SourceError('operation_budget_exhausted')
            self.requests += 1; self.next_at=time.monotonic()+self.delay
        if self.session is None:
            self.session=aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=1),cookie_jar=aiohttp.DummyCookieJar(),timeout=aiohttp.ClientTimeout(total=20),headers={'User-Agent':'Neshan-Eligasht-Public-Crawler/1.0'})
        self.active_requests+=1; self.peak_active_requests=max(self.peak_active_requests,self.active_requests)
        try:
            async with self.session.post('https://api2.eligasht.com/api/tour/search',json=body) as r:
                if r.status != 200: raise SourceError(f'http_{r.status}')
                chunks=bytearray()
                async for c in r.content.iter_chunked(65536):
                    if len(chunks)+len(c)>self.max_bytes: raise SourceError('response_byte_limit')
                    chunks.extend(c)
                self.response_bytes+=len(chunks)
                try: data=__import__('json').loads(chunks)
                except ValueError: raise SourceError('invalid_json')
                if not data.get('success'): raise SourceError('source_unsuccessful')
                return data
        except (aiohttp.ClientError,TimeoutError) as e: raise SourceError(type(e).__name__) from None
        finally: self.active_requests-=1
    async def close(self):
        if self.session: await self.session.close();self.session=None
    def metrics(self): return {'requests':self.requests,'response_bytes':self.response_bytes,'peak_active_requests':self.peak_active_requests,'pool_limit':1,'delay_seconds':self.delay,'response_byte_cap':self.max_bytes,'request_budget':self.max_requests,'seconds_budget':self.seconds}
