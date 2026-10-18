import json, uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import CrawlerCapabilities, RawTourObservation, TourReference
from .http import Client, SourceError
from .normalize import AGENCY, VERSION, normalize
from .store import Store

ROUTES={'istanbul':('THR','IST'),'antalya':('THR','AYT'),'ankara':('THR','ANK'),'dubai':('THR','DXB')}

def window_key(q): return ':'.join((q['departure'],q['arrival'],q['departureDate'],q['arrivalDate'],str(q['filters']['pagination']['pageIndex'])))
def route_for(url):
 parts=urlsplit(url); slug=parts.path.rstrip('/').split('/')[-1]
 if parts.scheme!='https' or parts.netloc!='www.eligasht.com' or slug not in ROUTES: raise ValueError('unsupported_or_unobserved_route_seed')
 return slug,ROUTES[slug]

class EligashtCrawler(BaseTravelCrawler):
 normalizer_version=VERSION
 def __init__(self,*,db=None,archive_db=None,max_requests=300,seconds=1200,delay=.9,force_refresh=False):
  if db and archive_db: raise ValueError('Specify db or archive_db, not both')
  self.path=Path(db or archive_db) if (db or archive_db) else agency_data_dir('eligasht')/'archive.sqlite3';self.store=None
  self.client=Client(max_requests=max_requests,seconds=seconds,delay=delay);self.archive_only=False;self.force_refresh=force_refresh;self.counts={'finished':0,'pending':0,'empty':0,'dropped_stock':0,'failed':0}
 @property
 def agency(self): return AGENCY
 @property
 def capabilities(self): return CrawlerCapabilities(fixed_departures=True,transport_details=True,availability=True,hotel_options=True,room_rates=True,traveler_rates=True,search_filters={'origin_city':'exact','destination':'exact','dates':'exact','duration':'exact','price':'partial','transport':'exact','availability':'exact','stars':'partial','meal_plan':'partial','live_quote':False})
 def _store(self):
  if not self.store:self.store=Store(self.path)
  return self.store
 async def refresh(self,scope,budget):
  self.archive_only=scope.archive_only
  if scope.archive_only:return
  # A URL carries only a source route. The page-owned date/nights manifest is
  # deliberately required; this provider never invents a calendar grid.
  manifest=agency_data_dir('eligasht')/'seed_windows.json'
  if not manifest.exists(): raise ValueError('source_date_nights_manifest_required')
  windows=json.loads(manifest.read_text())
  for row in windows:
   slug,codes=route_for(row['url'])
   q={'searchKey':'','departure':row.get('departure',codes[0]),'arrival':row.get('arrival',codes[1]),'departureDate':row['departureDate'],'arrivalDate':row['arrivalDate'],'flightClass':1,'passengers':[{'adultCount':2,'childAges':[0,0,0,0,0]}],'filters':{'pagination':{'pageIndex':1,'pageSize':500},'sortType':0,'isAscending':False,'text':'','filterGroups':{}}}
   try:
    data=await self.client.search(q)
    # The page itself polls this endpoint until the response is finished.
    # Retain an unfinished terminal state rather than treating it as empty.
    for _ in range(3):
     if (data.get('result') or {}).get('isFinished'): break
     data=await self.client.search(q)
    result=data.get('result') or {}; hotels=(result.get('hotels') or {}).get('items') or []
    status='finished' if result.get('isFinished') and hotels else 'empty' if result.get('isFinished') else 'pending';self.counts[status]+=1
    pagination=((result.get('hotels') or {}).get('pagination') or {})
    total=int(pagination.get('totalCount') or 0); pages=(total+499)//500
    # Full pagination is explicit: rows from every observed page are merged
    # under this search window before normalization.
    for page in range(2,pages+1):
     q2={**q,'filters':{**q['filters'],'pagination':{'pageIndex':page,'pageSize':500}}}
     more=await self.client.search(q2)
     for _ in range(3):
      if (more.get('result') or {}).get('isFinished'): break
      more=await self.client.search(q2)
     if not (more.get('result') or {}).get('isFinished'): raise ValueError('source_page_unfinished')
     hotels.extend(((more.get('result') or {}).get('hotels') or {}).get('items') or [])
    if result.get('isFinished'):
     result={**result,'hotels':{**(result.get('hotels') or {}),'items':hotels,'pagination':{**pagination,'pageCount':pages}}};data={**data,'result':result}
    self._store().save(window_key(q),q,data,utc(),status)
   except Exception as e:self.counts['failed']+=1;self._store().save(window_key(q),q,None,utc(),'failed',type(e).__name__)
 async def discover_tours(self,scope):
  for row in self._store().rows():
   q=json.loads(row['query_json']);yield TourReference(id='eligasht:'+row['id'],agency_id='eligasht',source_url=f'https://www.eligasht.com/tours/{q["arrival"].lower()}',source_kind='api_search',source_key=row['id'])
 async def collect_tour(self,ref):
  row=self._store().db.execute('SELECT * FROM windows WHERE id=?',(ref.source_key,)).fetchone()
  if not row:raise ValueError('unknown_source_window')
  import gzip
  return RawTourObservation(reference=ref,observed_at=row['observed_at'],payload={'query':json.loads(row['query_json']),'result':json.loads(gzip.decompress(row['result_gzip']))})
 def normalize_tour(self,observation): return self.validate(normalize(observation))
 def coverage(self): return {'scope':'manifest-backed source-published date/night windows only','window_counts':self.counts,'resource_bounds':self.client.metrics()}
 async def aclose(self):
  await self.client.close()
  if self.store:self.store.close();self.store=None
 async def __aenter__(self):return self
 async def __aexit__(self,*x):await self.aclose()
