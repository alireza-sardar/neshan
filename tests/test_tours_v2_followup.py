"""Evidence-qualified geography and the complete additive frontend contract."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from aiohttp.test_utils import TestClient,TestServer
from telegram_app import create_app
from tests.test_telegram_app import TOKEN,signed
from tests.test_unified_tours_v2 import item
from tests.test_dalahoo_qualification import bundle
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.core import places
from travel_crawlers.domain import Location,QuoteRequest
from travel_crawlers.search_projection import offer_fact,VERSION
from travel_crawlers.search_v2 import UnifiedTours,SearchFilters,DetailFilters,quote_inputs
from travel_crawlers.agencies.dalahoo import search_facts


class GeographyTests(unittest.TestCase):
    def test_source_province_and_transit_city_are_separate(self):
        b=bundle(33450);fact,values,_,_=offer_fact(b,b.offers[0])
        stops={s['name_fa']:s for s in fact['route']['stops']}
        self.assertEqual(stops['فیروزکوه']['province'],'تهران')
        self.assertEqual(stops['جنگل آلاشت']['province'],'مازندران')
        region=fact['route']['visited_regions'][0]
        self.assertEqual(region['name_fa'],'مازندران');self.assertIn(region['id'],values['destinations'])
        self.assertTrue(stops['جنگل آلاشت']['resolution_evidence']['content_hash'])
        self.assertEqual([s['name_fa'] for s in fact['route']['stops']],[s.name for s in b.product.destination_stops])

    def test_exact_context_scoping_ambiguity_and_no_fuzzy(self):
        region=places.resolve(['اصفهان'],kind='province')['id']
        p=places.stop(Location(name='مصر'),'dalahoo','33388',[region])
        self.assertEqual(p['kind'],'attraction');self.assertEqual(p['country_code'],'IR')
        self.assertIsNone(places.stop(Location(name='مصر'),'tahagasht','33388',[region]))
        self.assertIsNone(places.stop(Location(name='مصر'),'dalahoo','unreviewed',[region]))
        self.assertIsNone(places.stop(Location(name='مصر'),'dalahoo','33388',[]))
        self.assertIsNone(places.resolve(['شهر آمل نزدیک تهران']))
        self.assertEqual(search_facts.unresolved_reason(Location(name='قاسم‌آباد')),'ambiguous')
        b=item('ambiguous','dalahoo');b.product.destination_stops=[Location(name='قاسم‌آباد')]
        f,_,_,_=offer_fact(b,b.offers[0]);self.assertFalse(f['route']['stops'][0]['resolved'])
        self.assertEqual(f['route']['stops'][0]['resolution_status'],'ambiguous')

    def test_province_compound_name_and_address_evidence(self):
        b=bundle(33450);source=b.sources[0]
        source.raw_payload['glance']=[dict(label='استان مورد بازدید',value='چهارمحال و بختیاری',selector='test')]
        self.assertEqual(search_facts.visited_regions(b)[0]['name_fa'],'چهارمحال و بختیاری')
        source.raw_payload['glance'][0]['value']='اردبیل گیلان'
        self.assertEqual({p['name_fa'] for p in search_facts.visited_regions(b)},{'اردبیل','گیلان'})
        self.assertEqual(len([p for p in places.PLACES if p['kind']=='province' and p.get('country_code')=='IR']),31)
        self.assertEqual(search_facts.origin_city(Location(name='میدان آرژانتین، جنب پایانه بیهقی'))['id'],'place:thr')
        self.assertIsNone(search_facts.origin_city(Location(name='میدان آرژانتین')))
        self.assertIsNone(search_facts.origin_city(Location(name='فرودگاه امام خمینی')))
        self.assertIn('Program explicitly departs',search_facts.origin_evidence(Location(name='میدان آرژانتین، جنب پایانه بیهقی'))['claim'])

    def test_quote_controls_owned_exact_origin_and_static_ids(self):
        b=item('quote');b.offers[0].origin=Location(name='تهران',city='تهران',code='THR',country_code='IR')
        b.product.extra_attributes['search_configurations']=[{'tour-package-search':'1','origin-code':'THR','dest-code':'DXB'}]
        f,_,_,_=offer_fact(b,b.offers[0])
        origins=[Location(name=fa,city=fa,code=code,country_code='IR').model_dump(mode='json') for fa,code in [('تهران','THR'),('تبریز','TBZ'),('تهران','IKA')]]
        controls=quote_inputs(b,b.offers[0],f,dict(supported=True,origins=origins))
        self.assertEqual([o['code'] for o in controls['origins']],['THR'])
        request={**controls['request_defaults'],'start_date':'2099-01-01','end_date':'2099-01-03','party':{'travelers':[{'id':'a','category':'adult'}],'rooms':[{'traveler_ids':['a']}]}}
        self.assertEqual(QuoteRequest.model_validate(request).origin.code,'THR')
        self.assertNotIn('accommodation_option_id',controls['request_defaults'])
        self.assertIn('offer_id',controls['unsupported_fields'])
        self.assertEqual(controls['constraints']['max_rooms'],3)
        self.assertFalse(quote_inputs(b,b.offers[0],f,dict(supported=False,origins=[]))['supported'])


class ContractTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'c.db'
        self.catalog=TourCatalog(self.path);self.a=item('a');self.b=item('b','dalahoo',city='تبریز')
        self.b.offers[0].availability_status='limited';self.catalog.save_bundle(self.a);self.catalog.save_bundle(self.b)
        self.service=UnifiedTours(self.path)

    async def asyncTearDown(self):self.catalog.close();self.tmp.cleanup()

    async def test_zero_count_facets_and_availability_are_contextual(self):
        r=await self.service.search(SearchFilters(origin_city_id='place:thr',match_mode='strict'))
        self.assertEqual(r['total'],1)
        self.assertEqual({x['id']:x['count'] for x in r['facets']['availability']},{'available':1,'limited':0,'sold_out':0,'on_request':0,'unknown':0})
        r=await self.service.search(SearchFilters(agency_ids=['tahagasht'],match_mode='strict'))
        self.assertIn({'id':'place:tbz','count':0,'kind':'city','name_fa':'تبریز'},r['facets']['origin_cities'])
        r=await self.service.search(SearchFilters(availability=['limited'],match_mode='strict'))
        self.assertEqual(r['total'],1)
        self.assertEqual({x['id']:x['count'] for x in r['facets']['availability']}['available'],1)
        self.assertEqual({x['id']:x['count'] for x in r['facets']['origin_cities']}['place:thr'],0)
        self.assertEqual(len((await self.service.places('Tehran'))['catalog_version']),24)

    async def test_projection_revision_keeps_legacy_snapshot_until_rebuild(self):
        self.catalog.db.execute("UPDATE catalog_meta SET value='offer-search-2' WHERE key='search_projection_version'");self.catalog.db.commit()
        self.assertEqual((await self.service.search(SearchFilters()))['total'],2)
        from travel_crawlers.search_projection import rebuild
        rebuild(self.catalog)
        self.assertEqual((await self.service.search(SearchFilters()))['total'],2)

    async def test_incompatible_failed_agency_does_not_publish_old_facts(self):
        self.catalog.db.execute("UPDATE catalog_meta SET value='offer-search-2' WHERE key='search_projection_version'")
        self.catalog.db.execute('UPDATE products SET bundle_json=? WHERE id=?',('invalid',self.b.product.id));self.catalog.db.commit()
        from travel_crawlers.search_projection import rebuild
        self.assertEqual(rebuild(self.catalog),1)
        r=await self.service.search(SearchFilters())
        self.assertEqual(r['agency_counts'],{'tahagasht':1,'dalahoo':0})
        self.assertIn({'agency_id':'dalahoo','code':'unavailable','reason':'projection_refresh_failed'},r['warnings'])
        self.catalog.save_bundle(self.b);rebuild(self.catalog)
        self.assertEqual((await self.service.search(SearchFilters()))['total'],2)

    async def test_detail_per_offer_quote_configuration(self):
        self.a.product.extra_attributes['search_configurations']=[{'tour-package-search':'1','origin-code':'THR','dest-code':'DXB'}]
        self.catalog.save_bundle(self.a)
        class Quotes:
            def describe(self,id):return dict(supported=True,origins=[Location(city='تهران',name='تهران',code='THR',country_code='IR').model_dump(mode='json')])
        service=UnifiedTours(self.path,quotes=Quotes())
        d=await service.detail(self.a.product.id,DetailFilters())
        self.assertTrue(d['offers'][0]['quote_inputs']['supported']);self.assertTrue(d['capabilities']['live_quote'])
        d=await service.detail(self.b.product.id,DetailFilters())
        self.assertFalse(d['offers'][0]['quote_inputs']['supported'])

    async def test_default_rollout_flag_auth_csrf_and_v1(self):
        with patch.dict(os.environ,{'TELEGRAM_TOURS_V2_ENABLED':''}):
            client=TestClient(TestServer(create_app(token=TOKEN,state_dir=Path(self.tmp.name)/'jobs',catalog_db=self.path,secure_cookies=False)))
        await client.start_server()
        try:
            self.assertEqual((await client.get('/api/tours/v2/meta')).status,401)
            await client.post('/api/session',json={'init_data':signed()})
            me=await (await client.get('/api/me')).json();self.assertFalse(me['features']['tours_v2_enabled'])
            self.assertEqual((await client.post('/api/tours/v2/search',json={})).status,403)
            r=await client.get('/api/tours/v2/meta');self.assertEqual(r.status,503)
            self.assertEqual((await r.json())['code'],'tours_v2_disabled')
            r=await client.post('/api/tours/search',json={},headers={'X-CSRF-Token':me['csrf']});self.assertEqual(r.status,200)
            self.assertEqual((await r.json())['total'],1)
        finally:await client.close()

    async def test_env_flag_opt_in(self):
        with patch.dict(os.environ,{'TELEGRAM_TOURS_V2_ENABLED':'1'}):
            client=TestClient(TestServer(create_app(token=TOKEN,state_dir=Path(self.tmp.name)/'enabled',catalog_db=self.path,secure_cookies=False)))
        await client.start_server()
        try:
            await client.post('/api/session',json={'init_data':signed()})
            self.assertTrue((await (await client.get('/api/me')).json())['features']['tours_v2_enabled'])
            self.assertEqual((await client.get('/api/tours/v2/meta')).status,200)
        finally:await client.close()
