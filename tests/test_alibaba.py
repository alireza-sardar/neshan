import asyncio
import json
import os
import tempfile
import unittest
from dataclasses import replace
from datetime import date,datetime,timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs,urlsplit

from travel_crawlers import registry
from travel_crawlers.agencies.alibaba.extract import group_record,package_context,package_record
from travel_crawlers.agencies.alibaba.http import Client,public_url
from travel_crawlers.agencies.alibaba.normalize import merge_package_bundles,normalize,package_group_key
from travel_crawlers.agencies.alibaba.provider import AlibabaCrawler,bind_package_route
from travel_crawlers.agencies.alibaba.scope import PACKAGE_ROUTES,package_windows
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import CrawlBudget,CrawlScope,RawTourObservation,TourReference

FIXTURES=Path(__file__).parent/'fixtures'/'alibaba'
NOW=datetime(2026,10,17,17,30,tzinfo=timezone.utc)


def observation(record,key,url):
    return RawTourObservation(reference=TourReference(id='alibaba:'+key,agency_id='alibaba',
        source_url=url,source_kind='api',source_key=key),observed_at='2026-10-17T17:30:00+00:00',
        payload={'record':record})


class AlibabaTests(unittest.TestCase):
    def test_group_mixed_currencies_and_route_ownership(self):
        record=group_record(json.loads((FIXTURES/'group-russia.json').read_text()))
        bundle=normalize(observation(record,'group:2102',
            'https://www.alibaba.ir/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'),now=NOW)
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual([x.name for x in bundle.product.destination_stops[:3]],
            ['مورمانسک','زیردریایی هسته‌ای لنین','ساحل دریای بارنتز'])
        self.assertEqual([(x.amount_decimal,x.currency_code) for x in bundle.offers[0].price_lines[0].components],
            [('589000000','IRR'),('1590','USD')])
        self.assertEqual(len(bundle.departures),2)
        self.assertEqual([offer.extra_attributes['display_label'] for offer in bundle.offers[:2]],
            ['بزرگسال در اتاق دوتخته','بزرگسال در اتاق یک تخته'])
        bundle.model_dump_json()

    def test_rolling_package_plan_is_exact_and_bounded(self):
        windows=package_windows(date(2026,10,17))
        self.assertEqual(len(windows),6)
        self.assertEqual({('2026-10-31','2026-11-04'),('2026-11-14','2026-11-18')},
            {(row[4],row[5]) for row in windows})
        self.assertEqual({f'https://www.alibaba.ir/tour/{row[0]}/{row[1]}' for row in windows},PACKAGE_ROUTES)
        self.assertTrue(all(row[6]=='2' for row in windows))

    def test_completed_zero_result_windows_are_empty_not_failed(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                async def source(url):
                    query=parse_qs(urlsplit(url).query)
                    if 'plp-chunksearch' in url:
                        return {'result':{'availableSearch':{'origin':query['origin'][0],
                            'destination':query['destination'][0],'from':query['from'][0],
                            'to':query['to'][0],'rooms':query['rooms'][0],
                            'hasResult':True,'searchKey':'transient-test'}}},url
                    return {'result':{'isFinished':True,'hasResult':False,'totalResultCount':0,'plpItems':[]}},url
                crawler._json=source
                try:
                    await crawler._packages(crawler._store(),{'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'})
                    self.assertEqual(crawler.package_window_counts,
                        {'planned':2,'complete':0,'empty':2,'failed':0})
                    self.assertEqual(crawler._store().summary()['frontier'],
                        [{'kind':'package_window','status':'complete','count':2}])
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_dated_package_keeps_source_person_and_total_prices(self):
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        context=package_context(payload['chunk'],payload['result'])
        source_bundle=normalize(observation(package_record(context,context['items'][0]),'package:kish-source',
            'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)
        self.assertEqual(source_bundle.product.destination_stops[0].name,'کیش')
        context=bind_package_route(context,'iran-isfahan','iran-kish_island','اصفهان','کیش')
        record=package_record(context,context['items'][0])
        bundle=normalize(observation(record,'package:kish',
            'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual(bundle.offers[0].price_lines[0].components[0].amount_decimal,'277647000')
        self.assertEqual(bundle.offers[0].extra_attributes['source_total_price'],'555293000')
        self.assertEqual(bundle.offers[0].price_lines[0].original_label,
            'قیمت هر نفر (جستجوی ۲ بزرگسال)')
        self.assertEqual(bundle.hotels[0].star_rating,5)
        self.assertEqual(bundle.accommodation_options[0].stay_items[0].meal_plan,'BB')
        self.assertEqual(bundle.offers[0].extra_attributes['display_label'],
            ' · '.join((record['rooms'][0]['name'],record['rooms'][0]['board'])))
        self.assertEqual(bundle.product.origin_options[0].name,'اصفهان')
        self.assertEqual(bundle.product.destination_stops[0].name,'کیش')

    def test_package_uses_canonical_place_names_and_retains_source_label(self):
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        context=bind_package_route(package_context(payload['chunk'],payload['result']),
            'iran-isfahan','iran-kish_island','تهران','استانبول (ترکیه)')
        record=package_record(context,context['items'][0])
        bundle=normalize(observation(record,'package:istanbul',
            'https://www.alibaba.ir/tour/iran-tehran/turkey-istanbul'),now=NOW)
        self.assertIn('تور تهران به استانبول ·',bundle.product.title)
        self.assertNotIn('(ترکیه)',bundle.product.title)
        self.assertEqual(bundle.product.destination_stops[0].name,'استانبول')
        self.assertEqual(bundle.sources[0].raw_payload['search']['destination_name'],'استانبول (ترکیه)')
        self.assertNotIn('personPrice',bundle.offers[0].price_lines[0].original_label)

    def test_package_dates_group_by_route_hotel_and_stay_for_one_search_result(self):
        from travel_crawlers.search_projection import projection_entries
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        context=bind_package_route(package_context(payload['chunk'],payload['result']),
            'iran-isfahan','iran-kish_island','اصفهان','کیش')
        first=package_record(context,context['items'][0])
        second=json.loads(json.dumps(first));second['search']['start']='2026-11-05';second['search']['end']='2026-11-09'
        second['person_price']='300000000';second['total_price']='600000000'
        self.assertEqual(package_group_key(first),package_group_key(second))
        grouped=merge_package_bundles([
            normalize(observation(first,'package:kish:first','https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW),
            normalize(observation(second,'package:kish:second','https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)])
        self.assertEqual((len(grouped.departures),len(grouped.offers),len(grouped.sources)),(2,2,2))
        self.assertEqual(len(grouped.hotels),1)
        enabled=replace(registry.AGENCIES['alibaba'],tours_enabled=True)
        with patch.dict(registry.AGENCIES,{'alibaba':enabled},clear=True):
            entries=projection_entries(grouped)
        self.assertEqual(len(entries),1)
        fact=entries[0][1]
        self.assertEqual((fact['option_count'],fact['date_count']),(2,2))
        self.assertEqual(fact['price']['kind'],'from')
        self.assertEqual(fact['price']['per_person_irr'],'277647000')

    def test_detail_price_summary_uses_no_literal_separator(self):
        source=(Path(__file__).parents[1]/'telegram_web/assets/unified-tours.js').read_text()
        self.assertNotIn("priceSummary.append(el('span','·')",source)

    def test_past_group_departure_is_not_current(self):
        document=json.loads((FIXTURES/'group-russia.json').read_text())
        dates=document['data'][0]['attributes']['group_tour_dates']['data']
        for row in dates:row['attributes']['start']='2025-01-01';row['attributes']['end']='2025-01-08'
        bundle=normalize(observation(group_record(document),'group:2102',
            'https://www.alibaba.ir/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'),now=NOW)
        self.assertFalse(bundle.product.currently_offered)
        self.assertIn('no_future_fixed_departure',bundle.product.extra_attributes['qualification'])

    def test_zero_capacity_group_is_retained_but_not_current(self):
        document=json.loads((FIXTURES/'group-russia.json').read_text())
        document['data'][0]['attributes']['capacity']=0
        bundle=normalize(observation(group_record(document),'group:2102',
            'https://www.alibaba.ir/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'),now=NOW)
        self.assertFalse(bundle.product.currently_offered)
        self.assertIn('no_enabled_booking_choice',bundle.product.extra_attributes['qualification'])
        self.assertTrue(all(offer.booking_url is None for offer in bundle.offers))

    def test_expired_package_search_is_retained_but_not_current(self):
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        payload['result']['result']['resultExpiration']='2026-10-17T16:00:00+00:00'
        context=package_context(payload['chunk'],payload['result'])
        bundle=normalize(observation(package_record(context,context['items'][0]),'package:kish',
            'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)
        self.assertFalse(bundle.product.currently_offered)
        self.assertEqual(bundle.offers[0].availability_status,'unknown')
        self.assertIn('expired_or_unverified_search_choice',bundle.product.extra_attributes['qualification'])

    def test_transport_rejects_private_or_unbounded_requests(self):
        self.assertTrue(public_url('https://www.alibaba.ir/api/group-tours'))
        self.assertFalse(public_url('http://www.alibaba.ir/api/group-tours'))
        self.assertFalse(public_url('https://example.com/api/group-tours'))
        with self.assertRaisesRegex(ValueError,'invalid_alibaba_transport_bounds'):
            Client(delay=.1)

    def test_archive_normalize_force_performs_no_network(self):
        async def run():
            payload=json.loads((FIXTURES/'package-kish.json').read_text())
            context=package_context(payload['chunk'],payload['result'])
            record=package_record(context,context['items'][0])
            with tempfile.TemporaryDirectory() as directory:
                archive=Path(directory)/'archive.sqlite3';catalog_path=Path(directory)/'catalog.sqlite3'
                crawler=AlibabaCrawler(db=archive,now=NOW)
                crawler._store().save('package:test','package',
                    'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island',record,'2026-10-17T17:30:00+00:00')
                async def forbidden(*_args,**_kwargs):raise AssertionError('network called')
                crawler.client.get=forbidden
                catalog=TourCatalog(catalog_path)
                events=[]
                try:
                    async for event in crawler.crawl(catalog,CrawlScope(archive_only=True),CrawlBudget(),force=True):
                        events.append(event)
                finally:
                    catalog.close();await crawler.aclose()
                self.assertEqual(events[-1].saved,1)
        asyncio.run(run())

    def test_registry_is_lazy_and_default_off(self):
        self.assertIn('alibaba',registry.AGENCIES)
        self.assertFalse(registry.AGENCIES['alibaba'].tours_enabled)
        crawler=registry.create_crawler('alibaba',db=Path(tempfile.gettempdir())/'alibaba-test-unused.sqlite3')
        self.assertIsInstance(crawler,AlibabaCrawler)
        asyncio.run(crawler.aclose())

    def test_search_adapter_has_no_comparable_mixed_currency_price(self):
        from travel_crawlers.search_projection import offer_fact
        document=json.loads((FIXTURES/'group-russia.json').read_text())
        document['data'][0]['attributes']['group_tour_dates']['data'][0]['attributes']['prices'][0]['priceItem'].reverse()
        record=group_record(document)
        bundle=normalize(observation(record,'group:2102',
            'https://www.alibaba.ir/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'),now=NOW)
        enabled=replace(registry.AGENCIES['alibaba'],tours_enabled=True)
        with patch.dict(registry.AGENCIES,{'alibaba':enabled},clear=True):
            fact,_,_,extra=offer_fact(bundle,bundle.offers[0])
        self.assertIsNone(fact['price']['per_person_irr'])
        self.assertEqual(fact['agency']['name_fa'],'علی‌بابا')
        self.assertEqual(fact['date']['kind'],'fixed')
        self.assertEqual(fact['trip_kind'],'group_tour')
        self.assertEqual(fact['offer_label'],'بزرگسال در اتاق دوتخته')
        self.assertEqual([part['currency'] for part in fact['price']['components']],['IRR','USD'])


if __name__=='__main__':unittest.main()
