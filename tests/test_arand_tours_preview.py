"""Arand source-shaped offers through the agency-neutral Tours v2 projection."""
import dataclasses
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.test_arand_provider import NOW, observation
from travel_crawlers import registry
from travel_crawlers.agencies.arand import normalize as normalizer
from travel_crawlers.agencies.arand import search_facts
from travel_crawlers.agencies.arand.extract import _price_groups
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.core.html import Document
from travel_crawlers.miniapp import BrowseFilters, MiniAppTours
from travel_crawlers.search_projection import offer_fact, price_fact
from travel_crawlers.search_v2 import DetailFilters, SearchFilters, UnifiedTours


def reviewed_offer(city='تهران'):
    raw = observation()
    digest = hashlib.sha256(raw.payload['detail']['program'][0]['text'].encode()).hexdigest()
    review = {digest: {'stops': [{'day': 1, 'name': 'شیرگاه'},
                               {'day': 1, 'name': 'جنگل و دریاچه برنجستانک'}],
                       'return': 'تهران', 'stays': [], 'origin_city': city, 'onsite': False}}
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / 'review.json'
        path.write_text(json.dumps(review, ensure_ascii=False))
        with patch.object(normalizer, 'REVIEW_PATH', path):
            return normalizer.normalize(raw, now=NOW)


def reviewed_foreign_groups():
    raw=observation()
    page=raw.payload['detail']
    page['top_status']='موجود 8 روزه از 1 آبان 1405 از 205,000,000 تومان + 1295 دلار + 45 دلار ویزا'
    page['glance'].append({'label':'مدت','value':'8 روزه از 1 آبان (7 روز و 6 شب)'})
    page['glance'][2]['value']='هواپیما'
    page['glance'][3]['value']='از 205,000,000 تومان + 1295 دلار'
    page['booking']['per_person']='از 205,000,000 تومان + 1295 دلار'
    page['program']=[{**page['program'][0],'day':str(day),'date':f'1405/08/{day:02d}'} for day in range(1,9)]
    fixture=Path(__file__).parent/'fixtures'/'arand'/'foreign-hotel-groups.html'
    page['price_groups']=_price_groups(Document(fixture.read_text()).root)
    raw.payload['listing']['categories']=[1]
    digest=hashlib.sha256('\n'.join(x['text'] for x in page['program']).encode()).hexdigest()
    review={digest:{'stops':[{'day':1,'name':'نایروبی'}],'return':'تهران',
        'stays':[{'name':'هتل (نایروبی)','type':'hotel','city':'نایروبی','nights':6}],
        'origin_city':'تهران','onsite':False}}
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'review.json';path.write_text(json.dumps(review,ensure_ascii=False))
        with patch.object(normalizer,'REVIEW_PATH',path):return normalizer.normalize(raw,now=NOW)


