"""Regressions for real Tours v2 integration failures."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed
from tests.test_unified_tours_v2 import item
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.core import places
from travel_crawlers.domain import DateSpec
from travel_crawlers.search_projection import offer_fact, safe_image
from travel_crawlers.search_v2 import DetailFilters, SearchFilters, UnifiedTours, place_parent_name_fa


class ProjectionFacts(unittest.TestCase):
    def test_all_foreign_places_have_persian_country_parent(self):
        foreign=[p for p in places.PLACES if p.get('country_code') not in (None,'IR') and p['kind']!='country']
        self.assertGreater(len(foreign),0)
        for place in foreign:
            with self.subTest(place=place['id']):
                country=places.BY_ID['place:'+place['country_code'].lower()]
                parent=place_parent_name_fa(place)
                self.assertEqual(parent,country['name_fa'])
                self.assertTrue(any('\u0600'<=c<='\u06ff' for c in parent))
                self.assertFalse(any('a'<=c.lower()<='z' for c in parent))
                self.assertNotEqual(parent,place.get('name_en'))
        unknown=dict(foreign[0],country_code='ZZ')
        self.assertIsNone(place_parent_name_fa(unknown))
        self.assertIsNone(place_parent_name_fa(dict(foreign[0],country_code=None)))
        with patch.dict(places.BY_ID,{'place:zz':{'id':'place:zz','kind':'country','name_fa':'Turkey'}}):
            self.assertIsNone(place_parent_name_fa(unknown))
        self.assertEqual(place_parent_name_fa(places.BY_ID['place:thr']),'تهران')

    def test_unscoped_flexible_schedule_and_truly_unknown(self):
        b=item('flexible')
        o=b.offers[0]
        o.departure_scope='unknown';o.departure_ids=[]
        b.departures[0].schedule_type='user_selected';b.departures[0].start=None
        fact,_,dates,_=offer_fact(b,o)
        self.assertEqual(fact['date']['kind'],'on_request')
        self.assertIsNone(fact['date']['start'])
        self.assertEqual(dates[0]['kind'],'on_request')
        b.departures[0].schedule_type='fixed'
        b.departures[0].start=DateSpec(iso_date='2099-01-01',precision='day',year_known=True)
        fact,_,dates,_=offer_fact(b,o)
        self.assertEqual(fact['date']['kind'],'unknown')
        self.assertIsNone(fact['date']['start'])
        self.assertEqual(dates,[])
        b.departures[0].schedule_type='unknown'
        o.departure_scope='specified';o.departure_ids=[b.departures[0].id]
        fact,_,dates,_=offer_fact(b,o)
        self.assertEqual(fact['date']['kind'],'unknown')
        self.assertEqual(dates[0]['kind'],'unknown')

    def test_source_promotional_images(self):
        for url in ('https://www.tahagasht.com/assets/images/economy-flight.jpg',
                    'https://www.tahagasht.com/assets/images/defaultAirLine1.jpg',
                    'https://cdn.tahagasht.com/images/airlines/TK.png'):
            self.assertTrue(safe_image([{'url':url}])['generic'])
        self.assertFalse(safe_image([{'url':'https://example.com/photo/istanbul.jpg'}])['generic'])


class ContractGaps(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'catalog.db'
        self.catalog=TourCatalog(self.path)
        self.b=item('cards')
        self.catalog.save_bundle(self.b)
        self.service=UnifiedTours(self.path)

    async def asyncTearDown(self):
        self.catalog.close();self.tmp.cleanup()

    async def test_parentless_places_and_known_zero_choices(self):
        result=await self.service.places('تهران',include_empty=True)
        self.assertTrue(result['items'])
        self.assertEqual(result['items'][0]['id'],'place:thr')
        await self.service.places('',include_empty=True,limit=50)
        facets=(await self.service.search(SearchFilters()))['facets']
        self.assertEqual({x['id'] for x in facets['availability']},{'available','limited','sold_out','on_request','unknown'})
        self.assertIn('other',{x['id'] for x in facets['trip_kinds']})
        self.assertIn('walking',{x['id'] for x in facets['transport_modes']})
        self.assertIn('place:tbz',{x['id'] for x in facets['origin_cities']})
        self.assertEqual(next(x['count'] for x in facets['origin_cities'] if x['id']=='place:tbz'),0)

    async def test_places_http_handles_null_country_parent(self):
        client=TestClient(TestServer(create_app(token=TOKEN,state_dir=Path(self.tmp.name)/'places_jobs',catalog_db=self.path,secure_cookies=False,tours_v2_enabled=True)))
        await client.start_server()
        try:
            await client.post('/api/session',json={'init_data':signed()})
            response=await client.get('/api/tours/v2/places?q=تهران&include_empty=1')
            self.assertEqual(response.status,200)
            self.assertEqual((await response.json())['items'][0]['id'],'place:thr')
            for query,identity,expected in [('است','place:ist','ترکیه'),
                                            ('دبی','place:dxb','امارات متحده عربی'),
                                            ('Paris','place:paris','فرانسه')]:
                with self.subTest(place=identity):
                    response=await client.get('/api/tours/v2/places',params={'q':query,'include_empty':'1'})
                    self.assertEqual(response.status,200)
                    found=next(x for x in (await response.json())['items'] if x['id']==identity)
                    self.assertEqual(found['parent_name_fa'],expected)
        finally:await client.close()

    async def test_duplicate_detail_choice_keeps_offer_ids_and_quote_inputs(self):
        original=self.b.offers[0]
        original.extra_attributes['item_key']='dated_search:reviewed-card'
        original.departure_scope='unknown';original.departure_ids=[]
        duplicate=original.model_copy(deep=True);duplicate.id+=':duplicate'
        for line in duplicate.price_lines:
            line.id+=':duplicate';line.offer_id=duplicate.id
            for component in line.components:component.id+=':duplicate'
        self.b.offers.append(duplicate)
        self.b.departures[0].schedule_type='user_selected';self.b.departures[0].start=None
        self.catalog.save_bundle(self.b)
        detail=await self.service.detail(self.b.product.id,DetailFilters(offer_id=duplicate.id))
        self.assertEqual(len(detail['offers']),1)
        self.assertEqual(set(detail['offers'][0]['offer_ids']),{original.id,duplicate.id})
        self.assertEqual(detail['preselected_offer_id'],original.id)
        self.assertIn('quote_inputs',detail['offers'][0])
        search=await self.service.search(SearchFilters())
        self.assertEqual(len(search['results']),1)
        self.assertEqual(search['results'][0]['option_summary']['option_count'],2)
        # An identical source key does not merge a different price.
        duplicate.price_lines[0].components[0].amount_decimal='20000000';self.catalog.save_bundle(self.b)
        detail=await self.service.detail(self.b.product.id,DetailFilters())
        self.assertEqual(len(detail['offers']),2)

    async def test_typed_rebuild_response_and_v1(self):
        client=TestClient(TestServer(create_app(token=TOKEN,state_dir=Path(self.tmp.name)/'jobs',catalog_db=self.path,secure_cookies=False,tours_v2_enabled=True)))
        await client.start_server()
        try:
            await client.post('/api/session',json={'init_data':signed()})
            self.catalog.db.execute("UPDATE catalog_meta SET value='offer-search-old' WHERE key='search_projection_version'")
            self.catalog.db.commit()
            response=await client.get('/api/tours/v2/meta')
            self.assertEqual(response.status,503)
            self.assertEqual((await response.json())['code'],'projection_rebuild_needed')
            response=await client.get('/api/tours/v2/places?q=تهران')
            self.assertEqual(response.status,503)
            response=await client.get('/api/tours/meta')
            self.assertNotEqual(response.status,503)
        finally:await client.close()
