import json, unittest
from datetime import datetime, timezone
from pathlib import Path
from travel_crawlers.domain import RawTourObservation, TourReference
from travel_crawlers.agencies.eligasht.normalize import normalize
from travel_crawlers.agencies.eligasht.provider import EligashtCrawler

ROOT=Path(__file__).parent/'fixtures'/'eligasht'/'search-result.json'
class EligashtTests(unittest.TestCase):
 def test_positive_room_and_flights_become_one_owned_offer(self):
  d=json.loads(ROOT.read_text()); ref=TourReference(id='eligasht:x',agency_id='eligasht',source_url='https://www.eligasht.com/tours/istanbul',source_kind='api_search',source_key='x')
  b=normalize(RawTourObservation(reference=ref,observed_at=datetime.now(timezone.utc).isoformat(),payload=d))
  self.assertTrue(b.product.currently_offered);self.assertEqual(len(b.offers),2);self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'200000000');self.assertEqual(b.offers[1].extra_attributes['room_stock_status'],'unknown_confirm_on_source')
  self.assertEqual(b.offers[0].accommodation_option_id,b.accommodation_options[0].id)
  self.assertEqual(b.offers[0].capacity,2);self.assertIsNone(b.offers[1].capacity)
  self.assertEqual(b.transport_options[0].extra_attributes['selected_flight_seats'],{'outbound':5,'inbound':5})
  self.assertEqual(b.offers[0].extra_attributes['cached_party'][0]['adultCount'],2)
  self.assertEqual(b.product.extra_attributes['card_family_id'], 'eligasht:package-family:THR:IST:3')
  self.assertEqual(b.product.extra_attributes['card_family_axes'], ['date', 'hotel', 'room', 'flight', 'price'])
 def test_offline_refresh_does_not_open_network(self):
  import asyncio,tempfile
  async def run():
   with tempfile.TemporaryDirectory() as td:
    c=EligashtCrawler(db=Path(td)/'a.sqlite3')
    await c.refresh(__import__('travel_crawlers.domain',fromlist=['CrawlScope']).CrawlScope(archive_only=True),__import__('travel_crawlers.domain',fromlist=['CrawlBudget']).CrawlBudget())
    self.assertEqual(c.client.requests,0);await c.aclose()
  asyncio.run(run())

class ScopeTests(unittest.TestCase):
 def test_scope_has_30_days_and_all_approved_stay_lengths(self):
  from datetime import date
  from travel_crawlers.agencies.eligasht.provider import planned_windows, ROUTES, NIGHTS
  rows=planned_windows(date(2026,10,18), None)
  self.assertEqual(len(rows),len(ROUTES)*30*len(NIGHTS))
  ist=[q for slug,_,q in rows if slug=='istanbul' and q['departureDate']=='2026-10-20']
  self.assertEqual({(datetime.fromisoformat(q['arrivalDate'])-datetime.fromisoformat(q['departureDate'])).days for q in ist},set(NIGHTS))

 def test_finished_empty_answer_is_persisted_without_network_normalization(self):
  import asyncio,tempfile
  from datetime import date
  from travel_crawlers.domain import CrawlScope,CrawlBudget
  async def run():
   with tempfile.TemporaryDirectory() as td:
    c=EligashtCrawler(db=Path(td)/'a.sqlite3',shard=0,today=date(2026,10,18),max_requests=650)
    async def fake(query):
     return {'success':True,'result':{'isFinished':True,'departureFlight':{'remainSeat':0},'arrivalFlight':{'remainSeat':0},'hotels':{'items':[],'pagination':{'totalCount':0}}}}
    c._finished_page=fake
    await c.refresh(CrawlScope(archive_only=False),CrawlBudget())
    self.assertEqual(c.counts['empty'], len(__import__('travel_crawlers.agencies.eligasht.provider',fromlist=['planned_windows']).planned_windows(date(2026,10,18),0)))
    self.assertEqual(c.client.requests,0)
    await c.aclose()
  asyncio.run(run())

