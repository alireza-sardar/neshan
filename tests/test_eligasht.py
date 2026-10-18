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
  self.assertTrue(b.product.currently_offered);self.assertEqual(len(b.offers),2);self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'100000000');self.assertEqual(b.offers[1].extra_attributes['room_stock_status'],'unknown_confirm_on_source')
  self.assertEqual(b.offers[0].accommodation_option_id,b.accommodation_options[0].id)
  self.assertEqual(b.offers[0].capacity,2);self.assertIsNone(b.offers[1].capacity)
  self.assertEqual(b.transport_options[0].extra_attributes['selected_flight_seats'],{'outbound':5,'inbound':5})
  self.assertEqual(b.offers[0].extra_attributes['cached_party'][0]['adultCount'],2)
  self.assertEqual(b.product.extra_attributes['card_family_id'], 'eligasht:package-family:THR:IST:3')
  self.assertEqual(b.product.extra_attributes['card_family_axes'], ['date', 'hotel', 'price'])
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