class ArandToursPreview(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.registration = patch.dict(registry.AGENCIES, {
            'arand': dataclasses.replace(registry.get_agency('arand'), tours_enabled=True),
        })
        self.registration.start()
        self.addCleanup(self.registration.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'catalog.sqlite3'
        self.catalog = TourCatalog(self.path)
        self.addCleanup(self.catalog.close)
        self.reader = UnifiedTours(self.path, clock=lambda: NOW.timestamp())

    async def test_current_offer_appears_in_common_meta_search_detail_and_v1_stays_narrow(self):
        bundle = reviewed_offer()
        self.assertTrue(bundle.product.currently_offered)
        self.catalog.save_bundle(bundle)
        agency = next(a for a in (await self.reader.meta())['agencies'] if a['id'] == 'arand')
        self.assertEqual((agency['name_fa'], agency['current_count'], agency['capabilities']['live_quote']),
                         ('آرند تور', 1, False))
        results = await self.reader.search(SearchFilters(agency_ids=['arand']))
        self.assertEqual(results['total'], 1)
        offer = results['results'][0]
        self.assertEqual((offer['date']['kind'], offer['duration']['bucket'], offer['trip_kind']),
                         ('fixed', 'day_trip', 'day_trip'))
        self.assertEqual(offer['route']['origin']['city']['name_fa'], 'تهران')
        self.assertEqual(offer['route']['origin']['meeting_point'], bundle.offers[0].origin.address)
        self.assertEqual([stop['name_fa'] for stop in offer['route']['stops']],
                         ['شیرگاه', 'جنگل و دریاچه برنجستانک'])
        self.assertEqual(offer['price']['per_person_irr'], '37000000')
        self.assertFalse(offer['capabilities']['live_quote'])
        detail = await self.reader.detail(bundle.product.id, DetailFilters(offer_id=bundle.offers[0].id))
        self.assertEqual(detail['preselected_offer_id'], bundle.offers[0].id)
        self.assertEqual(len(detail['offers']), 1)
        self.assertEqual((await MiniAppTours(self.path).search(BrowseFilters()))['total'], 0)

    async def test_unknown_city_is_relaxed_only_and_not_tehran(self):
        bundle = reviewed_offer(city=None)
        self.catalog.save_bundle(bundle)
        fact, _, _, _ = offer_fact(bundle, bundle.offers[0])
        self.assertIsNone(fact['route']['origin']['city'])
        self.assertEqual(fact['route']['origin']['meeting_point'], bundle.offers[0].origin.address)
        relaxed = await self.reader.search(SearchFilters(agency_ids=['arand'], origin_city_id='place:thr'))
        self.assertEqual(relaxed['total'], 1)
        self.assertIn('origin_city', relaxed['results'][0]['match']['unknown'])
        strict = await self.reader.search(SearchFilters(agency_ids=['arand'], origin_city_id='place:thr',
                                                        match_mode='strict'))
        self.assertEqual(strict['total'], 0)

    async def test_explicit_regions_filter_without_rewriting_stops(self):
        bundle = reviewed_offer()
        bundle.sources[0].raw_payload['glance'].extend([
            {'label': 'استان‌ مورد بازدید', 'value': 'مازندران'},
            {'label': 'استان‌های مورد بازدید', 'value': 'اردبیل گیلان'},
            {'label': 'استان‌ مورد بازدید', 'value': 'خراسان'},
        ])
        self.catalog.save_bundle(bundle)
        result = (await self.reader.search(SearchFilters(agency_ids=['arand'])))['results'][0]
        self.assertEqual({r['name_fa'] for r in result['route']['visited_regions']},
                         {'مازندران', 'اردبیل', 'گیلان'})
        self.assertEqual([stop['name_fa'] for stop in result['route']['stops']],
                         ['شیرگاه', 'جنگل و دریاچه برنجستانک'])
        mazandaran = next(r['id'] for r in result['route']['visited_regions']
                         if r['name_fa'] == 'مازندران')
        strict = await self.reader.search(SearchFilters(agency_ids=['arand'],
            destination_ids=[mazandaran], match_mode='strict'))
        self.assertEqual(strict['total'], 1)

    def test_foreign_base_and_visa_remain_separate(self):
        bundle = reviewed_offer()
        offer = bundle.offers[0]
        parts = normalizer.mixed_money('از 40,000,000 تومان + 490 دلار',
            'موجود 5 روزه از 1 آبان 1405 از 40,000,000 تومان + 490 دلار + 45 دلار ویزا',
            offer.id, bundle.sources[0].id)
        offer.price_lines[0].components = parts[:2]
        offer.price_components = parts[2:]
        offer.price_kind = 'from'
        offer.price_completeness = 'partial'
        price = price_fact(offer, search_facts)
        self.assertEqual(price['kind'], 'from')
        self.assertIsNone(price['per_person_irr'])
        self.assertEqual(price['components'], [
            {'amount': '400000000', 'currency': 'IRR'}, {'amount': '490', 'currency': 'USD'}])
        self.assertEqual(price['additional_costs'][0]['type'], 'visa')
        self.assertEqual(price['additional_costs'][0]['amount'], '45')

    async def test_foreign_price_is_unknown_under_irr_filter(self):
        bundle = reviewed_offer()
        offer = bundle.offers[0]
        parts = normalizer.mixed_money('از 40,000,000 تومان + 490 دلار', '',
                                        offer.id, bundle.sources[0].id)
        offer.price_lines[0].components = parts
        offer.price_kind = 'from'
        offer.price_completeness = 'partial'
        self.catalog.save_bundle(bundle)
        relaxed = await self.reader.search(SearchFilters(agency_ids=['arand'], price_max_irr='500000000'))
        self.assertEqual(relaxed['total'], 1)
        self.assertIn('price', relaxed['results'][0]['match']['unknown'])
        strict = await self.reader.search(SearchFilters(agency_ids=['arand'], price_max_irr='500000000',
                                                        match_mode='strict'))
        self.assertEqual(strict['total'], 0)

    async def test_foreign_groups_are_distinct_offer_owned_search_and_detail_facts(self):
        bundle=reviewed_foreign_groups()
        self.assertTrue(bundle.product.currently_offered)
        self.catalog.save_bundle(bundle)
        results=await self.reader.search(SearchFilters(agency_ids=['arand']))
        self.assertEqual(results['total'],2)
        by_label={r['offer_label']:r for r in results['results']}
        self.assertEqual(set(by_label),{'سفر گروهی کنیا 5 ستاره','ECO'})
        self.assertEqual(by_label['ECO']['price']['original'],{'amount':'1295','currency':'USD'})
        self.assertEqual(by_label['سفر گروهی کنیا 5 ستاره']['price']['original'],{'amount':'1550','currency':'USD'})
        self.assertTrue(all(r['price']['per_person_irr'] is None for r in by_label.values()))
        self.assertEqual([h['name_fa'] for h in by_label['ECO']['hotels']],
                         ['kije place','rhino tourist camp','sweet lake resort'])
        self.assertEqual(by_label['ECO']['price']['additional_costs'][0]['type'],'flight')
        self.assertEqual(by_label['ECO']['price']['additional_costs'][0]['amount'],'2050000000')
        detail=await self.reader.detail(bundle.product.id,DetailFilters(offer_id=by_label['ECO']['offer_id']))
        self.assertEqual(len(detail['offers']),2)
        self.assertEqual(len(detail['accommodation_options']),2)
        self.assertEqual(len(detail['published_offers']),2)
        eco=next(o for o in detail['published_offers'] if o['id']==by_label['ECO']['offer_id'])
        self.assertEqual([l['components'][0]['amount_decimal'] for l in eco['price_lines']],
                         ['1295','1790','1250','1100'])
        self.assertNotEqual(eco['accommodation_option_id'],next(o for o in detail['published_offers']
                            if o['id']!=eco['id'])['accommodation_option_id'])


if __name__ == '__main__':
    unittest.main()