class FlightShapeTests(unittest.TestCase):
 def test_nested_source_segment_owns_flight_fields(self):
  fixture=json.loads(ROOT.read_text())
  result=fixture['result']['result']
  for key, origin, destination, number in [('departureFlight','IKA','IST','IR 769'),('arrivalFlight','IST','IKA','IR 718')]:
   result[key]={'remainSeat':6,'segment':{'departureAirportCode':origin,'arrivalAirportCode':destination,'airlineName':'ایران ایر','flightNumber':number}}
  ref=TourReference(id='eligasht:nested',agency_id='eligasht',source_url='https://www.eligasht.com/tours/istanbul',source_kind='api_search',source_key='nested')
  bundle=normalize(RawTourObservation(reference=ref,observed_at=datetime.now(timezone.utc).isoformat(),payload=fixture))
  self.assertEqual(bundle.transport_options[0].segments[0].origin.code,'IKA')
  self.assertEqual(bundle.transport_options[0].segments[0].service_number,'IR 769')

class AvailabilityTests(unittest.TestCase):
 def test_zero_room_count_is_unknown_not_sold_out(self):
  d=json.loads(ROOT.read_text()); ref=TourReference(id='eligasht:z',agency_id='eligasht',source_url='https://www.eligasht.com/tours/istanbul',source_kind='api_search',source_key='z')
  bundle=normalize(RawTourObservation(reference=ref,observed_at=datetime.now(timezone.utc).isoformat(),payload=d))
  self.assertEqual(len(bundle.offers),2)
  self.assertEqual(bundle.offers[1].extra_attributes['room_stock_label'], 'تعداد اتاق اعلام نشده — موجودی در سایت تأیید شود')
 def test_explicit_offline_room_is_rejected(self):
  d=json.loads(ROOT.read_text()); d['result']['result']['hotels']['items'][1]['room']['isOfflineReservation']=True
  ref=TourReference(id='eligasht:o',agency_id='eligasht',source_url='https://www.eligasht.com/tours/istanbul',source_kind='api_search',source_key='o')
  bundle=normalize(RawTourObservation(reference=ref,observed_at=datetime.now(timezone.utc).isoformat(),payload=d))
  self.assertEqual(len(bundle.offers),1)
  self.assertEqual(bundle.product.extra_attributes['rejected_row_counts'], {'offline_reservation': 1})

class ArchiveStreamingTests(unittest.TestCase):
 def test_page_payloads_are_persisted_separately(self):
  import tempfile
  from travel_crawlers.agencies.eligasht.store import Store
  with tempfile.TemporaryDirectory() as td:
   store=Store(Path(td)/'archive.sqlite3')
   try:
    key='THR:IST:2026-10-20:2026-10-23:1'
    store.save_page(key, 2, {'result': {'hotels': {'items': [{'id': 2}]}}})
    store.save_page(key, 1, {'result': {'hotels': {'items': [{'id': 1}]}}})
    self.assertEqual([p['result']['hotels']['items'][0]['id'] for p in store.page_payloads(key)], [1, 2])
   finally: store.close()

