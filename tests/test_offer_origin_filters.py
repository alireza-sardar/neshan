"""Agency-neutral ownership regressions; no production eligibility override."""
import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tests.test_telegram_tours import tour
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import Location, NormalizedTourBundle, TourFilters, TransportOption
from travel_crawlers.miniapp import BrowseFilters, MiniAppTours
from travel_crawlers.normalization import text_key
from travel_crawlers.service import TourQueryService


def multi_origin():
    a, b = tour('owned', '100'), tour('other', '300')
    a.product.origin_options = [Location(name='تهران', code='THR', aliases=['Tehran']), Location(name='تبریز', code='TBZ')]
    a.offers[0].origin = a.product.origin_options[0]
    b.offers[0].origin = a.product.origin_options[1]
    b.variants[0].duration.nights = 9
    b.accommodation_options[0].stay_items[0].nights = 9
    b.departures[0].start.iso_date = '2099-02-02'
    b.departures[0].start.original_text = 'حرکت تبریز'
    a.departures[0].start.original_text = 'حرکت تهران'
    a.hotels[0].name = 'Tehran Hotel'
    b.hotels[0].name = 'Tabriz Hotel'
    for bundle, mode in [(a, 'train'), (b, 'bus')]:
        key = bundle.offers[0].id + ':transport'
        bundle.transport_options = [TransportOption(id=key, agency_id='tahagasht', tour_id=bundle.product.id,
            segments=[{'id':key+':segment', 'sequence':0, 'mode':mode}], source_ids=bundle.offers[0].source_ids)]
        bundle.offers[0].transport_option_id = key
    for field in ('variants', 'departures', 'hotels', 'accommodation_options', 'transport_options', 'offers', 'sources', 'evidence'):
        for entity in getattr(b, field):
            if hasattr(entity, 'tour_id'):
                entity.tour_id = a.product.id
        getattr(a, field).extend(getattr(b, field))
    return NormalizedTourBundle.model_validate(a.model_dump())


def compact(b):
    result = SimpleNamespace(**{key:getattr(b,key) for key in ('product','variants','departures','hotels','accommodation_options','transport_options','offers')})
    result.search_text = text_key(b.product.title)
    return result


class OfferOriginTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'catalog.sqlite3'
        self.catalog = TourCatalog(self.path)
        self.item = multi_origin()
        self.catalog.save_bundle(self.item)
        self.service = TourQueryService(self.catalog)
        self.browser = MiniAppTours(self.path)

    async def asyncTearDown(self):
        self.catalog.close()
        self.temp.cleanup()

    async def test_owned_origin_combined_with_transport_and_nights(self):
        filters = BrowseFilters(origin='تهران', transport_mode='bus', nights=9)
        self.assertEqual((await self.browser.search(filters))['total'], 0)
        self.assertEqual(self.service.search_tours(TourFilters(origin='تهران',transport_mode='bus',nights=9))['total'], 0)
        self.assertEqual(self.service.get_offers(self.item.product.id,TourFilters(origin='تهران',transport_mode='bus',nights=9)), [])
        self.assertEqual((await self.browser.search(filters.model_copy(update={'origin':'تبریز'})))['results'][0]['offer_count'], 1)

    async def test_price_bounds_sorting_origins_and_dates_use_matching_offers(self):
        other = tour('middle', '200')
        other.product.origin_options = [Location(name='تهران')]
        self.catalog.save_bundle(other)
        rows = await self.browser.search(BrowseFilters(origin='تهران',currency='USD',sort='price_desc'))
        self.assertEqual([r['title'] for r in rows['results']], ['تور middle',self.item.product.title])
        row = rows['results'][1]
        self.assertEqual(row['prices'][0]['components'], {'USD':'100'})
        self.assertEqual(row['origins'], ['تهران'])
        self.assertEqual(row['exact_departure_dates'], ['2099-01-01'])
        self.assertEqual(row['departure_labels'], ['حرکت تهران'])
        self.assertEqual((await self.browser.search(BrowseFilters(origin='تهران',currency='USD',price_min='250')))['total'],0)
        rows = await self.browser.search(BrowseFilters(origin='تبریز',currency='USD',price_max='200'))
        self.assertEqual(rows['total'],0)
        catalog = self.service.search_tours(TourFilters(origin='تهران'))['results'][0]
        self.assertEqual([l['name'] for l in catalog['origins']], ['تهران'])
        self.assertEqual([d['start']['iso_date'] for d in catalog['departure_options']], ['2099-01-01'])

    async def test_detail_scopes_owned_choices_and_associations(self):
        detail = await self.browser.detail(self.item.product.id, BrowseFilters(origin='تهران'))
        for field in ('offers','variants','hotels','accommodation_options','transport_options','departures'):
            self.assertEqual(len(detail[field]),1,field)
        self.assertEqual(detail['product']['origin_options'][0]['name'],'تهران')
        self.assertEqual(len(detail['product']['origin_options']),1)
        self.assertEqual(detail['hotels'][0]['name'],'Tehran Hotel')
        detail = await self.browser.detail(self.item.product.id, BrowseFilters(origin='تهران',meal_plan='FB'))
        self.assertEqual(len(detail['offers']),1)
        self.assertEqual(detail['matching_offer_ids'],[])
        self.assertIsNone(await self.browser.detail(self.item.product.id, BrowseFilters(origin='شیراز')))
        self.assertEqual(len((await self.browser.detail(self.item.product.id,BrowseFilters()))['offers']),2)

    async def test_exact_alias_owned_origin_missing_from_product_and_facets(self):
        self.item.product.origin_options = [Location(name='شیراز')]
        self.catalog.save_bundle(self.item)
        rows = await self.browser.search(BrowseFilters(origin='Tehran'))
        self.assertEqual(rows['total'],1)
        self.assertEqual(rows['catalog']['origins'], ['تبریز','تهران'])
        self.assertEqual((await self.browser.search(BrowseFilters(origin='تهر')))['total'],0)
        self.assertEqual((await self.browser.search(BrowseFilters(origin='شیراز')))['total'],0)

    async def test_offer_without_origin_falls_back_to_product_and_exact_alias(self):
        self.item.offers[0].origin = None
        self.catalog.save_bundle(self.item)
        self.assertEqual((await self.browser.search(BrowseFilters(origin='THR')))['results'][0]['offer_count'],1)
        self.assertEqual((await self.browser.search(BrowseFilters(origin='TBZ')))['results'][0]['offer_count'],2)
        self.assertEqual(len(self.service.get_offers(self.item.product.id,TourFilters(origin='THR'))),1)
        self.item.offers[0].origin = Location(country_code='IR')
        self.catalog.save_bundle(self.item)
        self.assertEqual((await self.browser.search(BrowseFilters(origin='THR')))['results'][0]['offer_count'],1)

    async def test_tahagasht_single_origin_regression(self):
        single = tour('single','150')
        single.product.origin_options = [Location(name='تهران',code='THR')]
        self.catalog.save_bundle(single)
        filters = BrowseFilters(query='single',origin='THR',currency='USD',price_max='150',nights=4,meal_plan='BB')
        before = await self.browser.search(filters)
        single.offers[0].origin = single.product.origin_options[0]
        self.catalog.save_bundle(single)
        after = await self.browser.search(filters)
        self.assertEqual(before['results'],after['results'])
        self.assertEqual(after['total'],1)

    async def test_unknown_schedule_does_not_borrow_other_origin_departures(self):
        self.item.offers[0].departure_scope = 'unknown'
        self.item.offers[0].departure_ids = []
        self.catalog.save_bundle(self.item)
        row = (await self.browser.search(BrowseFilters(origin='تهران')))['results'][0]
        self.assertEqual(row['exact_departure_dates'],[])
        self.assertEqual(row['departure_labels'],[])
        self.assertEqual(self.service.search_tours(TourFilters(origin='تهران'))['results'][0]['departure_options'],[])

    async def test_alias_only_origins_and_inactive_owned_origin_facets(self):
        self.item.offers[0].origin = Location(aliases=['THR'])
        self.item.offers[1].origin = Location(names_by_language={'fa':'تبریز'})
        self.catalog.save_bundle(self.item)
        result = await self.browser.search(BrowseFilters())
        self.assertEqual(result['catalog']['origins'],['THR','تبریز'])
        self.assertEqual(result['results'][0]['origins'],['THR','تبریز'])
        self.item.offers[1].availability_status = 'sold_out'
        self.catalog.save_bundle(self.item)
        result = await self.browser.search(BrowseFilters())
        self.assertEqual(result['catalog']['origins'],['THR'])
        self.assertEqual(result['results'][0]['origins'],['THR'])

    async def test_explicit_all_departure_scope_preserves_applicable_schedules(self):
        self.item.offers[0].departure_scope = 'all'
        self.item.offers[0].departure_ids = []
        self.catalog.save_bundle(self.item)
        row = self.service.search_tours(TourFilters(origin='THR'))['results'][0]
        self.assertEqual(len(row['departure_options']),2)
        self.assertEqual((await self.browser.search(BrowseFilters(origin='THR')))['results'][0]['departure_labels'],['حرکت تبریز','حرکت تهران'])

    async def test_hipersia_synthetic_original_owned_group(self):
        # Reuse public synthetic DOM, without editing worker_2's fixtures/tests.
        from tests.test_hipersia import fixture
        from tests.test_hipersia_relationships import bundle
        body = fixture('relationships-synthetic.html').replace('1401/11/20','1405/12/01')
        body = body.replace('مدت: 7 روزه','مدت: 7 شب و 8 روزه').replace('مدت: 9 روزه','مدت: 9 شب و 10 روزه')
        body = body.replace('محل حرکت: تهران','محل حرکت: تهران<br>وسیله نقلیه اصلی: قطار').replace('محل حرکت: تبریز','محل حرکت: تبریز<br>وسیله نقلیه اصلی: اتوبوس')
        _, item = await asyncio.to_thread(bundle, body)
        filters = TourFilters(origin='تهران',transport_mode='bus',nights=9)
        self.assertFalse([o for o in item.offers if self.service._offer_matches(o,item,filters)])
        browser = MiniAppTours()
        browser.records = [compact(item)]
        with patch('travel_crawlers.miniapp.current_bundle',return_value=True):
            self.assertFalse(browser._matches(BrowseFilters(origin='تهران',transport_mode='bus',nights=9)))
            self.assertEqual(len(browser._matches(BrowseFilters(origin='تبریز',transport_mode='bus',nights=9))),1)
