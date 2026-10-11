"""Source quote semantics, exact constraints, cache/admission and public API gates."""
import asyncio
import copy
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from travel_crawlers.domain import QuoteRequest, QuoteResult
from travel_crawlers.agencies.tahagasht.quotes import LiveQuotes, payload, flights, hotels
from travel_crawlers.agencies.tahagasht.http import SourceError
from travel_crawlers.agencies.tahagasht.html import category, snapshot, entities
from travel_crawlers.agencies.tahagasht.http_crawl import category_cards

CONFIG={'origin-code':'THR','origin-city-en':'Tehran','origin-city-fa':'تهران','origin-country-code':'IR','origin-text':'Tehran|is_all',
 'dest-code':'IST','dest-city-en':'Istanbul','dest-country-code':'TR','dest-text':'Istanbul|not_is_all','tag-ids':'385','tour-package-search':'1'}

def request(**kwargs):
 return QuoteRequest(agency_id='tahagasht',tour_id='test',start_date=(date.today()+timedelta(days=2)).isoformat(),
 end_date=(date.today()+timedelta(days=5)).isoformat(),party={'travelers':[{'id':'a','category':'adult'},{'id':'b','category':'adult'}]},**kwargs)

def inventory(rq):
 # Compact schema fixture from the 11 October CDP flow; deterministic amounts/routes.
 airport=lambda code,city:{'code':code,'cityNames':[{'language':'en','name':city}]}
 leg=lambda orig,dest,day:{'departureAirport':orig,'arrivalAirport':dest,'departureDateTime':day+'T12:00:00',
 'arrivalDateTime':day+'T16:00:00','airline':{'operating':{'code':'X2','names':[{'language':'en','name':'Soroush Air'}]}},'rbd':{'statusCode':'A','quantity':9}}
 thr,ist=airport('IKA','Tehran'),airport('IST','Istanbul')
 return {'airLowFareSearchRS':{'success':True,'pricedItineraries':[{'originDestinationOptions':[{'flightSegments':[leg(thr,ist,rq.start_date)]},{'flightSegments':[leg(ist,thr,rq.end_date)]}],
 'pricingInfo':{'itinTotalFare':{'equivFare':{'amount':'996599160','currency':'IRR'},'totalFare':{'amount':'967572000','currency':'IRR'}}},'bookingData':'PRIVATE'}]},
 'hotelAvailRS':{'success':True,'hotelStays':[{'status':'OPEN','tags':[385],'hotelCodeContext':'PRIVATE',
 'basicPropertyInfo':{'hotelCode':'74814','hotelName':'Taxim Hill Hotel','rate':4},'minPrice':{'finalAmount':'1893292000','currency':'IRR'}}]}}

def rooms():
 return {'success':True,'hotelStays':[{'status':'OPEN','basicPropertyInfo':{'hotelCode':'74814'},'roomTypes':[{'roomTypeCode':'650_0-0','roomTitles':[{'title':'Room STANDARD','language':'en'}],'mealPlanCode':'RO'}],
 'roomStays':[{'roomTypeCodes':['650_0-0'],'totalPrice':{'finalAmount':'1893292000','amountAfterTax':'1893292000','currency':'IRR'},'bookingData':'PRIVATE'}]}]}

class Client:
 def __init__(self,rq):self.rq=rq;self.calls=[];self.air=inventory(rq);self.rooms=rooms();self.gate=None
 async def post_json(self,path,body):
  self.calls.append((path,copy.deepcopy(body)))
  if self.gate:await self.gate.wait()
  return copy.deepcopy(self.air if path.endswith('airhotelsearch') else self.rooms)

class QuoteTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.patch=patch('travel_crawlers.agencies.tahagasht.quotes.configurations',return_value=[CONFIG]);self.patch.start()
  self.rq=request();self.client=Client(self.rq);self.engine=LiveQuotes(client=self.client,persist=False)
 async def asyncTearDown(self):await self.engine.close();self.patch.stop()
 async def test_associated_components_and_expiry_cache(self):
  result=await self.engine.quote(self.rq);q=QuoteResult.model_validate(result['quote']);self.assertEqual(q.status,'success');self.assertIsNone(q.complete_total)
  live=q.offers[0].extra_attributes['live'];self.assertEqual(live['source_display_total'],{'IRR':'2889891160'})
  self.assertEqual(live['rooms'][0]['meal_plan'],'RO');self.assertEqual(live['rooms_count'],1)
  self.assertEqual([p.charge_basis for p in q.offers[0].price_components],['per_booking','per_booking'])
  self.assertNotIn('PRIVATE',json.dumps(result));self.assertEqual(self.client.calls[1][1]['hotelCodes'][0]['hotelCodeContext'],'PRIVATE')
  cached=await self.engine.quote(self.rq);self.assertTrue(cached['cached']);self.assertEqual(len(self.client.calls),2)
  self.assertEqual(cached['quote']['observed_at'],q.observed_at)
  self.engine.clock=lambda:10**12;await self.engine.quote(self.rq);self.assertEqual(len(self.client.calls),4)
 async def test_no_airline_or_exact_airport_substitution(self):
  with patch('travel_crawlers.agencies.tahagasht.quotes.configurations',return_value=[{**CONFIG,'expected-airline-codes':'W5'}]):
   self.assertEqual((await self.engine.quote(self.rq))['quote']['status'],'unavailable')
  self.assertEqual(len(self.client.calls),1)
  exact={**CONFIG,'origin-text':'Tehran|not_is_all'};self.assertEqual(flights(inventory(self.rq)['airLowFareSearchRS'],exact,self.rq),[])
 async def test_missing_tags_prices_and_empty_or_wrong_room(self):
  del self.client.air['hotelAvailRS']['hotelStays'][0]['tags']
  result=await self.engine.quote(self.rq);self.assertEqual(result['quote']['status'],'partial');self.assertEqual(result['quote']['availability'],'unknown')
  self.assertIn('hotel_tag_association_unverified',result['quote']['errors'])
  self.engine.cache.clear();del self.client.air['airLowFareSearchRS']['pricedItineraries'][0]['pricingInfo']
  result=await self.engine.quote(self.rq);self.assertEqual(result['quote']['offers'][0]['extra_attributes']['live']['source_display_total'],{})
  self.engine.cache.clear();self.client.rooms={'hotelStays':[],'error':'There is no result'}
  self.assertEqual((await self.engine.quote(self.rq))['quote']['status'],'unavailable')
  self.engine.cache.clear();self.client.rooms=rooms();self.client.rooms['hotelStays'][0]['basicPropertyInfo']['hotelCode']='wrong'
  self.assertEqual((await self.engine.quote(self.rq))['quote']['errors'],['room_hotel_mismatch'])
 async def test_coalescing_bounded_admission_and_cancellation_cleanup(self):
  self.client.gate=asyncio.Event()
  first=asyncio.create_task(self.engine.quote(self.rq));duplicate=asyncio.create_task(self.engine.quote(self.rq))
  for _ in range(5):await asyncio.sleep(0)
  second=request(requested_currency='IRR');other=asyncio.create_task(self.engine.quote(second))
  for _ in range(5):await asyncio.sleep(0)
  busy=await self.engine.quote(request(nationality='IR'));self.assertEqual(busy['quote']['errors'],['quote_service_busy'])
  first.cancel();await asyncio.gather(first,return_exceptions=True);self.client.gate.set()
  a,b=await asyncio.gather(duplicate,other);self.assertEqual(a['quote']['status'],'success');self.assertEqual(len(self.client.calls),4);self.assertFalse(self.engine.pending)
 async def test_persistence_is_bounded_and_private(self):
  with tempfile.TemporaryDirectory() as tmp:
   self.engine.archive_db=Path(tmp)/'archive.db';self.engine.persist=True
   result=await self.engine.quote(self.rq)
   raw=(Path(tmp)/'live-quotes.sqlite3').read_bytes();self.assertNotIn(b'PRIVATE',raw)
   self.assertEqual((Path(tmp)/'live-quotes.sqlite3').stat().st_mode&0o777,0o600)
 def test_explicit_party_and_payload_semantics(self):
  rq=request();rq.party.rooms=[{'traveler_ids':['a']},{'traveler_ids':['b']}];p=payload(CONFIG,rq)
  self.assertEqual(p['hotelAvailRQ']['roomStayCandidates'],[{'adults':1},{'adults':1}]);self.assertFalse(p['airLowFareSearchRQ']['originDestinationInformation'][0]['destinationMultiAirport'])
  rq.party.rooms=[{'traveler_ids':['a','a','b']}]
  with self.assertRaises(SourceError):payload(CONFIG,rq)
  child=QuoteRequest.model_validate({**request().model_dump(),'party':{'travelers':[{'id':'a','category':'adult'},{'id':'c','category':'child','age':7}]}})
  self.assertEqual(payload(CONFIG,child)['hotelAvailRQ']['roomStayCandidates'][0]['childAges'],[7])
  child.party.travelers[1].age=7.5
  with self.assertRaises(SourceError):payload(CONFIG,child)