class AuditRegressionTests(unittest.TestCase):
 def _raw(self, data):
  return RawTourObservation(reference=TourReference(id='eligasht:a',agency_id='eligasht',source_url='https://www.eligasht.com/tours/istanbul',source_kind='api_search',source_key='audit'),observed_at=datetime.now(timezone.utc).isoformat(),payload=data)
 def test_cached_room_page_expands_distinct_choices_and_preserves_party_total(self):
  d=json.loads(ROOT.read_text()); hotel=d['result']['result']['hotels']['items'][0];hotel['location']='Taksim'
  rooms={'success':True,'result':{'rooms':{'items':[{'roomId':'r1','title':'  Standard   Double ','boardTitle':'صبحانه','remainRoom':0,'price':{'currencyCode':'Toman','amount':20000000}}, {'roomId':'r2','title':'Twin','boardTitle':'صبحانه','remainRoom':7,'price':{'currencyCode':'Toman','amount':22000000}}]}}}
  d['pages']=[d['result']];d['room_pages']={str(hotel['id']):rooms}
  b=normalize(self._raw(d)); selected=[o for o in b.offers if o.source_offer_id.startswith(str(hotel['id']))]
  self.assertEqual(len(selected),3);self.assertEqual(selected[0].price_lines[0].charge_basis,'per_booking');self.assertEqual(selected[0].price_lines[0].components[0].amount_decimal,'200000000')
  self.assertIn('derived_from_fixed_party_total',selected[0].price_lines[1].quality_flags);self.assertEqual(selected[0].availability_status,'available')
  self.assertEqual(b.hotels[0].location.district, 'Taksim')
 def test_flight_keeps_iata_city_times_baggage_and_ids(self):
  d=json.loads(ROOT.read_text()); r=d['result']['result'];r['departureFlight']={'id':'go','remainSeat':4,'isCharter':True,'flightTypeTitle':'چارتری','segment':{'departureAirportCode':'IKA','arrivalAirportCode':'IST','departureTime':'08:45','arrivalTime':'11:15','airlineCode':'QB','airlineName':'قشم ایر','flightNumber':' 2213. ','allowedBaggageWeight':30}}
  r['arrivalFlight']={'id':'back','remainSeat':4,'segment':{'departureAirportCode':'IST','arrivalAirportCode':'IKA','departureTime':'10:50','arrivalTime':'14:15'}}
  b=normalize(self._raw(d));s=b.transport_options[0].segments[0]
  self.assertEqual((s.origin.code,s.origin.city),('IKA','تهران'));self.assertEqual(s.departure_datetime,'2026-10-20T08:45:00');self.assertEqual(s.baggage_allowance['allowedBaggageWeight'],30);self.assertEqual(b.transport_options[0].extra_attributes['selected_flight_ids']['outbound'],'go')
 def test_store_preserves_previous_generation_until_complete_replacement(self):
  import tempfile
  from travel_crawlers.agencies.eligasht.store import Store
  with tempfile.TemporaryDirectory() as td:
   st=Store(Path(td)/'x.sqlite3'); key='k';old=st.begin_capture(key);st.save_capture_page(key,old,1,{'old':1});st.save(key,{}, {'x':1},'2026-01-01T00:00:00Z','positive',generation=old);st.promote_capture(key,old,1)
   new=st.begin_capture(key);st.save_capture_page(key,new,1,{'new':1})
   self.assertEqual(list(st.page_payloads(key))[0],{'old':1});st.close()

class NonblockingRoomTests(unittest.TestCase):
 def test_base_generation_promotes_without_room_expansion(self):
  import asyncio,tempfile
  from travel_crawlers.agencies.eligasht.provider import EligashtCrawler
  async def run():
   with tempfile.TemporaryDirectory() as td:
    c=EligashtCrawler(db=Path(td)/'x.sqlite3')
    q={'searchKey':'','departure':'THR','arrival':'IST','departureDate':'2026-10-20','arrivalDate':'2026-10-23','filters':{'pagination':{'pageIndex':1,'pageSize':500}}}
    async def page(query):
     return {'success':True,'result':{'isFinished':True,'search':{'searchKey':'k'},'departureFlight':{'id':'go','remainSeat':2},'arrivalFlight':{'id':'back','remainSeat':2},'hotels':{'items':[{'id':'h'}],'pagination':{'pageIndex':1,'pageSize':500,'totalCount':1}}}}
    c._finished_page=page
    data,status,_=await c._collect_window(q); key='THR:IST:2026-10-20:2026-10-23:1';c._store().save(key,q,data,'2026-10-18T00:00:00Z',status,generation=data['capture_generation'])
    self.assertEqual(status,'positive');self.assertEqual(c._store().page_count(key),1);self.assertIsNone(c._store().room_expansion(key,'k',('go','back'),'h',datetime.now(timezone.utc)))
    await c.aclose()
  asyncio.run(run())

