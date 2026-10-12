"""A test-only third provider exercises registry-driven v2 admission."""
import dataclasses
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer
from pydantic import ValidationError

from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed
from tests.test_unified_tours_v2 import item
from travel_crawlers import registry
from travel_crawlers.catalog import TourCatalog, canonical_json
from travel_crawlers.models import AgencySpec
from travel_crawlers.search_projection import rebuild
from travel_crawlers.search_v2 import SearchFilters, UnifiedTours


SYNTHETIC = AgencySpec(slug='fixture_agency', name='Fixture Agency', name_fa='آژانس آزمایشی',
                       origin='https://example.invalid/', tours_enabled=True, display_order=2,
                       search_adapter='tests.fixtures.registry_search_facts')


class RegistryDrivenTours(unittest.IsolatedAsyncioTestCase):
    def test_registry_import_is_lightweight(self):
        check = subprocess.run([sys.executable, '-c',
            "import sys, travel_crawlers.registry; assert 'sqlite3' not in sys.modules; assert not any(m.startswith('playwright') for m in sys.modules)"],
            capture_output=True, text=True, check=False)
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_enabled_registration_requires_tours_metadata(self):
        with self.assertRaises(ValueError):
            AgencySpec(slug='missing', name='Missing', origin='https://example.invalid/', tours_enabled=True)

    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'catalog.sqlite3'
        self.catalog = TourCatalog(self.path)
        self.clock = time.time()
        self.reader = UnifiedTours(self.path, clock=lambda: self.clock)
        self.catalog.save_bundle(item('registry-a'))
        self.catalog.save_bundle(item('registry-b', 'dalahoo'))

    async def asyncTearDown(self):
        self.catalog.close()
        self.temp.cleanup()

    async def snapshot(self):
        meta = dict(await self.reader.meta())
        meta.pop('generated_at')
        meta.pop('catalog_version')
        searches = []
        for body in ({}, {'agency_ids': ['tahagasht']}, {'agency_ids': ['dalahoo']},
                     {'origin_city_id': 'place:thr', 'match_mode': 'strict'}):
            result = dict(await self.reader.search(SearchFilters(**body)))
            result.pop('catalog_version')
            searches.append(result)
        return canonical_json([meta, searches]).encode()

    async def test_third_agency_enabled_disabled_and_existing_snapshot(self):
        before = await self.snapshot()
        with patch.dict(registry.AGENCIES, {SYNTHETIC.slug: SYNTHETIC}):
            empty = await self.reader.meta()
            third = next(a for a in empty['agencies'] if a['id'] == SYNTHETIC.slug)
            self.assertEqual(third['current_count'], 0)
            self.assertIn({'agency_id': SYNTHETIC.slug, 'code': 'unavailable'}, empty['warnings'])
            unqualified = item('registry-third', SYNTHETIC.slug)
            unqualified.product.currently_offered = False
            self.catalog.save_bundle(unqualified)
            self.assertIn({'agency_id': SYNTHETIC.slug, 'code': 'empty'}, (await self.reader.meta())['warnings'])
            self.catalog.save_bundle(item('registry-third', SYNTHETIC.slug))
            meta = await self.reader.meta()
            third = next(a for a in meta['agencies'] if a['id'] == SYNTHETIC.slug)
            self.assertEqual((third['name_fa'], third['current_count']), ('آژانس آزمایشی', 1))
            self.assertEqual(third['capabilities']['live_quote'], False)
            result = await self.reader.search(SearchFilters(agency_ids=[SYNTHETIC.slug]))
            self.assertEqual(result['agency_counts'][SYNTHETIC.slug], 1)
            self.assertEqual(result['results'][0]['agency']['name_fa'], third['name_fa'])
            self.assertGreaterEqual(next(v['count'] for v in meta['facets']['origin_cities'] if v['id'] == 'place:thr'), 3)
            self.assertEqual((await self.reader.search(SearchFilters()))['total'], 3)
            registry.AGENCIES[SYNTHETIC.slug] = dataclasses.replace(SYNTHETIC, name_fa='نام تازه')
            renamed = UnifiedTours(self.path, clock=lambda: self.clock)
            self.assertEqual(next(a['name_fa'] for a in (await renamed.meta())['agencies'] if a['id'] == SYNTHETIC.slug), 'نام تازه')
            self.assertEqual((await renamed.search(SearchFilters(agency_ids=[SYNTHETIC.slug])))['results'][0]['agency']['name_fa'], 'نام تازه')
            with self.assertRaises(ValidationError):
                SearchFilters(agency_ids=['no_such_agency'])
            registry.AGENCIES[SYNTHETIC.slug] = dataclasses.replace(SYNTHETIC, tours_enabled=False)
            with self.assertRaises(ValidationError):
                SearchFilters(agency_ids=[SYNTHETIC.slug])
            self.assertEqual(await self.snapshot(), before)
            self.assertEqual(self.catalog.db.execute('SELECT COUNT(*) FROM offer_search WHERE agency_id=?',
                                                     (SYNTHETIC.slug,)).fetchone()[0], 1)

    async def test_failed_third_refresh_does_not_block_existing_agencies(self):
        with patch.dict(registry.AGENCIES, {SYNTHETIC.slug: SYNTHETIC}):
            self.catalog.save_bundle(item('registry-third-failed', SYNTHETIC.slug))
            registry.AGENCIES[SYNTHETIC.slug] = dataclasses.replace(SYNTHETIC, search_adapter='tests.fixtures.missing_adapter')
            self.assertEqual(rebuild(self.catalog), 2)
            meta = await self.reader.meta()
            self.assertIn({'agency_id': SYNTHETIC.slug, 'code': 'unavailable',
                           'reason': 'projection_refresh_failed'}, meta['warnings'])
            result = await self.reader.search(SearchFilters(agency_ids=['tahagasht', 'dalahoo']))
            self.assertEqual(result['agency_counts'], {'tahagasht': 1, 'dalahoo': 1, SYNTHETIC.slug: 0})

    async def test_http_rejects_unknown_or_disabled_agency_with_422(self):
        with tempfile.TemporaryDirectory() as state:
            app = create_app(token=TOKEN, state_dir=Path(state), catalog_db=self.path,
                             secure_cookies=False, tours_v2_enabled=True)
            client = TestClient(TestServer(app))
            await client.start_server()
            try:
                self.assertEqual((await client.post('/api/session', json={'init_data': signed()})).status, 200)
                csrf = (await (await client.get('/api/me')).json())['csrf']
                response = await client.post('/api/tours/v2/search', json={'agency_ids': ['unknown']},
                                             headers={'X-CSRF-Token': csrf})
                self.assertEqual(response.status, 422)
                self.assertEqual((await response.json())['code'], 'invalid_agency_ids')
                with patch.dict(registry.AGENCIES, {SYNTHETIC.slug: dataclasses.replace(SYNTHETIC, tours_enabled=False)}):
                    response = await client.post('/api/tours/v2/search', json={'agency_ids': [SYNTHETIC.slug]},
                                                 headers={'X-CSRF-Token': csrf})
                    self.assertEqual(response.status, 422)
            finally:
                await client.close()
