"""V2 offer ownership, conservative facts, stable paging and route contracts."""
import asyncio
import copy
import json
import tempfile
import time
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
from aiohttp.test_utils import TestClient,TestServer
from telegram_app import create_app
from tests.test_telegram_app import TOKEN,signed
from tests.test_telegram_tours import tour
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import Location,Duration,DateSpec,MoneyComponent,PriceLine
from travel_crawlers.search_projection import rebuild,rebuild_materialized,price_fact,offer_fact
from travel_crawlers.search_v2 import UnifiedTours,SearchFilters,DetailFilters,OptionFilters,CatalogChanged,SearchBusy
from travel_crawlers.core import places


def item(key,agency='tahagasht',amount='10000000',city='تهران'):
    b=tour(key,amount,currency='IRR')
    b.product.listing_checked_at=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()
    if agency!='tahagasht':
        from travel_crawlers.domain import NormalizedTourBundle
        raw=b.model_dump(mode='json')
        raw=json.loads(json.dumps(raw).replace('tahagasht',agency))
        b=NormalizedTourBundle.model_validate(raw)
    b.product.origin_options=[Location(name=city,city=city)]
    b.product.destination_stops=[Location(name='دبی',country_code='AE',city='Dubai')]
    b.product.route_order_known=True
    b.offers[0].origin=Location(city=city,name=city)
    b.offers[0].availability_status='available'
    return b


class SearchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'c.db'
        self.catalog=TourCatalog(self.path);self.clock=time.time()
        self.service=UnifiedTours(self.path,clock=lambda:self.clock)
        self.a=item('a');self.b=item('b','dalahoo',amount='20000000')
        self.catalog.save_bundle(self.a);self.catalog.save_bundle(self.b)

    async def asyncTearDown(self):
        self.catalog.close();self.tmp.cleanup()

    async def search(self,**kwargs):return await self.service.search(SearchFilters(**kwargs))

    async def test_agencies_eligibility_and_v1(self):
        other=item('retired','hipersia');self.catalog.save_bundle(other)
        self.assertEqual((await self.search())['agency_counts'],{'tahagasht':1,'dalahoo':1})
        from travel_crawlers.miniapp import MiniAppTours,BrowseFilters
        self.assertEqual((await MiniAppTours(self.path).search(BrowseFilters()))['total'],1)
        stale=self.b.model_copy(deep=True);stale.product.listing_checked_at=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat()
        self.catalog.save_bundle(stale)
        self.assertEqual((await self.search())['total'],1)
        self.assertIsNone(await self.service.detail(stale.product.id,DetailFilters()))
        self.assertIn('stale',[w['code'] for w in (await self.search())['warnings']])

    async def test_contradiction_unknown_strict_and_rank(self):
        self.b.hotels[0].star_rating=None;self.catalog.save_bundle(self.b)
        result=await self.search(stars_min=5)
        self.assertEqual(result['total'],2);self.assertEqual(result['results'][0]['offer_id'],self.a.offers[0].id)
        self.assertEqual(result['results'][1]['match']['unknown'],['stars'])
        self.assertEqual((await self.search(stars_min=5,match_mode='strict'))['total'],1)
        self.a.hotels[0].star_rating=3;self.catalog.save_bundle(self.a)
        self.assertEqual((await self.search(stars_min=5))['total'],1)
        self.assertEqual((await self.search(stars_min=5,match_mode='strict'))['total'],0)

    async def test_owned_origins_never_mix_prices_dates_or_modes(self):
        b=self.a.model_copy(deep=True);b.product.origin_options.append(Location(city='تبریز',name='تبریز'))
        o=b.offers[0].model_copy(deep=True);o.id+=':tabriz';o.origin=Location(city='تبریز',name='تبریز')
        for line in o.price_lines:
            line.id+=':tabriz';line.offer_id=o.id
            for p in line.components:p.id+=':tabriz';p.amount_decimal='1000000'
        b.offers.append(o);self.catalog.save_bundle(b)
        result=await self.search(origin_city_id='place:thr',price_max_irr='5000000',match_mode='strict')
        self.assertEqual(result['total'],0)
        result=await self.search(origin_city_id='place:tbz',match_mode='strict')
        self.assertEqual(result['total'],1);self.assertEqual(result['results'][0]['price']['per_person_irr'],'1000000')
        detail=await self.service.detail(b.product.id,DetailFilters(origin_city_id='place:tbz'))
        self.assertEqual([r['offer_id'] for r in detail['offers']],[o.id])
        self.assertEqual(detail['product']['origin_options'][0]['city'],'تبریز')

    async def test_family_filters_one_offer_and_detail_narrows_date_hotel_price(self):
        first=self.a
        second=item('family-second')
        for bundle,title in ((first,'تور تهران به دبی · ۴ شب'),(second,'تور تهران به دبی · ۴ شب')):
            bundle.product.extra_attributes.update(card_family_id='family:thr:dxb:4',card_family_title=title,
                card_family_axes=['date','hotel','price'])
        first.departures[0].start.iso_date='2099-01-01';first.hotels[0].name='هتل پنج';first.hotels[0].star_rating=5
        second.departures[0].start.iso_date='2099-01-02';second.hotels[0].name='هتل سه';second.hotels[0].star_rating=3
        second.offers[0].price_lines[0].components[0].amount_decimal='20000000'
        self.catalog.save_bundle(first);self.catalog.save_bundle(second)
        result=await self.search(agency_ids=['tahagasht'])
        self.assertEqual(result['total'],1)
        self.assertEqual(result['results'][0]['option_summary']['product_count'],2)
        self.assertEqual(result['results'][0]['option_summary']['date_count'],2)
        self.assertEqual(result['results'][0]['price']['kind'],'from')
        narrowed=await self.search(agency_ids=['tahagasht'],date_from='2099-01-02',date_to='2099-01-02',match_mode='strict')
        self.assertEqual(narrowed['results'][0]['option_summary']['option_count'],2)
        self.assertEqual(narrowed['results'][0]['option_summary']['matched_option_count'],1)
        self.assertEqual((await self.search(agency_ids=['tahagasht'],date_from='2099-01-02',date_to='2099-01-02',stars_min=5,match_mode='strict'))['total'],0)
        detail=await self.service.detail(first.product.id,DetailFilters(offer_id=first.offers[0].id,option_date='2099-01-02'))
        self.assertEqual([d['start'] for d in detail['option_dates']],['2099-01-01','2099-01-02'])
        self.assertEqual(detail['option_dates'][0]['start_jalali']['month_name'],'دی')
        self.assertEqual(detail['family_option_total'],1)
        self.assertEqual(detail['family_options'][0]['tour_id'],second.product.id)
        self.assertEqual(detail['family_options'][0]['hotel']['name_fa'],'هتل سه')
        self.assertEqual(detail['family_options'][0]['price']['per_person_irr'],'20000000')
        options=await self.service.options(first.product.id,OptionFilters(offer_id=first.offers[0].id,
            agency_ids=['tahagasht'],option_date='2099-01-02'))
        self.assertEqual([d['start'] for d in options['dates']],['2099-01-01','2099-01-02'])
        self.assertEqual([d['price']['per_person_irr'] for d in options['dates']],['10000000','20000000'])
        self.assertTrue(all(d['price']['kind']=='exact' for d in options['dates']))
        self.assertEqual(options['total'],1)
        self.assertEqual(options['accommodations'][0]['name_fa'],'هتل سه')
        key=options['accommodations'][0]['key']
        reverse=await self.service.options(first.product.id,OptionFilters(offer_id=first.offers[0].id,
            agency_ids=['tahagasht'],direction='hotel_first',accommodation_key=key))
        self.assertEqual([d['start'] for d in reverse['dates']],['2099-01-02'])
        paged=await self.service.options(first.product.id,OptionFilters(offer_id=first.offers[0].id,
            agency_ids=['tahagasht'],direction='hotel_first',limit=1))
        self.assertEqual((len(paged['accommodations']),paged['total']),(1,2))
        self.assertIsNotNone(paged['next_cursor'])
        page2=await self.service.options(first.product.id,OptionFilters(offer_id=first.offers[0].id,
            agency_ids=['tahagasht'],direction='hotel_first',limit=1,option_cursor=paged['next_cursor']))
        self.assertNotEqual(paged['accommodations'][0]['key'],page2['accommodations'][0]['key'])
        with self.assertRaises(ValueError):
            await self.service.options(first.product.id,OptionFilters(offer_id=first.offers[0].id,
                agency_ids=['tahagasht'],direction='hotel_first',option_sort='name',limit=1,
                option_cursor=paged['next_cursor']))
        with self.catalog.db:rebuild_materialized(self.catalog.db,self.clock)
        fast=UnifiedTours(self.path,clock=lambda:self.clock)
        fast_result=await fast.search(SearchFilters(agency_ids=['tahagasht']))
        self.assertEqual(fast_result['results'][0]['option_summary']['date_count'],2)
        self.assertEqual(fast_result['facets'],result['facets'])
        fast_options=await fast.options(first.product.id,OptionFilters(offer_id=first.offers[0].id,
            agency_ids=['tahagasht'],direction='hotel_first',limit=1))
        self.assertEqual((len(fast_options['accommodations']),fast_options['total']),(1,2))
        self.assertTrue(all(d['price']['per_person_irr'] in {'10000000','20000000'} for d in fast_options['dates']))
        plan=' '.join(row[3] for row in self.catalog.db.execute('''EXPLAIN QUERY PLAN
            SELECT * FROM offer_search_option_axes WHERE agency_id=? AND family_id=? AND start_scope=?
            ORDER BY price_sort LIMIT 20''',('tahagasht','family:thr:dxb:4','')))
        self.assertIn('offer_option_axis_page',plan)
        first.product.summary='نسخهٔ تازه';self.catalog.save_bundle(first)
        with self.assertRaises(CatalogChanged):
            await self.service.options(first.product.id,OptionFilters(offer_id=first.offers[0].id,
                agency_ids=['tahagasht'],direction='hotel_first',limit=1,option_cursor=paged['next_cursor']))
        self.assertLess(options['payload_bytes'],256*1024)

    async def test_projection_title_uses_integer_nights(self):
        bundle=self.a.model_copy(deep=True)
        bundle.product.title='تور استانبول از تهران · 4.0 شب'
        bundle.product.duration.nights=4.0
        fact,_,_,_=offer_fact(bundle,bundle.offers[0])
        self.assertEqual(fact['duration']['nights'],4)
        self.assertEqual(fact['title'],'تور استانبول از تهران — 4 شب')
        bundle.product.title='تور استانبول از تهران · ۴۰ شب'
        fact,_,_,_=offer_fact(bundle,bundle.offers[0])
        self.assertEqual(fact['title'],'تور استانبول از تهران — 4 شب')

    async def test_flight_delta_is_not_a_package_card_price(self):
        bundle=self.a.model_copy(deep=True)
        offer=bundle.offers[0]
        offer.extra_attributes['flight_option_kind']='cached_alternative'
        fact,_,_,_=offer_fact(bundle,offer)
        self.assertFalse(fact['package_price_eligible'])
        self.assertIsNotNone(fact['price']['per_person_irr'])

    async def test_family_min_price_ignores_flight_delta_offer(self):
        regular=self.a.model_copy(deep=True)
        regular.product.extra_attributes.update(card_family_id='family:package',card_family_title='تور استانبول · ۴ شب')
        alternative=regular.offers[0].model_copy(deep=True)
        alternative.id='alternative-offer'
        alternative.extra_attributes['flight_option_kind']='cached_alternative'
        for line in alternative.price_lines:
            line.id=alternative.id+':line'
            line.offer_id=alternative.id
            for component in line.components:
                component.id=alternative.id+':component:'+component.currency_code
        alternative.price_lines[0].components[0].amount_decimal='561000'
        regular.offers.append(alternative)
        self.catalog.save_bundle(regular)
        result=await self.search(agency_ids=['tahagasht'])
        card=next(row for row in result['results'] if row['family_id']=='family:package')
        self.assertEqual(card['price']['per_person_irr'],'10000000')

    async def test_projection_title_reconciles_parenthetical_source_duration(self):
        bundle=self.a.model_copy(deep=True)
        bundle.product.title='تور ویتنام؛ سایگون، دانانگ، هانوی (۸ روزه)'
        bundle.departures[0].duration.nights=10
        bundle.departures[0].duration.days=11
        fact,_,_,_=offer_fact(bundle,bundle.offers[0])
        self.assertEqual(fact['title'],'تور ویتنام؛ سایگون، دانانگ، هانوی — 10 شب')

    async def test_options_expose_owned_party_price_relationships(self):
        bundle=self.a.model_copy(deep=True);base=bundle.offers[0]
        specs=[
            ('adult','بزرگسال در اتاق دوتخته',12,70,'unknown',2,'1290000000','1490'),
            ('adult2','بزرگسال در اتاق سینگل',12,70,'unknown',1,'1290000000','2190'),
            ('child','کودک با تخت',6,12,'with_bed',None,'1290000000','1190'),
            ('child2','کودک بدون تخت',2,6,'without_bed',None,'1290000000','890'),
            ('infant','نوزاد',0,2,'unknown',None,'0','590')]
        offers=[]
        for position,(key,label,age_min,age_max,bed,occupancy,rial,dollar) in enumerate(specs,1):
            offer=base.model_copy(deep=True);offer.id=base.id if position==1 else base.id+':'+key;offer.capacity=25
            line=offer.price_lines[0]
            if position!=1:line.id=offer.id+':line';line.offer_id=offer.id
            line.original_label=label
            line.traveler_category='adult' if key.startswith('adult') else 'child' if key.startswith('child') else 'infant'
            line.age_min=age_min;line.age_max=age_max;line.bed_requirement=bed;line.room_occupancy=occupancy
            line.quantity_constraints={'source_position':position}
            if position!=1:line.components[0].id=line.id+':irr'
            line.components[0].amount_decimal=rial
            usd=line.components[0].model_copy(deep=True);usd.id=line.id+':usd';usd.amount_decimal=dollar;usd.currency_code='USD'
            line.components.append(usd);offers.append(offer)
        bundle.offers=offers;self.catalog.save_bundle(bundle)
        result=await self.search(agency_ids=['tahagasht']);selected=result['results'][0]
        options=await self.service.options(bundle.product.id,OptionFilters(offer_id=selected['offer_id'],
            agency_ids=['tahagasht'],option_date='2099-01-01'))
        pricing=options['party_pricing']
        self.assertTrue(pricing['supported']);self.assertEqual(pricing['capacity'],25)
        self.assertEqual([line['traveler_category'] for line in pricing['lines']],
            ['adult','adult','child','child','infant'])
        self.assertEqual(pricing['lines'][2]['bed_requirement'],'with_bed')
        self.assertEqual(pricing['lines'][1]['room_occupancy'],1)
        self.assertLess(options['payload_bytes'],256*1024)

    async def test_options_do_not_extrapolate_fixed_party_price(self):
        self.a.offers[0].price_lines[0].quantity_constraints={'fixed_count':2}
        self.catalog.save_bundle(self.a)
        result=await self.search(agency_ids=['tahagasht']);selected=result['results'][0]
        options=await self.service.options(self.a.product.id,OptionFilters(offer_id=selected['offer_id'],
            agency_ids=['tahagasht'],option_date='2099-01-01'))
        self.assertFalse(options['party_pricing']['supported'])
        self.assertEqual((options['party_pricing']['reason'],options['party_pricing']['fixed_count']),('fixed_party',2))

    async def test_originless_single_and_multiple_fallback(self):
        self.a.offers[0].origin=None;self.catalog.save_bundle(self.a)
        self.assertEqual((await self.search(origin_city_id='place:thr',match_mode='strict'))['total'],2)
        self.a.product.origin_options.append(Location(city='تبریز',name='تبریز'));self.catalog.save_bundle(self.a)
        result=await self.search(origin_city_id='place:thr')
        found=next(r for r in result['results'] if r['tour_id']==self.a.product.id)
        self.assertEqual(found['route']['origin']['city']['id'],'place:thr')
        self.assertEqual(found['route']['origin']['ownership'],'product_fallback')
        self.assertEqual(found['match']['matched'],['origin_city'])
        self.assertEqual(len(found['route']['origin_alternatives']),1)
        self.assertEqual((await self.search(origin_city_id='place:thr',match_mode='strict'))['total'],2)

    async def test_date_on_request_window_and_jalali(self):
        d=self.a.departures[0];d.schedule_type='user_selected';d.start=None;self.catalog.save_bundle(self.a)
        result=await self.search(date_from='2099-01-01',date_to='2099-01-01')
        f=next(r for r in result['results'] if r['tour_id']==self.a.product.id)
        self.assertEqual(f['date']['kind'],'on_request');self.assertIn('date',f['match']['unknown'])
        self.assertEqual((await self.search(date_from='2099-01-01',include_on_request_dates=False))['total'],1)
        self.assertEqual((await self.search(date_from='2099-01-01',match_mode='strict'))['total'],1)
        self.assertEqual((await self.search(date_from='2099-01-02',include_on_request_dates=False))['total'],0)
        d=self.b.departures[0];d.schedule_type='window';d.start_window=[DateSpec(iso_date='2099-01-01',precision='day',year_known=True),DateSpec(iso_date='2099-01-10',precision='day',year_known=True)]
        self.catalog.save_bundle(self.b)
        r=await self.search(agency_ids=['dalahoo'],date_from='2099-01-05',date_to='2099-01-06',match_mode='strict')
        self.assertEqual(r['total'],1);self.assertEqual(r['results'][0]['date']['end'],'2099-01-10')
        self.assertIsNotNone(r['results'][0]['date']['start_jalali']['month_name'])

    async def test_price_decimal_foreign_missing_and_zero(self):
        self.a.offers[0].price_lines[0].components[0].amount_decimal='0';self.catalog.save_bundle(self.a)
        self.b.offers[0].price_lines[0].components[0].currency_code='USD';self.catalog.save_bundle(self.b)
        r=await self.search(price_max_irr='0',sort='price_desc')
        self.assertEqual(r['total'],2);self.assertEqual(r['results'][0]['price']['per_person_irr'],'0')
        self.assertEqual(r['results'][1]['match']['unknown'],['price'])
        self.assertEqual(r['results'][1]['price']['original']['currency'],'USD')
        self.assertEqual((await self.search(price_max_irr='0',match_mode='strict'))['total'],1)
        for b,amount in [(self.a,'0.00000000000000001'),(self.b,'0.00000000000000002')]:
            p=b.offers[0].price_lines[0].components[0];p.currency_code='IRR';p.amount_decimal=amount;self.catalog.save_bundle(b)
        r=await self.search(price_max_irr='0.00000000000000001',match_mode='strict')
        self.assertEqual(r['total'],1)
        self.assertEqual((await self.search(sort='price_desc'))['results'][0]['tour_id'],self.b.product.id)

    async def test_contextual_facets_and_places(self):
        self.b.hotels[0].star_rating=3;self.catalog.save_bundle(self.b)
        r=await self.search(stars_min=5,origin_city_id='place:thr',match_mode='strict')
        self.assertEqual(r['total'],1)
        self.assertTrue({'3.0','5.0'}.issubset({v['id'] for v in r['facets']['stars']}))
        self.assertEqual((await self.service.places('Dubai'))['items'][0]['id'],'place:dxb')
        self.assertEqual((await self.service.places('امارات'))['items'][0]['count'],2)
        self.assertEqual((await self.service.places('Tabriz'))['items'],[])
        self.assertEqual((await self.service.places('Tabriz',include_empty=True))['items'][0]['count'],0)

    async def test_cursor_stable_request_bound_and_version_changed(self):
        first=await self.search(limit=1);second=await self.search(limit=1,cursor=first['next_cursor'])
        self.assertNotEqual(first['results'][0]['result_id'],second['results'][0]['result_id']);self.assertIsNone(second['next_cursor'])
        with self.assertRaises(ValueError):await self.search(limit=1,cursor=first['next_cursor'],query='changed')
        self.catalog.save_bundle(self.a)
        with self.assertRaises(CatalogChanged):await self.search(limit=1,cursor=first['next_cursor'])
        first=await self.search(limit=1);self.clock+=86401
        with self.assertRaises(CatalogChanged):await self.search(limit=1,cursor=first['next_cursor'])
        self.assertEqual((await self.search())['total'],0)

    async def test_multiple_departures_elapsed_and_detail_preselection(self):
        d=self.a.departures[0].model_copy(deep=True);d.id+=':second';d.start.iso_date='2099-01-03';self.a.departures.append(d);self.a.offers[0].departure_ids.append(d.id)
        self.catalog.save_bundle(self.a)
        detail=await self.service.detail(self.a.product.id,DetailFilters(offer_id=self.a.offers[0].id))
        self.assertEqual(len(detail['departures']),2);self.assertEqual(len(detail['offers'][0]['dates']),2)
        with self.assertRaises(ValueError):await self.service.detail(self.a.product.id,DetailFilters(offer_id=self.b.offers[0].id))
        self.a.departures[0].start_datetime=datetime.fromtimestamp(self.clock-1,timezone.utc).isoformat();self.catalog.save_bundle(self.a)
        detail=await self.service.detail(self.a.product.id,DetailFilters())
        self.assertEqual(len(detail['departures']),1)
        self.assertEqual(detail['offers'][0]['date']['start'],'2099-01-03')

    async def test_detail_alternatives_do_not_claim_contradicted_filters_match(self):
        detail=await self.service.detail(self.a.product.id,DetailFilters(price_max_irr='1'))
        self.assertEqual(detail['matching_offer_ids'],[])
        self.assertFalse(detail['offers'][0]['matches_filters'])
        self.assertEqual(detail['offers'][0]['match']['score'],0)
        self.assertEqual(detail['offers'][0]['match']['matched'],[])

    async def test_projection_atomicity_no_bundle_search_and_admission(self):
        revision=self.catalog.db.execute("SELECT value FROM catalog_meta WHERE key='search_revision'").fetchone()[0]
        with patch('travel_crawlers.search_projection.offer_fact',side_effect=ValueError('bad projection')):
            with self.assertRaises(ValueError):self.catalog.save_bundle(self.a)
        self.assertEqual(self.catalog.db.execute("SELECT value FROM catalog_meta WHERE key='search_revision'").fetchone()[0],revision)
        with patch.object(TourCatalog,'get_tour',side_effect=AssertionError('No bundle loads')):
            self.assertEqual((await self.search())['total'],2)
        self.service.pending=16
        with self.assertRaises(SearchBusy):await self.search()
        self.service.pending=0

    async def test_one_agency_rebuild_failure_preserves_other_agency(self):
        self.catalog.db.execute('UPDATE products SET bundle_json=? WHERE id=?',('invalid',self.b.product.id))
        self.catalog.db.commit()
        self.assertEqual(rebuild(self.catalog),1)
        result=await self.search()
        self.assertEqual(result['total'],2)  # failed agency retains still-fresh prior projection
        self.assertIn({'agency_id':'dalahoo','code':'unavailable','reason':'projection_refresh_failed'},result['warnings'])
        self.assertEqual((await self.service.meta())['agencies'][0]['current_count'],1)

    async def test_partial_destination_known_country_contradictions(self):
        self.b.product.destination_stops=[Location(name='نام ناشناخته',country_code='IR')]
        self.catalog.save_bundle(self.b)
        self.assertEqual((await self.search(destination_ids=['place:ae']))['total'],1)
        self.b.product.destination_stops=[Location(name='نام ناشناخته')];self.catalog.save_bundle(self.b)
        for sort in ('best','price_asc','departure','duration'):
            with self.subTest(sort=sort):
                r=await self.search(destination_ids=['place:dxb'],sort=sort)
                self.assertEqual(r['total'],1)
                self.assertEqual(r['results'][0]['tour_id'],self.a.product.id)
                self.assertEqual(r['agency_counts']['dalahoo'],0)
                self.assertEqual(next(v['count'] for v in r['facets']['destinations'] if v['id']=='place:dxb'),1)
        self.assertEqual((await self.search(destination_ids=['place:dxb'],match_mode='strict'))['total'],1)

    async def test_explicit_sorts_keep_full_matches_before_relaxed_secondary_facts(self):
        # Dalahoo is cheaper, earlier, and shorter, but its hotel rating is
        # unknown. All three explicit sorts must still lead with the full match.
        self.a.hotels[0].star_rating=5
        self.b.hotels[0].star_rating=None
        self.b.offers[0].price_lines[0].components[0].amount_decimal='1'
        for bundle,day,nights in ((self.a,'2099-01-10',4),(self.b,'2099-01-01',1)):
            bundle.departures[0].start.iso_date=day
            bundle.departures[0].start_datetime=None
            for duration in (bundle.product.duration,bundle.variants[0].duration,bundle.departures[0].duration):
                duration.nights=nights
                duration.days=nights+1
            self.catalog.save_bundle(bundle)
        for sort in ('price_asc','departure','duration'):
            with self.subTest(sort=sort):
                r=await self.search(destination_ids=['place:dxb'],stars_min=5,sort=sort,limit=1)
                self.assertEqual(r['total'],2)
                self.assertEqual(sum(v['count'] for v in r['facets']['availability']),r['total'])
                self.assertEqual(r['results'][0]['tour_id'],self.a.product.id)
                self.assertEqual(r['results'][0]['match']['unknown'],[])
                next_page=await self.search(destination_ids=['place:dxb'],stars_min=5,sort=sort,
                                            limit=1,cursor=r['next_cursor'])
                self.assertEqual(next_page['results'][0]['tour_id'],self.b.product.id)
                self.assertEqual(next_page['results'][0]['match']['unknown'],['stars'])
                self.assertIsNone(next_page['next_cursor'])
        self.assertEqual((await self.search(destination_ids=['place:dxb'],stars_min=5,
                                            match_mode='strict'))['total'],1)

    async def test_destination_price_sorts_keep_current_known_prices_before_quotes(self):
        quote=item('quote',amount='30000000')
        component=quote.offers[0].price_lines[0].components[0]
        component.amount_status='unpriced'
        component.amount_decimal=None
        quote.offers[0].price_kind='quote_required'
        historical=item('historical',amount='1')
        historical.product.currently_offered=False
        historical.product.listing_checked_at=None
        for bundle,day,nights in ((self.a,'2099-01-20',4),(self.b,'2099-01-10',2),
                                  (quote,'2099-01-01',1)):
            bundle.departures[0].start.iso_date=day
            bundle.departures[0].start_datetime=None
            for duration in (bundle.product.duration,bundle.variants[0].duration,bundle.departures[0].duration):
                duration.nights=nights
                duration.days=nights+1
            if bundle is not quote:
                bundle.offers[0].price_kind='indicative'
            self.catalog.save_bundle(bundle)
        self.catalog.save_bundle(historical)
        stored=self.catalog.db.execute('SELECT qualified,checked,price_irr FROM offer_search WHERE tour_id=?',
                                       (historical.product.id,)).fetchone()
        self.assertEqual(stored['qualified'],0)
        self.assertIsNone(stored['checked'])
        self.assertEqual(stored['price_irr'],'1')
        for mode in ('relaxed','strict'):
            for sort,expected in (
                ('price_asc',[self.a.product.id,self.b.product.id,quote.product.id]),
                ('price_desc',[self.b.product.id,self.a.product.id,quote.product.id]),
                ('departure',[quote.product.id,self.b.product.id,self.a.product.id]),
                ('duration',[quote.product.id,self.b.product.id,self.a.product.id]),
            ):
                with self.subTest(mode=mode,sort=sort):
                    request=dict(destination_ids=['place:dxb'],match_mode=mode,sort=sort,limit=2)
                    first=await self.search(**request)
                    self.assertEqual(first['total'],3)
                    self.assertEqual([r['tour_id'] for r in first['results']],expected[:2])
                    self.assertTrue(all(r['match']['unknown']==[] for r in first['results']))
                    last=await self.search(**request,cursor=first['next_cursor'])
                    self.assertEqual([r['tour_id'] for r in last['results']],expected[2:])
                    self.assertIsNone(last['next_cursor'])

    async def test_ranking_version_invalidates_cursor(self):
        first=await self.search(limit=1)
        with patch('travel_crawlers.search_v2.RANKING_VERSION','older-ranking'):
            with self.assertRaises(CatalogChanged):
                await self.search(limit=1,cursor=first['next_cursor'])

    async def test_elapsed_departure_invalidates_cursor_without_bundle_write(self):
        d=self.a.departures[0].model_copy(deep=True);d.id+=':second';self.a.departures.append(d);self.a.offers[0].departure_ids.append(d.id)
        self.a.departures[0].start_datetime=datetime.fromtimestamp(self.clock+10,timezone.utc).isoformat()
        self.catalog.save_bundle(self.a)
        first=await self.search(limit=1)
        self.clock+=11
        with self.assertRaises(CatalogChanged):await self.search(limit=1,cursor=first['next_cursor'])

    async def test_failed_refresh_warns_without_blocking_other_agency(self):
        first=await self.search(limit=1)
        self.catalog.db.execute('INSERT INTO checkpoints VALUES(?,?,?,?,?,?,?,?)',('dalahoo','failed','sha','v','failed',None,'PRIVATE',(datetime.now(timezone.utc)+timedelta(seconds=2)).isoformat()))
        self.catalog.db.commit()
        r=await self.search();self.assertEqual(r['total'],2)
        self.assertIn({'agency_id':'dalahoo','code':'unavailable','reason':'partial_refresh_failed'},r['warnings'])
        self.assertNotIn('PRIVATE',json.dumps(r))
        with self.assertRaises(CatalogChanged):await self.search(limit=1,cursor=first['next_cursor'])

    async def test_latest_complete_refresh_clears_historical_checkpoint_warning(self):
        self.catalog.db.execute('INSERT INTO checkpoints VALUES(?,?,?,?,?,?,?,?)',
            ('dalahoo','failed','sha','v','failed',None,'PRIVATE',
             (datetime.now(timezone.utc)+timedelta(seconds=2)).isoformat()))
        self.catalog.db.execute('''INSERT INTO crawl_runs
            VALUES(?,?,?,?,?,?)''',('old','dalahoo','2026-10-27T06:00:00+00:00',
            '2026-10-27T06:01:00+00:00','partial',json.dumps({'failed':1})))
        self.catalog.db.execute('''INSERT INTO crawl_runs
            VALUES(?,?,?,?,?,?)''',('new','dalahoo','2026-10-27T09:00:00+00:00',
            '2026-10-27T09:01:00+00:00','complete',json.dumps({'failed':0})))
        self.catalog.db.commit()
        warnings=(await self.search())['warnings']
        self.assertNotIn({'agency_id':'dalahoo','code':'unavailable','reason':'partial_refresh_failed'},warnings)

    async def test_running_refresh_does_not_mask_latest_completed_partial_warning(self):
        self.catalog.db.execute('''INSERT INTO crawl_runs
            VALUES(?,?,?,?,?,?)''',('partial','dalahoo','2026-10-27T06:00:00+00:00',
            '2026-10-27T06:01:00+00:00','partial',json.dumps({'failed':1})))
        self.catalog.db.execute('''INSERT INTO crawl_runs
            VALUES(?,?,?,?,?,?)''',('running','dalahoo','2099-10-27T09:00:00+00:00',
            None,'running',None))
        self.catalog.db.commit()
        warnings=(await self.search())['warnings']
        self.assertIn({'agency_id':'dalahoo','code':'unavailable','reason':'partial_refresh_failed'},warnings)

    async def test_negative_offer_and_product_expiry_gates(self):
        self.a.offers[0].valid_until='2000-01-01';self.catalog.save_bundle(self.a)
        self.assertEqual((await self.search())['total'],1)
        self.a.offers[0].valid_until='bad';self.catalog.save_bundle(self.a)
        self.assertEqual((await self.search())['total'],1)
        self.a.offers[0].valid_until=None;self.a.offers[0].departure_scope='unknown';self.a.offers[0].departure_ids=[]
        self.a.departures[0].start.iso_date='2000-01-01';self.catalog.save_bundle(self.a)
        self.assertEqual((await self.search())['total'],1)