class LegacyArchiveTests(unittest.TestCase):
 def test_legacy_generation_is_read_as_active_without_network(self):
  import gzip,sqlite3,tempfile,json
  from travel_crawlers.agencies.eligasht.store import Store
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'legacy.sqlite3'; db=sqlite3.connect(p)
   db.executescript('CREATE TABLE windows(id TEXT PRIMARY KEY,query_json TEXT NOT NULL,result_gzip BLOB,observed_at TEXT,status TEXT NOT NULL,reason TEXT); CREATE TABLE window_pages(window_id TEXT NOT NULL,page_index INTEGER NOT NULL,result_gzip BLOB NOT NULL,PRIMARY KEY(window_id,page_index));')
   db.execute('INSERT INTO windows VALUES(?,?,?,?,?,?)',('w','{}',gzip.compress(b'{}'),'2026-10-18T00:00:00Z','positive',None))
   payload={'result':{'hotels':{'items':[{'id':'h'}]}}}
   db.execute('INSERT INTO window_pages VALUES(?,?,?)',('w',1,gzip.compress(json.dumps(payload).encode())))
   db.commit();db.close()
   st=Store(p); row=next(st.rows());self.assertEqual(row['active_generation'],'');self.assertEqual(st.page_count('w'),1);self.assertEqual(list(st.page_payloads('w'))[0]['result']['hotels']['items'][0]['id'],'h');st.close()

class GenerationRetentionTests(unittest.TestCase):
 def test_current_and_previous_complete_generations_are_retained(self):
  import tempfile
  from travel_crawlers.agencies.eligasht.store import Store
  with tempfile.TemporaryDirectory() as td:
   st=Store(Path(td)/'archive.sqlite3'); key='w'
   st.save(key,{}, {'capturing': True}, '2026-01-01T00:00:00Z', 'capturing')
   for label in ('one','two','three'):
    gen=st.begin_capture(key);st.save_capture_page(key,gen,1,{'generation':label});st.promote_capture(key,gen,1)
   generations=[r[0] for r in st.db.execute('SELECT DISTINCT generation FROM window_pages WHERE window_id=?',(key,))]
   self.assertEqual(len(generations),2);self.assertEqual(list(st.page_payloads(key))[0]['generation'],'three');st.close()

