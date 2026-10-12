"""Reviewed Persian location choices and equivalent region/city suppression."""
import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed
from tests.test_unified_tours_v2 import item
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.core import places
from travel_crawlers.domain import Location
from travel_crawlers.search_projection import VERSION
from travel_crawlers.search_v2 import SearchFilters, UnifiedTours, reviewed_place_label


class PlaceOptions(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'catalog.db'
        self.catalog=TourCatalog(self.path)
        self.bundle=item('place-options')
        self.bundle.product.destination_stops=[Location(name='استانبول',city='Istanbul',country_code='TR')]
        self.catalog.save_bundle(self.bundle)
        self.service=UnifiedTours(self.path)

    async def asyncTearDown(self):
        self.catalog.close()
        self.tmp.cleanup()

    async def test_istanbul_is_persian_city_only_in_places_and_facets(self):
        city='place:ist';region=places.BY_ID[city]['region_id']
        response=await self.service.places('Istanbul',include_empty=True)
        self.assertIn(city,{p['id'] for p in response['items']})
        self.assertNotIn(region,{p['id'] for p in response['items']})
        self.assertEqual(next(p['name_fa'] for p in response['items'] if p['id']==city),'استانبول')
        facets=(await self.service.meta())['facets']
        self.assertEqual(next(p['count'] for p in facets['destinations'] if p['id']==city),1)
        self.assertNotIn(region,{p['id'] for p in facets['destinations']})
        for facet in ('destinations','origin_cities'):
            for choice in facets[facet]:
                self.assertTrue(reviewed_place_label(places.BY_ID[choice['id']]),choice)
        self.assertEqual(self.catalog.db.execute(
            "SELECT value FROM catalog_meta WHERE key='search_projection_version'").fetchone()[0],VERSION)

    async def test_empty_equivalent_pair_keeps_city_zero_choice(self):
        city='place:yazd';region=places.BY_ID[city]['region_id']
        response=await self.service.places('یزد',include_empty=True)
        self.assertIn(city,{p['id'] for p in response['items']})
        self.assertNotIn(region,{p['id'] for p in response['items']})
        self.assertEqual(next(p['count'] for p in response['items'] if p['id']==city),0)
        facets=(await self.service.meta())['facets']['destinations']
        self.assertIn(city,{p['id'] for p in facets})
        self.assertNotIn(region,{p['id'] for p in facets})

    async def test_different_sets_keep_both_and_hidden_id_still_filters(self):
        city='place:yazd';region=places.BY_ID[city]['region_id']
        offer=self.bundle.offers[0].id
        self.catalog.db.execute('INSERT INTO offer_search_values VALUES(?,?,?)',(offer,'destinations',region))
        self.catalog.db.commit()
        response=await self.service.places('یزد',include_empty=True)
        self.assertTrue({city,region}.issubset({p['id'] for p in response['items']}))
        counts={p['id']:p['count'] for p in (await self.service.meta())['facets']['destinations']}
        self.assertEqual((counts[region],counts[city]),(1,0))

        self.catalog.db.execute('INSERT INTO offer_search_values VALUES(?,?,?)',(offer,'destinations',city))
        self.catalog.db.execute("UPDATE catalog_meta SET value=CAST(value AS INTEGER)+1 WHERE key='search_revision'")
        self.catalog.db.commit()
        self.service=UnifiedTours(self.path)
        self.assertNotIn(region,{p['id'] for p in (await self.service.places('یزد',include_empty=True))['items']})
        self.assertNotIn(region,{p['id'] for p in (await self.service.meta())['facets']['destinations']})
        self.assertEqual((await self.service.search(SearchFilters(destination_ids=[region],match_mode='strict')))['total'],1)

    async def test_http_places_never_returns_latin_region(self):
        client=TestClient(TestServer(create_app(token=TOKEN,state_dir=Path(self.tmp.name)/'jobs',
                                               catalog_db=self.path,secure_cookies=False,tours_v2_enabled=True)))
        await client.start_server()
        try:
            await client.post('/api/session',json={'init_data':signed()})
            response=await client.get('/api/tours/v2/places?q=Istanbul&include_empty=1')
            self.assertEqual(response.status,200)
            self.assertEqual({p['id'] for p in (await response.json())['items']},{'place:ist'})
        finally:
            await client.close()


class RegistryLabels(unittest.TestCase):
    def test_unreviewed_names_are_not_published_as_persian(self):
        unreviewed=[p for p in places.PLACES if not reviewed_place_label(p)]
        self.assertGreater(len(unreviewed),0)
        self.assertTrue(all(p['kind']=='province' for p in unreviewed))
        self.assertFalse(reviewed_place_label(places.BY_ID[places.BY_ID['place:ist']['region_id']]))
