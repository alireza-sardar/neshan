"""Narvan source-shaped facts through the agency-neutral search contract."""
import dataclasses
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tests import test_narvan as narvan_fixtures
from travel_crawlers import registry
from travel_crawlers.agencies.narvan import search_facts
from travel_crawlers.agencies.narvan.extract import detail
from travel_crawlers.agencies.narvan.normalize import normalize
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import Location, NormalizedTourBundle
from travel_crawlers.search_projection import VERSION, offer_fact
from travel_crawlers.search_v2 import SearchFilters, UnifiedTours

NOW = datetime(2026, 10, 14, 13, tzinfo=timezone.utc)


def cart_bundle():
    html = (narvan_fixtures.FIX / 'domestic-detail.html').read_text().replace(
        'instock purchasable', 'instock purchasable product-type-simple virtual').replace(
        '</form></div></body>',
        '</form><a class="elementor-button" href="https://narvanecotour.com?add-to-cart=64014&amp;quantity=1&amp;e-redirect=1">'
        '<span class="elementor-button-text">شروع سفر</span></a>'
        '<div class="elementor-widget-text-editor">حداکثر ظرفیت: 20 نفر</div></div></body>')
    raw = narvan_fixtures.NarvanTests().observation()
    raw.payload['detail'] = detail(html, narvan_fixtures.DETAIL, 'domestic')
    bundle = normalize(raw, now=NOW)
    bundle.sources[0].raw_payload['map_places'] = ['مازندران']
    return bundle


class NarvanFrontTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.registration = patch.dict(registry.AGENCIES, {
            'narvan': dataclasses.replace(registry.get_agency('narvan'), tours_enabled=True),
        })
        self.registration.start()
        self.addCleanup(self.registration.stop)

    def test_cart_owns_comparable_price_and_reviewed_city(self):
        bundle = cart_bundle()
        self.assertTrue(bundle.product.currently_offered)
        fact, _, _, _ = offer_fact(bundle, bundle.offers[0])
        self.assertEqual(fact['route']['stops'][0]['id'], 'place:city:ir:kelardasht')
        self.assertEqual(fact['route']['visited_regions'][0]['name_fa'], 'مازندران')
        self.assertEqual(fact['route']['origin']['city']['name_fa'], 'تهران')
        self.assertIsNone(fact['route']['origin']['resolution_evidence'])
        self.assertEqual(fact['price']['per_person_irr'], '60000000')
        self.assertEqual(fact['price']['kind'], 'exact')
        self.assertEqual(fact['booking']['method'], 'source_cart')
        self.assertFalse(fact['capabilities']['live_quote'])

    def test_telegram_price_stays_indicative_and_noncomparable(self):
        bundle = normalize(narvan_fixtures.NarvanTests().observation(), now=NOW)
        fact, _, _, _ = offer_fact(bundle, bundle.offers[0])
        self.assertIsNone(fact['price']['per_person_irr'])
        self.assertEqual(fact['price']['kind'], 'indicative')
        self.assertEqual(search_facts.base_line(bundle.offers[0].price_lines[0]), False)

    def test_explicit_international_countries_without_flight_inference(self):
        source = SimpleNamespace(source_type='detail_page', source_url='https://narvanecotour.com/international/japan-tour/',
            observed_at=NOW.isoformat(), content_hash='public-example', raw_payload={
                'family': 'international', 'title': 'تور لوکس ژاپن پاییزی', 'map_places': []})
        bundle = SimpleNamespace(sources=[source], product=SimpleNamespace(title='تور لوکس ژاپن پاییزی'))
        regions = search_facts.visited_regions(bundle)
        self.assertEqual([row['id'] for row in regions], ['place:jp'])
        self.assertEqual(regions[0]['evidence']['source_url'], source.source_url)
        source.raw_payload['title'] = 'تور قرقیزستان و قزاقستان'
        self.assertEqual({row['id'] for row in search_facts.visited_regions(bundle)}, {'place:kg', 'place:kz'})
        source.raw_payload['title'] = 'تور ویتنام'
        source.raw_payload['flights'] = [{'connection': 'ژاپن'}]
        self.assertEqual([row['id'] for row in search_facts.visited_regions(bundle)], ['place:vn'])
        self.assertIsNone(search_facts.origin_city(Location(name='میدان ناشناخته', address='میدان ناشناخته')))

    def test_exact_boarding_evidence_and_no_default_city(self):
        location = Location(name='میدان آرژانتین', address='میدان آرژانتین')
        self.assertEqual(search_facts.origin_city(location)['id'], 'place:thr')
        self.assertIn('source_url', search_facts.origin_evidence(location))
        self.assertIsNone(search_facts.origin_city(Location(name='فرودگاه نامشخص')))

    def test_source_qualified_fixture_facts(self):
        fixture = Path(__file__).parent / 'fixtures/narvan/search-bundles.json'
        bundles = [NormalizedTourBundle.model_validate(row) for row in json.loads(fixture.read_text())]
        facts = {bundle.product.id: offer_fact(bundle, bundle.offers[0])[0] for bundle in bundles}
        khalkhal = facts['narvan:post-58464']
        self.assertEqual(khalkhal['route']['stops'][0]['id'], 'place:city:ir:khalkhal')
        self.assertEqual(khalkhal['route']['stops'][1]['id'], 'place:city:ir:khalkhal')
        self.assertEqual(khalkhal['price']['kind'], 'indicative')
        self.assertIsNone(khalkhal['price']['per_person_irr'])
        self.assertEqual(facts['narvan:post-64014']['price']['per_person_irr'], '60000000')
        self.assertEqual(facts['narvan:post-47878']['trip_kind'], 'day_trip')
        japan = facts['narvan:url:narvanecotour.com/international/japan-tour/']
        self.assertIn('place:jp', {place['id'] for place in japan['route']['visited_regions']})

    async def test_common_meta_places_search_and_default_off(self):
        bundle = cart_bundle()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'catalog.sqlite3'
            with TourCatalog(path) as catalog:
                catalog.save_bundle(bundle)
            reader = UnifiedTours(path, clock=lambda: NOW.timestamp())
            self.assertEqual(VERSION, 'offer-search-15')
            meta = await reader.meta()
            narvan = next(row for row in meta['agencies'] if row['id'] == 'narvan')
            self.assertEqual((narvan['name_fa'], narvan['current_count']), ('نارون اکوتور', 1))
            results = await reader.search(SearchFilters(agency_ids=['narvan']))
            self.assertEqual(results['total'], 1)
            self.assertEqual(results['results'][0]['route']['stops'][0]['id'], 'place:city:ir:kelardasht')
            exact = await reader.search(SearchFilters(agency_ids=['narvan'], origin_city_id='place:thr',
                                                      match_mode='strict'))
            self.assertEqual(exact['total'], 1)
            wrong = await reader.search(SearchFilters(agency_ids=['narvan'], destination_ids=['place:jp'],
                                                      match_mode='relaxed'))
            self.assertEqual(wrong['total'], 0)
            places = await reader.places('کلاردشت')
            self.assertEqual(places['items'][0]['name_fa'], 'کلاردشت')
            with patch.dict(registry.AGENCIES, {'narvan': dataclasses.replace(registry.get_agency('narvan'), tours_enabled=False)}):
                disabled = await UnifiedTours(path, clock=lambda: NOW.timestamp()).meta()
                self.assertNotIn('narvan', {row['id'] for row in disabled['agencies']})


if __name__ == '__main__':
    unittest.main()
