import asyncio
import json
import os
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch

from travel_crawlers import registry
from travel_crawlers.agencies.alibaba.extract import group_record,package_context,package_record
from travel_crawlers.agencies.alibaba.http import Client,public_url
from travel_crawlers.agencies.alibaba.normalize import normalize
from travel_crawlers.agencies.alibaba.provider import AlibabaCrawler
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
        bundle.model_dump_json()

    def test_dated_package_keeps_source_person_and_total_prices(self):
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        context=package_context(payload['chunk'],payload['result'])
        record=package_record(context,context['items'][0])
        bundle=normalize(observation(record,'package:kish',
            'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual(bundle.offers[0].price_lines[0].components[0].amount_decimal,'277647000')
        self.assertEqual(bundle.offers[0].extra_attributes['source_total_price'],'555293000')
        self.assertEqual(bundle.hotels[0].star_rating,5)
        self.assertEqual(bundle.accommodation_options[0].stay_items[0].meal_plan,'BB')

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
        record=group_record(json.loads((FIXTURES/'group-russia.json').read_text()))
        bundle=normalize(observation(record,'group:2102',
            'https://www.alibaba.ir/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'),now=NOW)
        enabled=replace(registry.AGENCIES['alibaba'],tours_enabled=True)
        with patch.dict(registry.AGENCIES,{'alibaba':enabled},clear=True):
            fact,_,_,extra=offer_fact(bundle,bundle.offers[0])
        self.assertIsNone(fact['price']['per_person_irr'])
        self.assertEqual(fact['agency']['name_fa'],'علی‌بابا')
        self.assertEqual(fact['date']['kind'],'fixed')
        self.assertEqual(fact['trip_kind'],'group_tour')


if __name__=='__main__':unittest.main()
