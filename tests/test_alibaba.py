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
from travel_crawlers.agencies.alibaba.cli import exit_code
from travel_crawlers.agencies.alibaba.http import Client,public_url
from travel_crawlers.agencies.alibaba.normalize import (_origin_fact,_stay_claims,_structured_route,
    merge_package_bundles,normalize,package_group_key)
from travel_crawlers.agencies.alibaba.provider import AlibabaCrawler,bind_package_route,group_params
from travel_crawlers.agencies.alibaba.scope import (PACKAGE_DATE_SHARDS,PACKAGE_HORIZON_DAYS,
    PACKAGE_ROUTES,PACKAGE_SEEDS,package_pair_shard,timetable_ranges)
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import CrawlBudget,CrawlScope,RawTourObservation,TourReference

FIXTURES=Path(__file__).parent/'fixtures'/'alibaba'
NOW=datetime(2026,10,17,17,30,tzinfo=timezone.utc)


def observation(record,key,url):
    return RawTourObservation(reference=TourReference(id='alibaba:'+key,agency_id='alibaba',
        source_url=url,source_kind='api',source_key=key),observed_at='2026-10-17T17:30:00+00:00',
        payload={'record':record})


class AlibabaTests(unittest.TestCase):
    def test_group_structured_origin_patterns_and_return_only_counterexample(self):
        patterns=json.loads((FIXTURES/'group-semantic-patterns.json').read_text())
        for case in patterns['origins']:
            with self.subTest(case=case['name']):
                record={'tables':case.get('tables',[]),'rich_texts':case.get('rich_texts',[]),
                    'program':case.get('program',[]),'transport_description':case.get('transport_description','')}
                name,claim,path=_origin_fact(record)
                self.assertEqual(name,case['expected'])
                if case['expected']:
                    self.assertTrue(claim);self.assertTrue(path)
                else:self.assertEqual((claim,path),(None,None))

    def test_group_written_and_rich_text_stays_keep_owned_nights(self):
        patterns=json.loads((FIXTURES/'group-semantic-patterns.json').read_text())
        for case in patterns['stays']:
            with self.subTest(case=case['name']):
                record={'stay_description':case.get('stay_description',''),'rich_texts':case.get('rich_texts',[])}
                claims=_stay_claims(record)
                self.assertEqual([(x[0],case['expected'][i]['name_contains'] in x[1]) for i,x in enumerate(claims)],
                    [(x['nights'],True) for x in case['expected']])
                self.assertTrue(all(path.startswith(('attributes.','content.')) for *_,path in claims))

    def test_group_closed_table_route_supplies_ordered_stop(self):
        case=json.loads((FIXTURES/'group-semantic-patterns.json').read_text())['routes'][0]
        names,claim,path=_structured_route({'tables':case['tables'],'transport_description':''})
        self.assertEqual(names,case['expected'])
        self.assertIn('تهران - گوانجو - تهران',claim)
        self.assertEqual(path,'content.table.item[id=7].value')

    def test_group_record_retains_bounded_rich_text_items(self):
        document=json.loads((FIXTURES/'group-null-position.json').read_text())
        document['data'][0]['attributes']['content'].insert(0,{
            '__component':'common.rich-text','id':999,
            'content':'<h2>خدمات</h2><ul><li>اقامت ۲ شب در هتل نمونه</li></ul>'})
        record=group_record(document)
        self.assertEqual(record['version'],'alibaba-api-3')
        self.assertEqual(record['rich_texts'][0]['items'],['اقامت ۲ شب در هتل نمونه'])

    def test_group_origin_and_stay_evidence_paths_survive_normalization(self):
        document=json.loads((FIXTURES/'group-null-position.json').read_text())
        attrs=document['data'][0]['attributes']
        table=next(block for block in attrs['content'] if block['__component']=='common.table')
        movement=next(row for row in table['firstTable'] if row['key']=='زمان و محل حرکت')
        movement['value']='۲۱ آبان، فرودگاه امام خمینی'
        attrs['stayDescription']='دو شب اقامت در هتل زریوار مریوان'
        record=group_record(document)
        bundle=normalize(observation(record,'group:2092',
            'https://www.alibaba.ir/gtour/days-tours/iran/pdp/gtd03-ghaleroodkhan-mordabsaravan'),now=NOW)
        self.assertEqual(bundle.product.origin_options[0].city,'تهران')
        self.assertEqual(bundle.accommodation_options[0].stay_items[0].nights,2)
        origin=next(x for x in bundle.evidence if x.field_path=='origin_options[0]')
        stay=next(x for x in bundle.evidence if x.field_path=='stay_items')
        self.assertIn('content.table.item[id=',origin.json_path)
        self.assertEqual(origin.raw_value,'۲۱ آبان، فرودگاه امام خمینی')
        self.assertEqual(stay.json_path,'attributes.stayDescription')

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
        self.assertTrue(all(offer.price_kind=='indicative' for offer in bundle.offers))
        bundle.model_dump_json()

    def test_group_traveler_labels_preserve_bed_occupancy_and_age_semantics(self):
        document=json.loads((FIXTURES/'group-russia.json').read_text())
        rows=json.loads((FIXTURES/'group-vietnam-prices.json').read_text())
        document['data'][0]['attributes']['capacity']=25
        for departure_index,departure in enumerate(document['data'][0]['attributes']['group_tour_dates']['data']):
            departure['attributes']['prices']=json.loads(json.dumps(rows))
            for row in departure['attributes']['prices']:
                row['id']+=departure_index*100
        bundle=normalize(observation(group_record(document),'group:2124',
            'https://www.alibaba.ir/gtour/international/asia/pdp/gti003-vietnam'),now=NOW)
        lines=[offer.price_lines[0] for offer in bundle.offers[:5]]
        self.assertEqual([line.traveler_category for line in lines],['adult','adult','child','child','infant'])
        self.assertEqual([(line.age_min,line.age_max) for line in lines],[(12,70),(12,70),(6,12),(2,6),(0,2)])
        self.assertEqual([line.bed_requirement for line in lines],
            ['unknown','unknown','with_bed','without_bed','unknown'])
        self.assertEqual([line.room_occupancy for line in lines],[2,1,None,None,None])
        self.assertTrue(all(offer.capacity==25 for offer in bundle.offers[:5]))
        bed_evidence=[x for x in bundle.evidence if x.field_path=='price_lines[0].bed_requirement']
        occupancy_evidence=[x for x in bundle.evidence if x.field_path=='price_lines[0].room_occupancy']
        self.assertEqual(len(bed_evidence),10)
        self.assertEqual(len(occupancy_evidence),10)
        self.assertTrue(all(x.json_path.endswith('.title') for x in bed_evidence+occupancy_evidence))

    def test_group_query_uses_run_clock_without_position_or_capacity_filters(self):
        params=group_params(NOW,3)
        self.assertEqual(params['filters[$and][0][filters[group_tour_dates][start][$gt]]'],'2026-10-17')
        self.assertEqual(params['pagination[page]'],'3')
        self.assertFalse(any('position' in key or 'capacity' in key for key in params))

    def test_group_refresh_cadence_stays_inside_24_hours(self):
        with tempfile.TemporaryDirectory() as directory:
            crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW);store=crawler._store()
            try:
                self.assertTrue(crawler._group_refresh_due(store))
                store.add('group_listing','recent')
                store.finish('group_listing','recent',{'state':'complete'},'2026-10-17T00:30:00+00:00')
                self.assertFalse(crawler._group_refresh_due(store))
                store.add('group_listing','old')
                store.finish('group_listing','old',{'state':'complete'},'2026-10-16T22:00:00+00:00')
                store.finish('group_listing','recent',{'state':'complete'},'2026-10-16T23:00:00+00:00')
                self.assertTrue(crawler._group_refresh_due(store))
            finally:asyncio.run(crawler.aclose())

    def test_group_listing_paginates_and_accepts_null_position(self):
        async def run():
            detail=json.loads((FIXTURES/'group-null-position.json').read_text())
            first=json.loads(json.dumps(detail['data'][0]));second=json.loads(json.dumps(first))
            second['id']=2093;second['attributes']['slug']='/gtd04-masoole-mordabsaravan'
            cards=[]
            for row in (first,second):
                attrs=row['attributes'];cards.append({'id':row['id'],'attributes':{
                    'slug':attrs['slug'],'type':attrs['type'],'continent':attrs.get('continent'),
                    'capacity':attrs['capacity'],'position':None,
                    'group_tour_categories':attrs['group_tour_categories']}})
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                calls=[]
                async def source(url):
                    calls.append(url);query=parse_qs(urlsplit(url).query)
                    if 'filters[slug][$eq]' in query:
                        body=json.loads(json.dumps(detail));body['data'][0]['id']=2092 if 'ghaleroodkhan' in query['filters[slug][$eq]'][0] else 2093
                        body['data'][0]['attributes']['slug']=query['filters[slug][$eq]'][0]
                        return body,url
                    page=int(query['pagination[page]'][0])
                    return {'data':[cards[page-1]],'meta':{'pagination':{
                        'page':page,'pageSize':1,'pageCount':2,'total':2}}},url
                crawler._json=source
                try:
                    await crawler._groups(crawler._store())
                    self.assertEqual(crawler.group_listing_counts,
                        {'source_items':2,'pages':2,'accepted_items':2,'rejected_items':0})
                    listing=crawler._store().frontier('group_listing','2026-10-17')['payload']
                    self.assertEqual(listing['unit_ids'],['group:2092','group:2093'])
                    listing_calls=[parse_qs(urlsplit(x).query) for x in calls if 'filters%5Bslug%5D' not in x]
                    self.assertEqual([x['pagination[page]'][0] for x in listing_calls],['1','2'])
                    self.assertTrue(all(not any('position' in k or 'capacity' in k for k in x) for x in listing_calls))
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_group_departure_capacity_is_classified_after_capture(self):
        document=json.loads((FIXTURES/'group-null-position.json').read_text())
        dates=document['data'][0]['attributes']['group_tour_dates']['data']
        dates[0]['attributes']['capacity']=0
        dates[1]['attributes']['capacity']=7
        bundle=normalize(observation(group_record(document),'group:2092',
            'https://www.alibaba.ir/gtour/days-tours/iran/pdp/gtd03-ghaleroodkhan-mordabsaravan'),now=NOW)
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual(bundle.departures[0].availability_status,'sold_out')
        self.assertEqual(bundle.departures[0].extra_attributes['qualification'],['sold_out_zero_capacity'])
        self.assertEqual(bundle.departures[1].availability_status,'available')
        sold_out_offers=[x for x in bundle.offers if x.departure_ids==[bundle.departures[0].id]]
        self.assertTrue(sold_out_offers)
        self.assertTrue(all(x.booking_method is None and x.availability_status=='sold_out' for x in sold_out_offers))

    def test_group_departure_rejections_are_persisted_separately(self):
        document=json.loads((FIXTURES/'group-null-position.json').read_text())
        document['data'][0]['attributes']['group_tour_dates']['data'][0]['attributes']['capacity']=0
        record=group_record(document)
        with tempfile.TemporaryDirectory() as directory:
            crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
            try:
                key='group:2092';url='https://www.alibaba.ir/gtour/Domestic_tours/asia/pdp/gtd03-ghaleroodkhan-mordabsaravan'
                crawler._store().save(key,'group',url,record,'2026-10-17T17:30:00+00:00')
                bundle=crawler.normalize_tour(observation(record,key,url))
                summary=crawler._store().summary()
                self.assertTrue(bundle.product.currently_offered)
                self.assertEqual(summary['choice_decisions'],{'eligible':2,'rejected':1})
                self.assertEqual(summary['choice_reasons_overlapping'],{'sold_out_zero_capacity':1})
            finally:asyncio.run(crawler.aclose())

    def test_group_invalid_date_pair_never_gets_booking_path(self):
        document=json.loads((FIXTURES/'group-null-position.json').read_text())
        row=document['data'][0]['attributes']['group_tour_dates']['data'][0]['attributes']
        row['end']='2026-10-20'
        bundle=normalize(observation(group_record(document),'group:2092',
            'https://www.alibaba.ir/gtour/Domestic_tours/asia/pdp/gtd03-ghaleroodkhan-mordabsaravan'),now=NOW)
        departure=bundle.departures[0]
        self.assertEqual(departure.availability_status,'unknown')
        self.assertEqual(departure.extra_attributes['qualification'],['invalid_departure_date'])
        self.assertTrue(all(x.booking_method is None for x in bundle.offers if x.departure_ids==[departure.id]))

    def test_reviewed_routes_and_timetable_probes_are_exact_and_bounded(self):
        self.assertEqual(len(PACKAGE_SEEDS),12)
        self.assertEqual({f'https://www.alibaba.ir/tour/{row[0]}/{row[1]}' for row in PACKAGE_SEEDS},PACKAGE_ROUTES)
        self.assertIn(('iran-tehran','turkey-istanbul','تهران','استانبول'),PACKAGE_SEEDS)
        self.assertEqual(timetable_ranges(date(2026,10,17),4),(
            ('2026-10-22','2026-10-26'),('2026-11-01','2026-11-05'),('2026-11-11','2026-11-15')))

    def test_completed_zero_result_windows_are_empty_not_failed(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                async def source(url):
                    query=parse_qs(urlsplit(url).query)
                    if 'plp-chunksearch' in url:
                        return {'result':{'availableSearch':{'origin':query['origin'][0],
                            'destination':query['destination'][0],'from':'2026-10-22',
                            'to':'2026-10-26','rooms':'2','hasResult':False}}},url
                    if '/timetable/' in url:return {'result':{'timeTableCalendarMinPriceItems':[]}},url
                    raise AssertionError(url)
                crawler._json=source
                try:
                    status,_=await crawler._package_result(crawler._store(),PACKAGE_SEEDS[-1],
                        '2026-10-22','2026-10-26')
                    self.assertEqual(status,'empty')
                    self.assertEqual(crawler.package_window_counts,
                        {'planned':1,'complete':0,'empty':1,'failed':0,'deferred':0,'resumed':0,
                         'source_items':0,'accepted_items':0,'rejected_items':0})
                    window=crawler._store().frontier('package_window',
                        'iran-isfahan:iran-kish_island:2026-10-22:2026-10-26:2')
                    self.assertEqual(window['payload']['chunk_has_result'],False)
                    self.assertEqual(window['payload']['nights'],4)
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_finished_rows_override_contradictory_has_result_false(self):
        async def run():
            payload=json.loads((FIXTURES/'package-kish.json').read_text())
            chunk=json.loads(json.dumps(payload['chunk']))
            chunk['result']['availableSearch']['searchKey']='transient-test'
            result=json.loads(json.dumps(payload['result']))
            result['result']['hasResult']=False
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                async def source(url):return (chunk if 'plp-chunksearch' in url else result),url
                crawler._json=source
                try:
                    status,_=await crawler._package_result(crawler._store(),PACKAGE_SEEDS[-1],
                        '2026-10-22','2026-10-26')
                    self.assertEqual(status,'complete')
                    window=crawler._store().frontier('package_window',
                        'iran-isfahan:iran-kish_island:2026-10-22:2026-10-26:2')['payload']
                    self.assertEqual((window['result_has_result'],window['source_items']),(False,1))
                    record=json.loads(next(crawler._store().rows())['payload'])
                    self.assertEqual(record['search']['result_has_result'],False)
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_package_result_rejections_are_counted_and_archived(self):
        async def run():
            payload=json.loads((FIXTURES/'package-kish.json').read_text())
            chunk=json.loads(json.dumps(payload['chunk']))
            available=chunk['result']['availableSearch'];available['hasResult']=True
            available['searchKey']='transient-test'
            result=json.loads(json.dumps(payload['result']))
            invalid=json.loads(json.dumps(result['result']['plpItems'][0]))
            invalid['id']='invalid-row';invalid['selectedAccommodations']['rooms']=[]
            result['result']['plpItems'].append(invalid);result['result']['totalResultCount']=2
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                async def source(url):
                    if 'plp-chunksearch' in url:return chunk,url
                    if 'plp-result' in url:return result,url
                    if '/timetable/' in url:
                        return {'result':{'timeTableCalendarMinPriceItems':[]}},url
                    raise AssertionError(url)
                crawler._json=source
                try:
                    status,_=await crawler._package_result(crawler._store(),PACKAGE_SEEDS[-1],
                        '2026-10-22','2026-10-26')
                    self.assertEqual(status,'complete')
                    counts=crawler.package_window_counts
                    self.assertEqual((counts['source_items'],counts['accepted_items'],counts['rejected_items']),(2,1,1))
                    self.assertEqual(crawler.package_rejection_reasons,{'package_rooms_missing':1})
                    rows=list(crawler._store().rows())
                    self.assertEqual({row['kind'] for row in rows},{'package','package_rejected'})
                    rejected=next(row for row in rows if row['kind']=='package_rejected')
                    self.assertEqual(json.loads(rejected['reasons']),['package_rooms_missing'])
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
            'قیمت لحظه‌ای هر نفر (جستجوی ۲ بزرگسال) — قابل تغییر')
        self.assertEqual(bundle.offers[0].price_lines[0].quantity_constraints,{'fixed_count':2})
        self.assertEqual(bundle.offers[0].price_kind,'indicative')
        self.assertEqual(bundle.hotels[0].star_rating,5)
        self.assertEqual(bundle.accommodation_options[0].stay_items[0].meal_plan,'BB')
        self.assertEqual(bundle.offers[0].extra_attributes['display_label'],
            ' · '.join((record['rooms'][0]['name'],record['rooms'][0]['board'])))
        self.assertEqual(bundle.product.origin_options[0].name,'اصفهان')
        self.assertEqual(bundle.product.destination_stops[0].name,'کیش')

    def test_package_uses_canonical_place_names_and_retains_source_label(self):
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        context=package_context(payload['chunk'],payload['result'])
        context['destination_name']='استانبول (ترکیه)'
        context=bind_package_route(context,'iran-isfahan','iran-kish_island','تهران','استانبول')
        record=package_record(context,context['items'][0])
        bundle=normalize(observation(record,'package:istanbul',
            'https://www.alibaba.ir/tour/iran-tehran/turkey-istanbul'),now=NOW)
        self.assertIn('تور تهران به استانبول ·',bundle.product.title)
        self.assertNotIn('(ترکیه)',bundle.product.title)
        self.assertEqual(bundle.product.destination_stops[0].name,'استانبول')
        self.assertEqual(bundle.sources[0].raw_payload['search']['destination_name'],'استانبول')
        self.assertEqual(bundle.sources[0].raw_payload['search']['source_destination_name'],'استانبول (ترکیه)')
        self.assertNotIn('personPrice',bundle.offers[0].price_lines[0].original_label)

    def test_explicit_guaranteed_package_price_can_be_exact(self):
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        context=bind_package_route(package_context(payload['chunk'],payload['result']),
            'iran-isfahan','iran-kish_island','اصفهان','کیش')
        record=package_record(context,context['items'][0]);record['price_guaranteed']=True
        bundle=normalize(observation(record,'package:guaranteed',
            'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)
        self.assertEqual(bundle.offers[0].price_kind,'exact')
        self.assertIn('قیمت قطعی هر نفر',bundle.offers[0].price_lines[0].original_label)

    def test_package_dates_group_by_route_hotel_and_stay_for_one_search_result(self):
        from travel_crawlers.search_projection import projection_entries
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        context=bind_package_route(package_context(payload['chunk'],payload['result']),
            'iran-isfahan','iran-kish_island','اصفهان','کیش')
        first=package_record(context,context['items'][0])
        second=json.loads(json.dumps(first));second['search']['start']='2026-11-05';second['search']['end']='2026-11-09'
        second['person_price']='300000000';second['total_price']='600000000'
        self.assertEqual(package_group_key(first),package_group_key(second))
        other_stay=json.loads(json.dumps(first));other_stay['search']['end']='2026-10-27';other_stay['search']['nights']=5
        self.assertNotEqual(package_group_key(first),package_group_key(other_stay))
        grouped=merge_package_bundles([
            normalize(observation(first,'package:kish:first','https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW),
            normalize(observation(second,'package:kish:second','https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)])
        self.assertEqual((len(grouped.departures),len(grouped.offers),len(grouped.sources)),(2,2,2))
        self.assertEqual(len(grouped.hotels),1)
        enabled=replace(registry.AGENCIES['alibaba'],tours_enabled=True)
        with patch.dict(registry.AGENCIES,{'alibaba':enabled},clear=True):
            entries=projection_entries(grouped)
        self.assertEqual(len(entries),2)
        facts=[entry[1] for entry in entries]
        self.assertEqual(grouped.product.extra_attributes['card_family_id'],'alibaba:package-family:iran-isfahan:iran-kish_island:4')
        self.assertEqual(grouped.product.extra_attributes['card_family_axes'],['date','hotel','price'])
        self.assertEqual({fact['date']['start'] for fact in facts},{'2026-10-22','2026-11-05'})
        self.assertEqual({fact['price']['per_person_irr'] for fact in facts},{'277647000','300000000'})

    def test_detail_price_summary_uses_no_literal_separator(self):
        source=(Path(__file__).parents[1]/'telegram_web/assets/unified-tours.js').read_text()
        self.assertNotIn("priceSummary.append(el('span','·')",source)

    def test_long_detail_choice_lists_are_sorted_and_collapsed(self):
        source=(Path(__file__).parents[1]/'telegram_web/assets/unified-tours.js').read_text()
        self.assertIn("choices.sort((a,b)=>(a.date?.start||'9999-99-99').localeCompare",source)
        self.assertIn("const initial=6,hidden=[]",source)
        self.assertIn("'aria-expanded','false'",source)
        self.assertIn('detail-offer-more',source)

    def test_past_group_departure_is_not_current(self):
        document=json.loads((FIXTURES/'group-russia.json').read_text())
        dates=document['data'][0]['attributes']['group_tour_dates']['data']
        for row in dates:row['attributes']['start']='2025-01-01';row['attributes']['end']='2025-01-08'
        bundle=normalize(observation(group_record(document),'group:2102',
            'https://www.alibaba.ir/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'),now=NOW)
        self.assertFalse(bundle.product.currently_offered)
        self.assertIn('no_future_fixed_departure',bundle.product.extra_attributes['qualification'])
        self.assertTrue(all(x.extra_attributes['qualification']==['past_departure'] for x in bundle.departures))

    def test_zero_capacity_group_is_retained_but_not_current(self):
        document=json.loads((FIXTURES/'group-russia.json').read_text())
        document['data'][0]['attributes']['capacity']=0
        bundle=normalize(observation(group_record(document),'group:2102',
            'https://www.alibaba.ir/gtour/days-tours/europe/pdp/gti01-russia-nornorthernlight'),now=NOW)
        self.assertFalse(bundle.product.currently_offered)
        self.assertIn('no_enabled_booking_choice',bundle.product.extra_attributes['qualification'])
        self.assertIn('sold_out_all_future_departures',bundle.product.extra_attributes['qualification'])
        self.assertTrue(all('sold_out_zero_capacity' in x.extra_attributes['qualification'] for x in bundle.departures))
        self.assertTrue(all(offer.booking_url is None for offer in bundle.offers))

    def test_source_result_cache_expiry_does_not_expire_indicative_offer(self):
        payload=json.loads((FIXTURES/'package-kish.json').read_text())
        payload['result']['result']['resultExpiration']='2026-10-17T16:00:00+00:00'
        context=package_context(payload['chunk'],payload['result'])
        bundle=normalize(observation(package_record(context,context['items'][0]),'package:kish',
            'https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'),now=NOW)
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual(bundle.offers[0].availability_status,'available')
        self.assertEqual(bundle.offers[0].price_kind,'indicative')
        self.assertIsNone(bundle.offers[0].valid_until)
        self.assertEqual(bundle.offers[0].price_observed_at,'2026-10-17T17:30:00+00:00')
        self.assertEqual(bundle.sources[0].raw_payload['search']['expiration'],'2026-10-17T16:00:00+00:00')

    def test_scheduled_date_shards_cover_all_routes_and_dates_in_four_runs(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/'archive.sqlite3';seen=[]
                days=[NOW.date().fromordinal(NOW.date().toordinal()+offset) for offset in range(4)]
                entries=[{'checkin':day.isoformat(),'checkout':day.fromordinal(day.toordinal()+4).isoformat(),
                    'accommodationNights':4,'personPrice':1,'hasAnyAvailableItem':True,
                    'qualification':[],'search_candidate':True} for day in days]
                warm=AlibabaCrawler(db=path,now=NOW)
                try:
                    for seed in PACKAGE_SEEDS:
                        key=seed[0]+':'+seed[1];warm._store().add('package_timetable',key)
                        warm._store().finish('package_timetable',key,
                            {'state':'complete','source_nights':[4],'entries':entries},NOW.isoformat())
                finally:await warm.aclose()
                for expected_cursor in range(4):
                    crawler=AlibabaCrawler(db=path,now=NOW)
                    async def result(_store,seed,start=None,*_args):
                        seen.append((seed[0],seed[1],start));return 'complete',{}
                    async def timetable(_store,_seed,_default):return entries
                    crawler._package_result=result;crawler._timetable=timetable
                    try:
                        await crawler._packages(crawler._store(),set())
                        self.assertEqual(crawler.package_date_shard['cursor'],expected_cursor)
                        self.assertTrue(crawler.package_date_shard['advanced'])
                    finally:await crawler.aclose()
                self.assertEqual(PACKAGE_DATE_SHARDS,4)
                self.assertEqual(PACKAGE_HORIZON_DAYS,31)
                self.assertEqual(len(seen),len(PACKAGE_SEEDS)*4)
                self.assertEqual(len(set(seen)),len(PACKAGE_SEEDS)*4)
        asyncio.run(run())

    def test_scheduled_date_shard_staggers_fresh_timetable_refreshes(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW);refreshed=[]
                day=next(NOW.date().fromordinal(NOW.date().toordinal()+offset) for offset in range(4)
                    if NOW.date().fromordinal(NOW.date().toordinal()+offset).toordinal()%4==0)
                entries=[{'checkin':day.isoformat(),'checkout':day.fromordinal(day.toordinal()+4).isoformat(),
                    'accommodationNights':4,'personPrice':1,'hasAnyAvailableItem':True,'qualification':[]}]
                for seed in PACKAGE_SEEDS:
                    key=seed[0]+':'+seed[1];crawler._store().add('package_timetable',key)
                    crawler._store().finish('package_timetable',key,
                        {'state':'complete','entries':entries},NOW.isoformat())
                async def timetable(_store,seed,_default):refreshed.append(seed[:2]);return entries
                async def result(*_args,**_kwargs):return 'complete',{}
                crawler._timetable=timetable;crawler._package_result=result
                try:
                    await crawler._packages(crawler._store(),set())
                    self.assertEqual(refreshed,[seed[:2] for index,seed in enumerate(PACKAGE_SEEDS) if index%4==0])
                    self.assertEqual(crawler.package_route_counts['timetable_cached'],9)
                    self.assertEqual(crawler.package_route_counts['timetable_refreshed'],3)
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_full_results_require_positive_timetable_inventory(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW);calls=[]
                async def result(_store,seed,start=None,end=None,rooms='2'):
                    calls.append(start)
                    return 'complete',{'context':{'start':start or '2026-10-22'}}
                async def timetable(_store,_seed,_default):return [
                    {'checkin':'2026-10-18','checkout':'2026-10-22','isSearchable':True,
                     'hasAnyAvailableItem':False,'qualification':['timetable_inventory_not_positive']},
                    {'checkin':'2026-10-19','checkout':'2026-10-23','accommodationNights':4,
                     'personPrice':1,'isSearchable':False,'hasAnyAvailableItem':True,'qualification':[]}]
                crawler._package_result=result;crawler._timetable=timetable
                try:
                    await crawler._packages(crawler._store(),{next(iter(PACKAGE_ROUTES))})
                    self.assertEqual(calls,['2026-10-19'])
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_timetable_rejects_zero_night_and_zero_price_placeholders(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW);urls=[]
                async def source(url):
                    urls.append(url)
                    if 'plp-chunksearch' in url:
                        return {'result':{'availableSearch':{'origin':'iran-tehran',
                            'destination':'turkey-antaliya','from':'2026-10-22','to':'2026-10-26',
                            'rooms':'2','hasResult':True,
                            'availableSearchDetail':{'nights':4}}}},url
                    if 'calender-events' in url:
                        return {'result':{'availableCalendars':[]}},url
                    return {'result':{'timeTableCalendarMinPriceItems':[
                        {'checkin':'2026-10-22','checkout':'2026-10-26','accommodationNights':0,
                         'personPrice':0,'isSearchable':False,'hasAnyAvailableItem':True},
                        {'checkin':'2026-10-23','checkout':'2026-10-27','accommodationNights':4,
                         'personPrice':10,'isSearchable':False,'hasAnyAvailableItem':True}]}},url
                crawler._json=source
                try:
                    rows=await crawler._timetable(crawler._store(),PACKAGE_SEEDS[0],None)
                    invalid=next(x for x in rows if str(x['checkin']).startswith('2026-10-22'))
                    valid=next(x for x in rows if str(x['checkin']).startswith('2026-10-23'))
                    self.assertEqual(invalid['qualification'],['timetable_stay_invalid','timetable_price_missing'])
                    self.assertEqual(valid['qualification'],[])
                    self.assertTrue(all(not url.endswith('/0') for url in urls))
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_route_scope_and_timetable_keep_distinct_source_nights(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW);urls=[]
                async def source(url):
                    urls.append(url)
                    if 'plp-chunksearch' in url:
                        return {'result':{'availableSearch':{'origin':'iran-tehran',
                            'destination':'turkey-antaliya','from':'2026-10-20','to':'2026-10-26',
                            'rooms':'2','hasResult':True,
                            'availableSearchDetail':{'nights':6}}}},url
                    if 'calender-events' in url:
                        return {'result':{'availableCalendars':[
                            {'from':'2026-10-20','to':'2026-10-25','title':'۵ شب'},
                            {'from':'2026-10-20','to':'2026-10-27','title':'۷ شب'}]}},url
                    nights=(date.fromisoformat(url.rsplit('/',1)[1])-date.fromisoformat(url.rsplit('/',2)[1])).days
                    return {'result':{'timeTableCalendarMinPriceItems':[
                        {'checkin':'2026-10-20','checkout':date(2026,10,20).fromordinal(
                            date(2026,10,20).toordinal()+nights).isoformat(),
                         'accommodationNights':nights,'personPrice':0 if nights==7 else 100+nights,
                         'isSearchable':False,'hasAnyAvailableItem':nights!=7}]}},url
                crawler._json=source
                try:
                    rows=await crawler._timetable(crawler._store(),PACKAGE_SEEDS[0],None)
                    candidates={(str(row['checkin'])[:10],int(row['accommodationNights']))
                        for row in rows if row['search_candidate']}
                    self.assertEqual(candidates,{('2026-10-20',5),('2026-10-20',6),('2026-10-20',7)})
                    payload=crawler._store().frontier('package_timetable',
                        'iran-tehran:turkey-antaliya')['payload']
                    self.assertEqual(payload['source_nights'],[5,6,7])
                    seven=next(row for row in rows if row['accommodationNights']==7)
                    self.assertTrue(seven['search_candidate'])
                    self.assertIn('timetable_inventory_not_positive',seven['qualification'])
                    timetable_urls=[url for url in urls if '/timetable/' in url]
                    self.assertEqual(len(timetable_urls),9)
                    self.assertTrue(all(not url.endswith('/0') for url in timetable_urls))
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_date_night_pairs_are_distributed_once_across_four_shards(self):
        pairs=[('2026-10-20',3),('2026-10-20',4),('2026-10-20',5),('2026-10-20',6),
            ('2026-10-21',3),('2026-10-21',7)]
        assignments=[package_pair_shard(day,nights) for day,nights in pairs]
        self.assertTrue(all(0<=value<PACKAGE_DATE_SHARDS for value in assignments))
        self.assertEqual(len(assignments),len(pairs))
        self.assertEqual(sum(assignments.count(shard) for shard in range(PACKAGE_DATE_SHARDS)),len(pairs))

    def test_recent_completed_or_empty_window_is_resumable_without_refetch(self):
        with tempfile.TemporaryDirectory() as directory:
            crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW);seed=PACKAGE_SEEDS[0]
            row={'checkin':'2026-10-20','checkout':'2026-10-26','accommodationNights':6}
            key='iran-tehran:turkey-antaliya:2026-10-20:2026-10-26:2'
            try:
                crawler._store().add('package_window',key)
                crawler._store().finish('package_window',key,{'state':'empty'},NOW.isoformat())
                self.assertTrue(crawler._recent_window_done(crawler._store(),seed,row))
                crawler._store().finish('package_window',key,{'state':'failed'},NOW.isoformat(),'source_failed')
                self.assertFalse(crawler._recent_window_done(crawler._store(),seed,row))
            finally:asyncio.run(crawler.aclose())

    def test_globally_interrupted_scheduled_shard_does_not_advance(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                async def failed(*_args):return 'failed',None
                async def no_timetable(*_args):return None
                crawler._package_result=failed;crawler._timetable=no_timetable;crawler.client.exhausted=lambda:True
                try:
                    await crawler._packages(crawler._store(),set())
                    self.assertFalse(crawler.package_date_shard['advanced'])
                    self.assertIsNone(crawler._store().frontier('package_date_shard','scheduled'))
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_fully_attempted_shard_advances_past_individual_route_failures(self):
        async def run():
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                async def failed(*_args):return 'failed',None
                async def no_timetable(*_args):return None
                crawler._package_result=failed;crawler._timetable=no_timetable
                try:
                    await crawler._packages(crawler._store(),set())
                    self.assertTrue(crawler.package_date_shard['advanced'])
                    self.assertEqual(crawler._store().frontier('package_date_shard','scheduled')['payload']['cursor'],1)
                finally:await crawler.aclose()
        asyncio.run(run())

    def test_transport_rejects_private_or_unbounded_requests(self):
        self.assertTrue(public_url('https://www.alibaba.ir/api/group-tours'))
        self.assertFalse(public_url('http://www.alibaba.ir/api/group-tours'))
        self.assertFalse(public_url('https://example.com/api/group-tours'))
        with self.assertRaisesRegex(ValueError,'invalid_alibaba_transport_bounds'):
            Client(delay=.1)
        with self.assertRaisesRegex(ValueError,'invalid_alibaba_transport_bounds'):
            Client(max_bytes=1024,max_total_bytes=512)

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
                crawler._store().add('package_window','fixture-window')
                crawler._store().finish('package_window','fixture-window',
                    {'state':'complete','from':'2026-10-20','unit_ids':['package:test']},'2026-10-17T17:30:00+00:00')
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

    def test_only_latest_fresh_window_membership_is_discovered(self):
        async def run():
            payload=json.loads((FIXTURES/'package-kish.json').read_text())
            context=package_context(payload['chunk'],payload['result'])
            first=package_record(context,context['items'][0])
            stale=json.loads(json.dumps(first));stale['source_id']='historical-hotel'
            stale['hotel']['id']='historical-hotel';stale['hotel']['name']='Historical only'
            with tempfile.TemporaryDirectory() as directory:
                crawler=AlibabaCrawler(db=Path(directory)/'archive.sqlite3',now=NOW)
                store=crawler._store();url='https://www.alibaba.ir/tour/iran-isfahan/iran-kish_island'
                store.save('package:current','package',url,first,'2026-10-17T17:30:00+00:00')
                store.save('package:historical','package',url,stale,'2026-10-17T17:00:00+00:00')
                outside=json.loads(json.dumps(first));outside['source_id']='outside-horizon'
                outside['hotel']['id']='outside-horizon';store.save('package:outside','package',url,outside,'2026-10-17T17:00:00+00:00')
                old=json.loads(json.dumps(first));old['source_id']='stale-window'
                old['hotel']['id']='stale-window';store.save('package:stale','package',url,old,'2026-10-16T17:00:00+00:00')
                store.add('package_window','latest',url)
                store.finish('package_window','latest',
                    {'state':'complete','from':'2026-10-20','unit_ids':['package:current']},'2026-10-17T17:30:00+00:00')
                store.add('package_window','outside',url);store.finish('package_window','outside',
                    {'state':'complete','from':'2026-12-01','unit_ids':['package:outside']},'2026-10-17T17:00:00+00:00')
                store.add('package_window','stale',url);store.finish('package_window','stale',
                    {'state':'complete','from':'2026-10-20','unit_ids':['package:stale']},'2026-10-16T17:00:00+00:00')
                try:
                    found=[row async for row in crawler.discover_tours(CrawlScope(archive_only=True))]
                    self.assertEqual(len(found),1)
                    self.assertEqual(crawler.package_group_rows[found[0].source_key],['package:current'])
                finally:await crawler.aclose()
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

    def test_rotating_partial_with_no_item_failures_is_healthy(self):
        final=type('Event',(),{'failed':0})()
        self.assertEqual(exit_code(final),0)

    def test_source_item_failure_remains_nonzero(self):
        final=type('Event',(),{'failed':1})()
        self.assertEqual(exit_code(final),2)


if __name__=='__main__':unittest.main()
