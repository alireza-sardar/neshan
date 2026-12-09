"""Single-flight, paced, retry-bounded anonymous transport for public endpoints."""
import asyncio,json,random,time
import aiohttp

DEFAULT_MAX_REQUESTS = 2400
DEFAULT_SECONDS = 2400

class SourceError(ValueError): pass
class Client:
 def __init__(self,*,max_requests=DEFAULT_MAX_REQUESTS,seconds=DEFAULT_SECONDS,delay=.9,max_bytes=3*1024*1024,retries=2):
  if not(1<=max_requests<=DEFAULT_MAX_REQUESTS and 1<=seconds<=DEFAULT_SECONDS and .9<=delay<=60 and 0<=retries<=3): raise ValueError('invalid_eligasht_transport_bounds')
  self.max_requests,self.seconds,self.delay,self.max_bytes,self.retries=max_requests,seconds,delay,max_bytes,retries;self.session=None;self.requests=self.response_bytes=self.active_requests=self.peak_active_requests=self.retry_attempts=0;self.started=None;self.next_at=0;self.lock=asyncio.Lock()
 async def _permit(self):
  if self.started is None:self.started=time.monotonic()
  async with self.lock:
   await asyncio.sleep(max(0,self.next_at-time.monotonic()))
   if self.requests>=self.max_requests or time.monotonic()-self.started>=self.seconds:raise SourceError('operation_budget_exhausted')
   self.requests+=1;self.next_at=time.monotonic()+self.delay
  if self.session is None:self.session=aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=1),cookie_jar=aiohttp.DummyCookieJar(),timeout=aiohttp.ClientTimeout(total=20),headers={'User-Agent':'Neshan-Eligasht-Public-Crawler/1.0'})
 async def post(self,path,body):
  last=None
  for attempt in range(self.retries+1):
   try:
    await self._permit();self.active_requests+=1;self.peak_active_requests=max(self.peak_active_requests,self.active_requests)
    async with self.session.post('https://api2.eligasht.com'+path,json=body) as r:
     if r.status in (429,500,502,503,504):
      last=SourceError(f'http_{r.status}'); retry_after=r.headers.get('Retry-After')
      if attempt<self.retries:
       self.retry_attempts+=1;await asyncio.sleep(min(15,float(retry_after) if retry_after and retry_after.isdigit() else .5*(2**attempt)+random.random()*.2));continue
      raise last
     if r.status!=200:raise SourceError(f'http_{r.status}')
     chunks=bytearray()
     async for c in r.content.iter_chunked(65536):
      if len(chunks)+len(c)>self.max_bytes:raise SourceError('response_byte_limit')
      chunks.extend(c)
     self.response_bytes+=len(chunks)
     try:data=json.loads(chunks)
     except ValueError:raise SourceError('invalid_json')
     if not data.get('success'):raise SourceError('source_unsuccessful')
     return data
   except (aiohttp.ClientError,TimeoutError) as e:
    last=SourceError(type(e).__name__)
    if attempt>=self.retries:raise last
    self.retry_attempts+=1;await asyncio.sleep(.5*(2**attempt)+random.random()*.2)
   finally:self.active_requests=max(0,self.active_requests-1)
  raise last or SourceError('request_failed')
 async def search(self,body):return await self.post('/api/tour/search',body)
 async def rooms(self,body):return await self.post('/api/tour/rooms',body)
 async def search_flights(self,body):return await self.post('/api/tour/search-flights',body)
 async def close(self):
  if self.session:await self.session.close();self.session=None
 def snapshot(self): return {'requests':self.requests,'response_bytes':self.response_bytes,'elapsed_seconds':round(time.monotonic()-self.started,3) if self.started else 0}
 def metrics(self):return {'requests':self.requests,'response_bytes':self.response_bytes,'retry_attempts':self.retry_attempts,'peak_active_requests':self.peak_active_requests,'pool_limit':1,'delay_seconds':self.delay,'response_byte_cap':self.max_bytes,'request_budget':self.max_requests,'seconds_budget':self.seconds}