CARD='''<div id="tour-list-container"><div class="tourPackageItem" data-pkg-source="Tehran|is_all"><div class="lmst-ticket new 1"><div class="packageInfoList"><h3 class="customTitle">تور آزمون</h3></div><span class="packageTagItem">تور انفرادی</span><a href="/tours/item/test">مشاهده پکیج</a><div class="lmsttl-price"><div class="value"><strong>100</strong><i class="icon-toman"></i></div></div></div></div></div>'''
class ParserTests(unittest.IsolatedAsyncioTestCase):
 async def test_baseline_positive_survives_empty_upcoming_and_budget(self):
  body='<input id="categoryId" value="2"><button class="js-source-city-btn" data-code="THR" data-text="Tehran|is_all"></button>'+CARD
  class Transport:
   async def request(self,method,path,data):return {'status':200,'body':'<div class="alert">نتیجه ای یافت نشد</div>' if data.get('upcomingTours') else CARD}
  values,evidence,actions=await category_cards(Transport(),body,'https://www.tahagasht.com/tours/test',2)
  self.assertTrue(values[0]['offered_now']);self.assertFalse(values[0]['excluded']);self.assertEqual(len(actions),2)
  with self.assertRaises(SourceError):await category_cards(Transport(),body,'https://www.tahagasht.com/tours/test',1)
 def test_drift_empty_units_json_and_sanitization(self):
  with self.assertRaises(SourceError):category('<h1>tour guide</h1>','https://www.tahagasht.com/tours/test')
  _,cards,_=category(CARD,'https://www.tahagasht.com/tours/test');self.assertEqual(cards[0]['prices'][0]['unit'],'تومان')
  body='''<html><head><title>test</title><script type="application/ld+json">{"name":"two  spaces"}</script></head><body><input value="PRIVATE" password="PRIVATE"><textarea>PRIVATE</textarea><script>PRIVATE</script><p onclick="PRIVATE">source</p></body></html>'''
  data=snapshot(body,'https://www.tahagasht.com/tours/test');self.assertEqual(data['jsonld'][0]['name'],'two  spaces');self.assertNotIn('PRIVATE',data['html'])

