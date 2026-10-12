"""Best-search fairness, date/price relevance, title diversity and cursor order."""
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.test_registry_driven_tours import SYNTHETIC
from tests.test_unified_tours_v2 import item
from travel_crawlers import registry, search_v2
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.search_v2 import CatalogChanged, SearchFilters, UnifiedTours


class FairRankingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'catalog.sqlite3'
        self.catalog = TourCatalog(self.path)
        self.reader = UnifiedTours(self.path, clock=time.time)

    async def asyncTearDown(self):
        self.catalog.close()
        self.temp.cleanup()

    async def search(self, **values):
        return await self.reader.search(SearchFilters(**values))

    def add(self, key, agency='tahagasht', *, title=None, price_kind='exact',
            amount='10000000', start=None, nights=None):
        bundle = item(key, agency, amount=amount)
        bundle.offers[0].price_kind = price_kind
        if title is not None:
            bundle.product.title = title
        if start is not None:
            bundle.departures[0].start.iso_date = start
        if nights is not None:
            bundle.product.duration.nights = nights
            bundle.product.duration.days = nights + 1
        self.catalog.save_bundle(bundle)
        return bundle

    async def test_unfiltered_proportional_mix_and_no_price_bias(self):
        for i in range(32):
            self.add(f't-{i}', price_kind='quote_required')
        for i in range(8):
            self.add(f'd-{i}', 'dalahoo', price_kind='exact')
        result = await self.search(limit=20)
        ids = [r['agency']['id'] for r in result['results']]
        self.assertEqual(result['total'], 40)
        self.assertEqual(ids.count('tahagasht'), 13)
        self.assertEqual(ids.count('dalahoo'), 7)
        self.assertEqual(result['results'][0]['agency']['id'], 'tahagasht')

    async def test_price_preference_only_for_active_price_bound(self):
        self.add('indicative', price_kind='indicative')
        self.add('exact', 'dalahoo', price_kind='exact')
        self.assertEqual((await self.search())['results'][0]['agency']['id'], 'tahagasht')
        priced = await self.search(price_max_irr='20000000')
        self.assertEqual(priced['results'][0]['agency']['id'], 'dalahoo')
        self.assertEqual(priced['results'][0]['match']['matched'], ['price'])

    async def test_date_filter_prefers_fixed_and_near_date(self):
        flexible = self.add('flexible')
        flexible.departures[0].schedule_type = 'user_selected'
        flexible.departures[0].start = None
        self.catalog.save_bundle(flexible)
        self.add('far', 'dalahoo', start='2099-01-09')
        self.add('near', 'dalahoo', start='2099-01-02')
        result = await self.search(date_from='2099-01-01', date_to='2099-01-10')
        self.assertEqual([r['tour_id'] for r in result['results'][:2]],
                         ['dalahoo:near:tour', 'dalahoo:far:tour'])
        self.assertEqual(result['results'][2]['date']['kind'], 'on_request')
        self.assertEqual(result['results'][2]['match']['unknown'], ['date'])

    async def test_same_title_is_spread_without_merging_or_losing_details(self):
        for i in range(3):
            self.add(f'book-{i}', 'dalahoo', title='دالاهو در جهان کتاب',
                     start=f'2099-01-0{i+1}')
        self.add('forest', 'dalahoo', title='جنگل')
        first = await self.search(agency_ids=['dalahoo'], limit=2)
        second = await self.search(agency_ids=['dalahoo'], limit=2, cursor=first['next_cursor'])
        rows = first['results'] + second['results']
        self.assertEqual(len({r['result_id'] for r in rows}), 4)
        self.assertEqual({r['title'] for r in rows[:2]}, {'دالاهو در جهان کتاب', 'جنگل'})
        books = [r for r in rows if r['title'] == 'دالاهو در جهان کتاب']
        self.assertEqual([r['same_title_position'] for r in books], [1, 2, 3])
        self.assertTrue(all(r['same_title_count'] == 3 for r in books))
        self.assertEqual(len({r['tour_id'] for r in books}), 3)
        self.assertEqual(len({r['date']['start'] for r in books}), 3)

    async def test_three_agencies_and_version_bound_stable_paging(self):
        with patch.dict(registry.AGENCIES, {SYNTHETIC.slug: SYNTHETIC}):
            for agency in ('tahagasht', 'dalahoo', SYNTHETIC.slug):
                for i in range(9):
                    self.add(f'{agency}-{i}', agency)
            pages = []
            cursor = None
            while True:
                response = await self.search(limit=7, cursor=cursor)
                pages.extend(response['results'])
                cursor = response['next_cursor']
                if cursor is None:
                    break
            self.assertEqual(len(pages), 27)
            self.assertEqual(len({r['result_id'] for r in pages}), 27)
            self.assertEqual({r['agency']['id'] for r in pages[:7]},
                             {'tahagasht', 'dalahoo', SYNTHETIC.slug})
            repeat = await self.search(limit=20)
            self.assertEqual([r['result_id'] for r in pages[:20]],
                             [r['result_id'] for r in repeat['results']])
            initial = await self.search(limit=7)
            with patch.object(search_v2, 'RANKING_VERSION', 'prior-ranking'):
                with self.assertRaises(CatalogChanged):
                    await self.search(limit=7, cursor=initial['next_cursor'])

    async def test_explicit_sorts_keep_price_date_and_duration_meaning(self):
        self.add('small', amount='10000000', start='2099-01-08', nights=2)
        self.add('big', 'dalahoo', amount='30000000', start='2099-01-02', nights=6)
        unknown = self.add('foreign', amount='20000000', start='2099-01-05', nights=4)
        unknown.offers[0].price_lines[0].components[0].currency_code = 'USD'
        self.catalog.save_bundle(unknown)
        self.assertEqual([r['tour_id'] for r in (await self.search(sort='price_asc'))['results']],
                         ['tahagasht:small:tour', 'dalahoo:big:tour', 'tahagasht:foreign:tour'])
        self.assertEqual([r['tour_id'] for r in (await self.search(sort='price_desc'))['results']],
                         ['dalahoo:big:tour', 'tahagasht:small:tour', 'tahagasht:foreign:tour'])
        self.assertEqual([r['tour_id'] for r in (await self.search(sort='departure'))['results']],
                         ['dalahoo:big:tour', 'tahagasht:foreign:tour', 'tahagasht:small:tour'])
        self.assertEqual([r['tour_id'] for r in (await self.search(sort='duration'))['results']],
                         ['tahagasht:small:tour', 'tahagasht:foreign:tour', 'dalahoo:big:tour'])


if __name__ == '__main__':
    unittest.main()