class FactTests(unittest.TestCase):
    def test_declared_registration_channel_is_generic_offer_fact(self):
        b=item('registration-fact')
        o=b.offers[0]
        o.booking_method='agency_registration_channel'
        o.requires_confirmation=True
        o.availability_status='on_request'
        o.extra_attributes['booking_channel']='telegram'
        fact,_,_,_=offer_fact(b,o)
        self.assertEqual(fact['booking'],dict(method='agency_registration_channel',
            channel='telegram',requires_confirmation=True))
        self.assertEqual(fact['availability']['status'],'on_request')

    def test_indicative_unknown_basis_keeps_amount_out_of_price_filter(self):
        from travel_crawlers.agencies.tahagasht import search_facts as adapter
        b=item('unknown-basis');offer=b.offers[0]
        offer.price_kind='indicative'
        line=offer.price_lines[0];line.charge_basis='unknown';line.original_label='مبنا اعلام نشده'
        for component in line.components:component.charge_basis='unknown'
        value=price_fact(offer,adapter)
        self.assertIsNone(value['per_person_irr'])
        self.assertEqual(value['original']['currency'],'IRR')
        self.assertEqual(value['basis'],'مبنا اعلام نشده')

    def test_country_subareas_do_not_replace_country_or_duplicate_places(self):
        self.assertEqual(len(places.PLACES),len(places.BY_ID))
        self.assertEqual(places.BY_ID['place:fr']['name_fa'],'فرانسه')
        self.assertEqual(places.BY_ID['place:au']['name_fa'],'استرالیا')
        self.assertIsNone(places.resolve(['Clipperton Island'],kind='country'))

    def test_tahagasht_inclusion_claims_without_borrowing_hotel_or_segment(self):
        from travel_crawlers.domain import Service
        b=item('narrative');b.offers[0].accommodation_option_id=None;b.accommodation_options=[];b.hotels=[]
        b.product.services=[Service(description='پرواز گارانتی رفت و برگشت با هواپیمایی ماهان (بوئینگ 777 یا ایرباس A340)',inclusion_status='included'),
                            Service(description='9 شب اقامت در هتل‌های 5 ستاره',inclusion_status='included'),
                            Service(description='گشت شهری با اتوبوس مدرن',inclusion_status='included')]
        f,_,_,_=offer_fact(b,b.offers[0])
        self.assertEqual(f['trip_kind'],'package');self.assertEqual(f['transport_modes'],['bus','flight'])
        self.assertIsNone(f['hotel']);self.assertEqual(b.transport_options,[])
        b.product.services=[Service(description='پرواز یا اتوبوس به انتخاب مسافر',inclusion_status='included'),
                            Service(description='پرواز اختیاری',inclusion_status='optional')]
        f,_,_,_=offer_fact(b,b.offers[0]);self.assertEqual(f['transport_modes'],[])

    def test_real_dalahoo_source_fixtures_into_shared_facts(self):
        from tests.test_dalahoo_provider import bundle as original
        from tests.test_dalahoo_qualification import bundle as qualified
        b=qualified(33426)
        a,_,_,_=offer_fact(b,b.offers[0]);k,_,_,_=offer_fact(b,b.offers[1])
        self.assertEqual([a['route']['origin']['city']['id'],k['route']['origin']['city']['id']],['place:thr','place:karaj'])
        self.assertEqual(a['price']['per_person_irr'],'27000000')
        self.assertEqual(a['availability']['checked_at'],b.offers[0].observed_at)
        self.assertEqual(a['date']['start_jalali'],dict(y=1405,m=7,d=23,month_name='مهر'))
        b=original(33375);f,_,_,_=offer_fact(b,b.offers[0])
        self.assertEqual(f['trip_kind'],'group_tour');self.assertIsNone(f['price']['per_person_irr'])
        self.assertEqual(f['price']['original']['currency'],'USD')
        self.assertEqual(len(f['hotels']),len(b.hotels))
        b=qualified(33672);f,_,_,_=offer_fact(b,b.offers[0])
        self.assertEqual(f['price']['per_person_irr'],'0');self.assertEqual(f['price']['kind'],'indicative')
        self.assertTrue(f['price']['additional_costs'])

    def test_dalahoo_meeting_point_requires_exact_recorded_evidence(self):
        from travel_crawlers.agencies.dalahoo import search_facts as adapter
        self.assertEqual(adapter.origin_city(Location(name='میدان آرژانتین، بالاتر از فروشگاه شهروند'))['id'],'place:thr')
        self.assertIsNone(adapter.origin_city(Location(name='میدان آرژانتین')))
        self.assertIsNone(adapter.origin_city(Location(name='فرودگاه امام خمینی')))
        self.assertEqual(places.city(Location(city='کرج'))['id'],'place:karaj')
        self.assertIsNone(places.city(Location(name='مصر')))
        self.assertIsNone(places.stop(Location(name='خانه تاریخی صدراعظم'),'tahagasht','33472'))
        self.assertEqual(places.stop(Location(name='خانه تاریخی صدراعظم'),'dalahoo','33472')['kind'],'attraction')

    def test_duration_fidelity_no_day_to_night_guess_and_order(self):
        b=item('duration','dalahoo');b.product.duration=Duration(days=5);b.variants[0].duration=Duration();b.departures[0].duration=Duration()
        f,_,_,_=offer_fact(b,b.offers[0]);self.assertIsNone(f['duration']['nights']);self.assertEqual(f['duration']['bucket'],'unknown')
        b.product.duration=Duration(days=1,nights=0)
        f,_,_,_=offer_fact(b,b.offers[0]);self.assertEqual(f['trip_kind'],'day_trip')
        b.product.destination_stops=[Location(name='پاریس'),Location(name='نام ناشناخته'),Location(name='دبی'),Location(name='پاریس')]
        f,_,_,_=offer_fact(b,b.offers[0]);self.assertEqual([s['name_fa'] for s in f['route']['stops']],['پاریس','نام ناشناخته','دبی','پاریس']);self.assertFalse(f['route']['stops'][1]['resolved'])

    def test_mixed_currency_partial_extras_and_child_not_base(self):
        from travel_crawlers.agencies.tahagasht import search_facts as adapter
        b=item('p');o=b.offers[0]
        o.price_components.append(MoneyComponent(id='extra',component_type='flight',currency_code='USD',amount_decimal='100',amount_status='known',mandatory=True,charge_basis='per_person'))
        self.assertIsNone(price_fact(o,adapter)['per_person_irr'])
        self.assertEqual(price_fact(o,adapter)['kind'],'indicative')
        o.price_components[0].amount_status='unpriced';o.price_components[0].amount_decimal=None
        self.assertEqual(price_fact(o,adapter)['per_person_irr'],'10000000')
        o.price_lines[0].traveler_category='child';self.assertIsNone(price_fact(o,adapter)['per_person_irr'])

    def test_derived_fixed_party_total_is_displayed_as_indicative_base(self):
        from travel_crawlers.agencies.eligasht import search_facts as adapter
        b=item('eligasht-derived','eligasht',amount='100000000')
        o=b.offers[0]
        o.price_kind='indicative'
        o.price_lines=[PriceLine(id='derived',offer_id=o.id,traveler_category='adult',charge_basis='per_person',
            room_occupancy=2,quality_flags=['derived_from_fixed_party_total'],original_label='سهم تقریبی هر نفر',
            components=[MoneyComponent(id='derived-component',component_type='package',amount_decimal='500000000',
                currency_code='IRR',charge_basis='per_person',amount_status='known',mandatory=True,included_in_displayed_total=True)])]
        fact=price_fact(o,adapter)
        self.assertEqual(fact['per_person_irr'],'500000000')
        self.assertEqual(fact['original'],{'amount':'500000000','currency':'IRR'})
        self.assertEqual(fact['kind'],'indicative')


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'c.db'
        self.a=item('a');self.b=item('b','dalahoo')
        with TourCatalog(self.path) as c:c.save_bundle(self.a);c.save_bundle(self.b)
        app=create_app(token=TOKEN,state_dir=Path(self.tmp.name)/'jobs',catalog_db=self.path,secure_cookies=False,tours_v2_enabled=True)
        self.client=TestClient(TestServer(app));await self.client.start_server()

    async def asyncTearDown(self):await self.client.close();self.tmp.cleanup()

    async def login(self):
        await self.client.post('/api/session',json={'init_data':signed()})
        return {'X-CSRF-Token':(await (await self.client.get('/api/me')).json())['csrf']}

    async def test_all_endpoints_auth_csrf_shapes_and_v1(self):
        for route in ('meta','places'):self.assertEqual((await self.client.get('/api/tours/v2/'+route)).status,401)
        headers=await self.login()
        self.assertEqual((await self.client.post('/api/tours/v2/search',json={})).status,403)
        r=await self.client.post('/api/tours/v2/search',json={},headers=headers);self.assertEqual(r.status,200)
        data=await r.json();self.assertEqual(data['total'],2);self.assertIn('catalog_version',data)
        self.assertEqual({v['agency']['id']:v['agency']['name_fa'] for v in data['results']},{'dalahoo':'دالاهو','tahagasht':'طاهاگشت'})
        self.assertNotIn('extra_attributes',json.dumps(data));self.assertNotIn('raw_payload',json.dumps(data))
        self.assertEqual((await (await self.client.get('/api/tours/v2/meta')).json())['agencies'][1]['id'],'dalahoo')
        self.assertEqual((await (await self.client.get('/api/tours/v2/places?q=Dubai')).json())['items'][0]['id'],'place:dxb')
        r=await self.client.post('/api/tours/v2/'+self.b.product.id,json={'offer_id':self.b.offers[0].id},headers=headers)
        self.assertEqual(r.status,200);detail=await r.json();self.assertEqual(detail['preselected_offer_id'],self.b.offers[0].id);self.assertFalse(detail['capabilities']['live_quote'])
        self.assertEqual(detail['agency']['name_fa'],'دالاهو')
        r=await self.client.post('/api/tours/v2/'+self.b.product.id+'/options',json={'offer_id':self.b.offers[0].id},headers=headers)
        self.assertEqual(r.status,200);options=await r.json();self.assertEqual(options['card_id'],self.b.product.id)
        self.assertLessEqual(len(options['accommodations']),20)
        self.assertEqual((await (await self.client.post('/api/tours/search',json={},headers=headers)).json())['total'],1)

    async def test_bad_filters_cursor_conflict_missing_detail(self):
        headers=await self.login()
        self.assertEqual((await self.client.post('/api/tours/v2/search',json={'agency_ids':['hipersia']},headers=headers)).status,422)
        for bad in ({'date_from':'bad'},{'limit':51},{'price_min_irr':'2','price_max_irr':'1'},{'origin_city_id':'place:nope'},{'destination_ids':['x'*101]}):
            self.assertEqual((await self.client.post('/api/tours/v2/search',json=bad,headers=headers)).status,400)
        r=await self.client.post('/api/tours/v2/search',json={'limit':1},headers=headers);cursor=(await r.json())['next_cursor']
        with TourCatalog(self.path) as c:c.save_bundle(self.a)
        self.assertEqual((await self.client.post('/api/tours/v2/search',json={'limit':1,'cursor':cursor},headers=headers)).status,409)
        self.assertEqual((await self.client.post('/api/tours/v2/missing',json={},headers=headers)).status,404)
        self.assertEqual((await self.client.get('/api/tours/v2/places?include_empty=bad')).status,400)