class QuoteApiTests(unittest.IsolatedAsyncioTestCase):
 async def test_auth_csrf_current_scope_and_maps_quota(self):
  from aiohttp.test_utils import TestClient,TestServer
  from telegram_app import APP_STATE,create_app
  from tests.test_telegram_app import TOKEN,signed
  from tests.test_telegram_tours import tour
  from travel_crawlers.catalog import TourCatalog
  class Engine:
   def __init__(self):self.calls=0;self.closed=False
   def describe(self,ident):return {'supported':True,'origins':[]}
   async def quote(self,rq):
    self.calls+=1
    return {'quote':QuoteResult(status='unavailable',request=rq,errors=['no_rooms_for_selected_hotel']).model_dump(mode='json'),'flights':[],'hotels':[]}
   async def close(self):self.closed=True
  with tempfile.TemporaryDirectory() as tmp:
   path=Path(tmp)/'catalog.sqlite3';item=tour('live')
   with TourCatalog(path) as catalog:catalog.save_bundle(item)
   engine=Engine();app=create_app(token=TOKEN,state_dir=Path(tmp)/'jobs',catalog_db=path,secure_cookies=False,tour_quote_service=engine)
   async with TestClient(TestServer(app)) as client:
    url='/api/tours/'+item.product.id+'/quote';body=request().model_dump(mode='json');body.pop('agency_id');body.pop('tour_id')
    self.assertEqual((await client.post(url,json=body)).status,401)
    await client.post('/api/session',json={'init_data':signed()});me=await(await client.get('/api/me')).json();headers={'X-CSRF-Token':me['csrf']}
    self.assertEqual((await client.post(url,json=body)).status,403)
    jobs=app[APP_STATE]['jobs'];jobs.db.execute('INSERT INTO users(id,next_at,search_count) VALUES(1,9999999999,5)');jobs.db.commit()
    response=await client.post(url,json=body,headers=headers);self.assertEqual(response.status,200);self.assertEqual((await response.json())['quote']['request']['tour_id'],item.product.id)
    self.assertEqual(jobs.quota(1)['search_count'],5);self.assertEqual(engine.calls,1)
    self.assertEqual((await client.post('/api/tours/missing/quote',json=body,headers=headers)).status,404)
    self.assertEqual((await client.post(url,json=[],headers=headers)).status,400)
    item.product.currently_offered=False
    with TourCatalog(path) as catalog:catalog.save_bundle(item)
    self.assertEqual((await client.post(url,json=body,headers=headers)).status,404);self.assertEqual(engine.calls,1)
   self.assertTrue(engine.closed)

class TransportTests(unittest.IsolatedAsyncioTestCase):
 async def test_scope_budget_stream_limit_and_anonymous_client(self):
  from travel_crawlers.agencies.tahagasht.http import PublicHTTP
  import aiohttp
  async with PublicHTTP(max_requests=1,body_limit=8) as http:
   self.assertIsInstance(http.session.cookie_jar,aiohttp.DummyCookieJar)
   with self.assertRaises(SourceError):await http.request('POST','/api/rest/book')
   with self.assertRaises(SourceError):await http.get('https://outside.test/tours')
   await http.session.close()
   class Content:
    async def iter_chunked(self,size):yield b'123456789'
   class Response:
    status=200;headers={};content_length=None;content=Content();url='https://www.tahagasht.com/robots.txt'
    async def __aenter__(self):return self
    async def __aexit__(self,*args):pass
   class Session:
    def request(self,*args,**kwargs):return Response()
    async def close(self):pass
   http.session=Session()
   with self.assertRaisesRegex(SourceError,'response_body_limit'):await http.get('/robots.txt')
   with self.assertRaisesRegex(SourceError,'request_budget_exhausted'):await http.get('/robots.txt')

class AvailabilityOverrideTests(unittest.IsolatedAsyncioTestCase):
 async def test_visible_sold_out_response_overrides_prior_positive(self):
  body='<input id="categoryId" value="2"><button class="js-source-city-btn" data-code="THR" data-text="Tehran|is_all"></button>'+CARD
  class Transport:
   async def request(self,method,path,data):
    return {'status':200,'body':CARD.replace('تور انفرادی','تکمیل ظرفیت') if data.get('upcomingTours') else CARD}
  cards,_,_=await category_cards(Transport(),body,'https://www.tahagasht.com/tours/test',2)
  self.assertFalse(cards[0]['offered_now']);self.assertTrue(cards[0]['excluded'])