class FlightAlternativeTests(unittest.TestCase):
 def test_cached_alternative_uses_evidenced_signed_delta_from_package_baseline(self):
  d=json.loads(ROOT.read_text()); hotel=d['result']['result']['hotels']['items'][0]
  d['result']['result']['departureFlight']['id']='selected-go'
  baseline={'id':'selected-go','remainSeat':5,'totalPrice':{'currencyCode':'Toman','amount':0},
            'adultTotalPrice':{'currencyCode':'Toman','amount':10000000}}
  alternative={'id':'go-alt','remainSeat':3,'isCharter':True,'airlineCode':'QB','airlineName':'قشم ایر',
               'departureAirportCode':'IKA','arrivalAirportCode':'IST',
               'departureDate':'2026-10-20T06:30:00','arrivalDate':'2026-10-20T09:15:00',
               'departureTime':'06:30','arrivalTime':'09:15','flightNumber':' 2213 ',
               'allowedBaggageWeight':30,'totalPrice':{'currencyCode':'Toman','amount':150000},
               'adultTotalPrice':{'currencyCode':'Toman','amount':25000000}}
  d['flight_pages']={(str(hotel['id']),'4'):{'result':{'flights':[baseline,alternative]}}}
  b=normalize(AuditRegressionTests()._raw(d))
  default=[o for o in b.offers if o.source_offer_id=='10:4'][0]
  alternate=[o for o in b.offers if o.source_offer_id=='10:4:flight:go-alt'][0]
  self.assertEqual(len(b.transport_options),2)
  self.assertEqual(default.transport_option_id,b.transport_options[0].id)
  self.assertTrue(b.transport_options[0].extra_attributes['is_default_flight_pair'])
  self.assertFalse(next(t for t in b.transport_options if t.id==alternate.transport_option_id).extra_attributes['is_default_flight_pair'])
  self.assertEqual(alternate.accommodation_option_id,default.accommodation_option_id)
  self.assertEqual(alternate.price_lines[0].charge_basis,'per_booking')
  self.assertEqual(default.price_lines[0].components[0].amount_decimal,'200000000')
  self.assertEqual(alternate.price_lines[0].components[0].amount_decimal,'201500000')
  self.assertEqual(alternate.extra_attributes['flight_price_delta']['amount'],150000)
  self.assertEqual(alternate.extra_attributes['package_price_evidence'],'selected_package_total_plus_same_response_signed_flight_delta')
  self.assertIn('derived_from_fixed_party_total',alternate.price_lines[1].quality_flags)
  segment=next(t for t in b.transport_options if t.id==alternate.transport_option_id).segments[0]
  self.assertEqual((segment.origin.code,segment.destination.code,segment.departure_datetime),('IKA','IST','2026-10-20T06:30:00'))
 def test_alternative_without_same_response_zero_baseline_is_transport_only(self):
  d=json.loads(ROOT.read_text()); hotel=d['result']['result']['hotels']['items'][0]
  d['result']['result']['departureFlight']['id']='selected-go'
  alternative={'id':'go-alt','remainSeat':3,'departureAirportCode':'IKA','arrivalAirportCode':'IST',
               'totalPrice':{'currencyCode':'Toman','amount':56100000},'adultTotalPrice':{'currencyCode':'Toman','amount':0}}
  d['flight_pages']={(str(hotel['id']),'4'):{'result':{'flights':[alternative]}}}
  b=normalize(AuditRegressionTests()._raw(d))
  self.assertEqual(len(b.offers),2)
  self.assertEqual(len(b.transport_options),2)
  option=b.transport_options[-1]
  self.assertEqual(option.extra_attributes['flight_price_delta']['amount'],56100000)
  self.assertFalse(option.extra_attributes['flight_price_delta']['usable_as_package_price'])
  self.assertEqual(b.product.extra_attributes['alternative_flight_counts'],
                   {'flight_options':1,'package_offers':0,'unpriced_options':1})
  self.assertEqual(b.product.extra_attributes['rejected_row_counts']['alternative_package_total_unverified'],1)
 def test_negative_delta_can_lower_package_only_when_source_evidences_it(self):
  d=json.loads(ROOT.read_text()); hotel=d['result']['result']['hotels']['items'][0]
  d['result']['result']['departureFlight']['id']='selected-go'
  baseline={'id':'selected-go','remainSeat':5,'totalPrice':{'currencyCode':'Toman','amount':0}}
  cheaper={'id':'go-cheaper','remainSeat':3,'totalPrice':{'currencyCode':'Toman','amount':-100000}}
  d['flight_pages']={(str(hotel['id']),'4'):{'result':{'flights':[baseline,cheaper]}}}
  b=normalize(AuditRegressionTests()._raw(d))
  default=[o for o in b.offers if o.source_offer_id=='10:4'][0]
  alternative=[o for o in b.offers if o.source_offer_id=='10:4:flight:go-cheaper'][0]
  self.assertLess(int(alternative.price_lines[0].components[0].amount_decimal),
                  int(default.price_lines[0].components[0].amount_decimal))
  self.assertEqual(alternative.extra_attributes['flight_price_delta']['amount'],-100000)
 def test_missing_or_unusable_alternative_does_not_change_default_offer(self):
  d=json.loads(ROOT.read_text()); hotel=d['result']['result']['hotels']['items'][0]
  d['flight_pages']={(str(hotel['id']),'4'):{'result':{'flights':[{'id':'sold','remainSeat':0,'totalPrice':{'currencyCode':'Toman','amount':1}}]}}}
  b=normalize(AuditRegressionTests()._raw(d))
  self.assertEqual(len(b.offers),2);self.assertEqual(len(b.transport_options),1)
  self.assertEqual(b.product.extra_attributes['rejected_row_counts']['no_alternative_flight_seat'],1)

class PhaseBudgetTests(unittest.TestCase):
 def test_base_windows_finish_before_optional_enrichment(self):
  import asyncio, tempfile
  from datetime import date
  from unittest.mock import patch
  from travel_crawlers.domain import CrawlBudget, CrawlScope
  from travel_crawlers.agencies.eligasht.provider import window_key
  async def run():
   with tempfile.TemporaryDirectory() as td:
    crawler=EligashtCrawler(db=Path(td)/'archive.sqlite3', today=date(2026,10,18))
    queries=[]
    for arrival in ('IST','AYT'):
     queries.append(('x',0,{'searchKey':'','departure':'THR','arrival':arrival,
       'departureDate':'2026-10-20','arrivalDate':'2026-10-23',
       'filters':{'pagination':{'pageIndex':1,'pageSize':500}}}))
    order=[]; payloads={}
    async def collect(query):
     key=window_key(query); order.append('base:'+query['arrival'])
     payload={'result':{'search':{'searchKey':'source-'+query['arrival']},
       'departureFlight':{'id':'go'},'arrivalFlight':{'id':'back'},
       'hotels':{'pagination':{'totalCount':1},'items':[]}}}
     payloads[key]=payload
     return payload, 'positive', None
    async def rooms(key, query, data, remaining):
     order.append('room:'+query['arrival']); return 0
    async def flights(key, data, remaining):
     order.append('flight:'+data['result']['search']['searchKey'][-3:]); return 0
    crawler._collect_window=collect; crawler._expand_rooms=rooms; crawler._expand_flights=flights
    crawler._store().window_payload=lambda key: payloads[key]
    with patch('travel_crawlers.agencies.eligasht.provider.planned_windows', return_value=queries):
     await crawler.refresh(CrawlScope(archive_only=False), CrawlBudget())
    self.assertEqual(order[:2], ['base:IST','base:AYT'])
    self.assertEqual(order[2:], ['room:IST','flight:IST','room:AYT','flight:AYT'])
    self.assertEqual(crawler.counts['phase_metrics']['base']['requests'], 0)
    await crawler.aclose()
  asyncio.run(run())

class TransportRetryTests(unittest.TestCase):
 class Content:
  def __init__(self, body): self.body=body
  async def iter_chunked(self, _size): yield self.body
 class Response:
  def __init__(self, status, body=b'{"success":true}', headers=None):
   self.status=status;self.headers=headers or {};self.content=TransportRetryTests.Content(body)
  async def __aenter__(self): return self
  async def __aexit__(self,*_): return False
 class Session:
  def __init__(self, responses): self.responses=list(responses);self.calls=0
  def post(self,*_args,**_kwargs):
   self.calls+=1; item=self.responses.pop(0)
   if isinstance(item,BaseException): raise item
   return item
 async def _post(self, responses, retries=2):
  from unittest.mock import patch
  from travel_crawlers.agencies.eligasht.http import Client
  sleeps=[]
  async def sleep(seconds): sleeps.append(seconds)
  client=Client(max_requests=10, seconds=60, delay=.9, retries=retries);session=self.Session(responses);client.session=session
  with patch('travel_crawlers.agencies.eligasht.http.asyncio.sleep', sleep), patch('travel_crawlers.agencies.eligasht.http.random.random', return_value=0):
   try: result=await client.post('/api/test',{})
   except Exception as exc: return client,session,sleeps,exc
  return client,session,sleeps,result
 def test_429_honors_retry_after_then_succeeds(self):
  import asyncio
  client,session,sleeps,result=asyncio.run(self._post([self.Response(429,headers={'Retry-After':'2'}),self.Response(200)]))
  self.assertEqual(result,{'success':True});self.assertEqual(session.calls,2);self.assertEqual(client.retry_attempts,1);self.assertIn(2.0,sleeps)
 def test_503_retries_then_succeeds(self):
  import asyncio
  client,session,_sleeps,result=asyncio.run(self._post([self.Response(503),self.Response(200)]))
  self.assertEqual(result,{'success':True});self.assertEqual(session.calls,2);self.assertEqual(client.retry_attempts,1)
 def test_timeout_exhaustion_is_bounded(self):
  import asyncio
  client,session,_sleeps,error=asyncio.run(self._post([TimeoutError(),TimeoutError(),TimeoutError()]))
  self.assertEqual(str(error),'TimeoutError');self.assertEqual(session.calls,3);self.assertEqual(client.retry_attempts,2)
 def test_invalid_json_is_not_retried(self):
  import asyncio
  client,session,_sleeps,error=asyncio.run(self._post([self.Response(200,b'not-json')]))
  self.assertEqual(str(error),'invalid_json');self.assertEqual(session.calls,1);self.assertEqual(client.retry_attempts,0)
