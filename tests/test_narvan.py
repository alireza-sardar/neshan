"""Source-shaped Narvan fixtures; no network or operator browser required."""
import copy
import io
import hashlib
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import AsyncMock
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch

from travel_crawlers.agencies.narvan.extract import category_listing,detail,listing
from travel_crawlers.agencies.narvan.http import Client,SourceError
from travel_crawlers.agencies.narvan.normalize import calendar_dates,listing_dates,normalize
from travel_crawlers.agencies.narvan.normalize import reviewed_route,narrative_origin,narrative_route
from travel_crawlers.agencies.narvan import normalize as normalize_module
from travel_crawlers.agencies.narvan.scope import category_url,public_url,sitemap_url,tour_url
from travel_crawlers.agencies.narvan.provider import NarvanCrawler
from travel_crawlers.agencies.narvan.sitemap import parse_xml
from travel_crawlers.agencies.narvan.store import Store
from travel_crawlers.agencies.narvan.cli import run as cli_run
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.domain import CrawlBudget,CrawlScope,NormalizedTourBundle,RawTourObservation,TourReference
from travel_crawlers.registry import create_crawler,get_agency,tours_agencies

FIX=Path(__file__).parent/'fixtures'/'narvan'
DOMESTIC='https://narvanecotour.com/domestic-tours/'
DETAIL='https://narvanecotour.com/kalardasht-to-motel-ghoo/'


class NarvanTests(unittest.TestCase):
    def observation(self):
        row=listing((FIX/'domestic-listing.html').read_text(),DOMESTIC,'domestic')[0]
        data=detail((FIX/'domestic-detail.html').read_text(),DETAIL,'domestic')
        at='2026-10-14T12:00:00+00:00'
        ref=TourReference(id='narvan:'+row['id'],agency_id='narvan',source_url=DETAIL,
            source_kind='detail_page',source_key=row['id'])
        return RawTourObservation(reference=ref,observed_at=at,payload={
            'detail':data,'listing':row,'listing_at':at,'listing_url':DOMESTIC,'sitemap':[]})

    def test_listing_deduplicates_rendering_but_keeps_status(self):
        rows=listing((FIX/'domestic-listing.html').read_text(),DOMESTIC,'domestic')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['rendered_count'],2)
        self.assertEqual(rows[0]['id'],'post-64014')
        self.assertEqual(rows[1]['stock'],'outofstock')
        self.assertTrue(rows[1]['sold_out'])

    def test_international_same_url_keeps_distinct_dates(self):
        rows=listing((FIX/'international-listing.html').read_text(),
            'https://narvanecotour.com/international/','international')
        self.assertEqual(len(rows),1)
        self.assertEqual(len(rows[0]['display_variants']),2)

    def test_owned_telegram_registration_requires_matching_declaration(self):
        html=(FIX/'domestic-detail.html').read_text().replace('</form></div></body>',
            '</form><a class="elementor-button" href="https://t.me/example-registration">'
            '<span class="elementor-button-text">شروع سفر</span></a>'
            '<div class="elementor-widget-text-editor">حداکثر ظرفیت: 20 نفر</div></div>'
            '<footer><a href="https://t.me/example-registration">ثبت نام تور داخلی (تلگرام)</a></footer></body>')
        record=detail(html,DETAIL,'domestic')
        self.assertEqual(record['registration']['kind'],'telegram')
        self.assertTrue(record['registration']['channel_match'])
        self.assertEqual(record['person_capacity'],['حداکثر ظرفیت: 20 نفر'])
        self.assertNotIn('example-registration',str(record['registration']))
        raw=self.observation();raw.payload['detail']=record
        result=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertTrue(result.product.currently_offered)
        self.assertEqual(result.offers[0].booking_method,'agency_registration_channel')
        self.assertEqual(result.offers[0].availability_status,'on_request')
        self.assertEqual(result.offers[0].price_kind,'indicative')
        mismatch=detail(html.replace('footer><a href="https://t.me/example-registration"',
            'footer><a href="https://t.me/different-channel"'),DETAIL,'domestic')
        raw.payload['detail']=mismatch
        rejected=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertIn('no_verified_product_registration',rejected.product.extra_attributes['qualification'])

    def test_same_product_cart_cta_and_person_capacity_establish_basis(self):
        html=(FIX/'domestic-detail.html').read_text().replace('instock purchasable',
            'instock purchasable product-type-simple virtual').replace('</form></div></body>',
            '</form><a class="elementor-button" href="https://narvanecotour.com?add-to-cart=64014&amp;quantity=1&amp;e-redirect=1">'
            '<span class="elementor-button-text">شروع سفر</span></a>'
            '<div class="elementor-widget-text-editor">حداکثر ظرفیت: 20 نفر</div></div></body>')
        record=detail(html,DETAIL,'domestic')
        self.assertEqual(record['registration']['kind'],'source_cart')
        raw=self.observation();raw.payload['detail']=record
        bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual(bundle.offers[0].booking_method,'source_cart')
        self.assertEqual(bundle.offers[0].price_lines[0].charge_basis,'per_person')
        self.assertEqual(bundle.offers[0].price_kind,'exact')

    def test_narrative_origin_positive_and_unstated_examples(self):
        examples=[('از تهران با پرواز ساعت 22 به سمت گوانجو حرکت می‌کنیم.','تهران'),
            ('سفر شمالگان از فرودگاه امام خمینی به مقصد مسکو آغاز می‌شود.','تهران'),
            ('تور اتیوپی با پرواز از فرودگاه امام آغاز می شود.','تهران'),
            ('شب هنگام از تهران به سمت خلخال حرکت خواهیم کرد.','تهران')]
        for text,expected in examples:
            with self.subTest(text=text):
                address,city,evidence,selector=narrative_origin({'top':[],
                    'program':[{'text':text,'selector':'day-1'}]})
                self.assertEqual(city,expected)
                self.assertEqual(evidence,text)
                self.assertEqual(selector,'day-1')
        self.assertEqual(narrative_origin({'top':[],
            'program':[{'text':'سفرمان را با پرواز ماهان به مقصد ویتنام آغاز می‌کنیم.'}]})[1],None)

    def test_conflicting_top_and_day_one_origins_require_review(self):
        raw=self.observation()
        raw.payload['detail']['top'][0]='پنجشنبه ۷ آبان ساعت ۰۳:۰۰ از شیراز'
        result=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertEqual(result.product.origin_options,[])
        self.assertTrue(result.product.extra_attributes['origin_conflict'])
        self.assertIn('needs_semantic_review',result.product.extra_attributes['qualification'])

    def test_narrative_route_omits_optional_and_airside_transit(self):
        days=[{'text':'با توقف در فرودگاه دوبی، به نایروبی می‌رسیم و در نایروبی گشت داریم.',
            'selector':'day-1'},
            {'text':'در صورت تمایل به خیابان آربات برویم. بعد راهی ماسایی مارا می‌شویم.',
            'selector':'day-2'},
            {'text':'با پرواز به سائوپائولو می‌رویم. در فرودگاه سائوپائولو برای پرواز به لیما آماده می‌شویم.',
            'selector':'day-3'},
            {'text':'برای بازگشت آماده می‌شویم. با پرواز به سائوپائولو می‌رویم و برای پرواز برگشت آماده می‌شویم.',
            'selector':'day-4'}]
        route=narrative_route(days)
        self.assertEqual([x['name'] for x in route],['نایروبی','ماسایی مارا'])
        self.assertEqual([x['day'] for x in route],[1,2])

    def test_narrative_route_orders_two_stops_in_one_source_sentence(self):
        day={'text':'صبح به مسکو می‌رسیم و سپس به مورمانسک می‌رویم.',
            'selector':'day-1'}
        route=narrative_route([day])
        self.assertEqual([x['name'] for x in route],['مسکو','مورمانسک'])
        self.assertEqual([x['evidence'] for x in route],[day['text'].rstrip('.'),day['text'].rstrip('.')])

    def test_category_cards_keep_identity_and_bounded_same_category_pages(self):
        rows,links=category_listing((FIX/'mountaineering-category.html').read_text(),
            'https://narvanecotour.com/mountaineering/')
        self.assertEqual([r['id'] for r in rows],['post-50645','post-60147'])
        self.assertEqual(rows[0]['stock'],'instock')
        self.assertIsNone(rows[0]['date_text'])
        self.assertEqual(links,['https://narvanecotour.com/mountaineering/page/2/'])
        self.assertIsNone(tour_url('https://narvanecotour.com/mountaineering/'))
        self.assertIsNone(category_url('https://narvanecotour.com/mountaineering/page/33/'))
        overflow=(FIX/'mountaineering-category.html').read_text().replace(
            '/mountaineering/page/2/','/mountaineering/page/33/')
        with self.assertRaisesRegex(ValueError,'narvan_category_page_limit'):
            category_listing(overflow,'https://narvanecotour.com/mountaineering/')

    def test_listing_memberships_preserved_without_borrowed_date(self):
        rows,_=category_listing((FIX/'mountaineering-category.html').read_text(),
            'https://narvanecotour.com/mountaineering/')
        records={}
        NarvanCrawler._merge_listing(records,rows[0],'https://narvanecotour.com/mountaineering/')
        duplicate=copy.deepcopy(rows[0]);duplicate['date_text']='۱۸ شهریور ۱۴۰۵'
        NarvanCrawler._merge_listing(records,duplicate,DOMESTIC)
        found=records[rows[0]['url']]
        self.assertEqual(len(found['memberships']),2)
        self.assertEqual(found['date_text'],'۱۸ شهریور ۱۴۰۵')
        # A contradictory date is retained as ambiguity, never arbitrarily picked.
        duplicate['date_text']='۲۰ مهر ۱۴۰۵'
        NarvanCrawler._merge_listing(records,duplicate,'https://narvanecotour.com/explore/')
        self.assertTrue(found['date_conflict'])
        self.assertIsNone(found['date_text'])

    def test_direct_sitemap_locs_exclude_nested_images(self):
        xml='''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
          xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"><url>
          <loc>https://narvanecotour.com/shiraz-tour/</loc><image:image>
          <image:loc>https://narvanecotour.com/wp-content/uploads/photo.webp</image:loc>
          </image:image></url></urlset>'''
        self.assertEqual(parse_xml(xml),('urlset',['https://narvanecotour.com/shiraz-tour/']))
        with self.assertRaises(ValueError):parse_xml('<!DOCTYPE x><urlset/>')

    def test_scope_blocks_external_and_query_urls(self):
        self.assertIsNone(tour_url('https://other.example/tour/'))
        self.assertFalse(public_url(DETAIL+'?add-to-cart=64014'))
        self.assertIsNone(tour_url('https://narvanecotour.com/wp-admin/'))
        self.assertIsNone(tour_url('https://narvanecotour.com/japan-mug/'))
        self.assertIsNone(tour_url('https://narvanecotour.com/shop/'))
        self.assertFalse(sitemap_url('https://narvanecotour.com/private.xml'))
        self.assertTrue(sitemap_url('https://narvanecotour.com/product_cat-sitemap.xml'))

    def test_jalali_ranges_and_cross_month(self):
        start,end=listing_dates('۲۸ مهر تا ۱ آبان ۱۴۰۵')
        self.assertEqual((start.iso_date,end.iso_date),('2026-10-20','2026-10-23'))
        start,end=listing_dates('۷ تا ۸ آبان ۱۴۰۵')
        self.assertEqual((start.iso_date,end.iso_date),('2026-10-29','2026-10-30'))

    def test_detail_owns_price_booking_and_program(self):
        data=self.observation().payload['detail']
        self.assertEqual(data['source_id'],'64014')
        self.assertTrue(data['cart_enabled'])
        self.assertEqual(data['product_meta']['product:price:amount'],'60000000')
        self.assertEqual(len(data['program']),2)
        self.assertIn('مرداب دریوک',data['program'][0]['text'])

    def test_page_owned_calendar_map_and_contact_are_distinct(self):
        url='https://narvanecotour.com/hesar-naseri-cycling/'
        data=detail((FIX/'cycling-owned-signals.html').read_text(),url,'domestic')
        self.assertEqual(data['map_places'],['تهران'])
        self.assertEqual(data['calendar'][0]['month_labels']['9'],'مهر')
        self.assertEqual(data['calendar'][0]['events'][0]['start'],'1405-09-24')
        self.assertEqual(data['inquiry_action']['kind'],'telegram_inquiry')
        self.assertNotIn('example-public-contact',str(data['inquiry_action']))
        start,end,status,mismatches=calendar_dates(data['calendar'])
        self.assertEqual((start.iso_date,end.iso_date,status,mismatches),
            ('2026-10-16','2026-10-16','valid',1))
        vietnam=detail((FIX/'vietnam-owned-signals.html').read_text(),
            'https://narvanecotour.com/international/vietnam-tour/','international')
        self.assertEqual(vietnam['map_places'],[])
        self.assertEqual(vietnam['calendar'][0]['events'][0]['end'],'1405-09-11')
        self.assertEqual(vietnam['hotel_headings'],['هتل 5 ستاره Bel Marina Hoi An Resort'])
        start,end,status,mismatches=calendar_dates(vietnam['calendar'])
        self.assertEqual((start.iso_date,end.iso_date,status,mismatches),
            ('2026-11-22','2026-12-02','valid',0))
        rendered=calendar_dates([{'month':'مهر 1405','days':
            [{'day':'24','css_key':'1405-09-24'}]}])
        self.assertEqual((rendered[0].iso_date,rendered[2],rendered[3]),
            ('2026-10-16','valid',1))

    def test_reviewed_cycling_city_and_mode_do_not_transfer_to_other_map_place(self):
        url='https://narvanecotour.com/hesar-naseri-cycling/'
        data=detail((FIX/'cycling-owned-signals.html').read_text(),url,'domestic')
        digest=hashlib.sha256('\n'.join(day['text'] for day in data['program']).encode()).hexdigest()
        review={'program_sha256':digest,'stops':[{'day':1,'name':'حصار ناصری',
            'evidence':'مسیر تاریخی حصار ناصری'}],
            'origin_city':'تهران','origin_map_place':'تهران',
            'origin_evidence':'مسیر امروز یک حلقه شهری حدود ۱۹ کیلومتری است',
            'return_city':'تهران','return_evidence':'حلقه حصار ناصری را کامل می‌کنیم',
            'transport_evidence':'دوچرخه‌ها را آماده می‌کنیم','transport_mode':'other'}
        at='2026-10-14T12:00:00+00:00'
        row={'id':'post-64329','family':'domestic','date_text':'۲۴ مهر ۱۴۰۵',
            'stock':'instock','sold_out':False,'selector':'.e-loop-item.product[0]'}
        ref=TourReference(id='narvan:post-64329',agency_id='narvan',source_url=url,
            source_kind='detail_page',source_key='post-64329')
        raw=RawTourObservation(reference=ref,observed_at=at,payload={
            'detail':data,'listing':row,'listing_at':at,
            'listing_url':'https://narvanecotour.com/domestic-tours/','sitemap':[]})
        with patch.dict(normalize_module.REVIEWS,{'hesar-naseri-cycling':review}):
            bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
            self.assertEqual(bundle.product.origin_options[0].city,'تهران')
            self.assertIsNone(bundle.product.origin_options[0].address)
            self.assertEqual(bundle.product.return_destination.city,'تهران')
            self.assertEqual(bundle.transport_options[0].segments[0].mode,'other')
            self.assertEqual(bundle.product.extra_attributes['calendar_key_mismatches'],1)
            self.assertFalse(bundle.product.currently_offered)
            self.assertIn('no_verified_product_registration',bundle.product.extra_attributes['qualification'])
            altered=copy.deepcopy(raw)
            altered.payload['detail']['map_places']=['فارس']
            other=normalize(altered,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
            self.assertEqual(other.product.origin_options[0].city,'تهران')
            self.assertEqual(other.product.extra_attributes['map_places'],['فارس'])

    def test_calendar_conflict_and_inquiry_do_not_publish_vietnam(self):
        url='https://narvanecotour.com/international/vietnam-tour/'
        data=detail((FIX/'vietnam-owned-signals.html').read_text(),url,'international')
        at='2026-10-14T12:00:00+00:00'
        row={'id':'url:narvanecotour.com/international/vietnam-tour/',
            'family':'international','date_text':'1 تا 11 آذر 1405','stock':'unknown',
            'sold_out':False,'selector':'article.elementor-element-f764766[0]'}
        ref=TourReference(id='narvan:'+row['id'],agency_id='narvan',source_url=url,
            source_kind='detail_page',source_key=row['id'])
        raw=RawTourObservation(reference=ref,observed_at=at,payload={
            'detail':data,'listing':row,'listing_at':at,
            'listing_url':'https://narvanecotour.com/international/','sitemap':[]})
        bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertEqual(bundle.departures[0].start.iso_date,'2026-11-22')
        self.assertFalse(bundle.product.extra_attributes['calendar_date_conflict'])
        self.assertIn('no_verified_product_registration',bundle.product.extra_attributes['qualification'])
        self.assertFalse(bundle.product.currently_offered)
        altered=copy.deepcopy(raw)
        altered.payload['detail']['calendar'][0]['events'][0]['end']='1405-09-12'
        conflict=normalize(altered,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertTrue(conflict.product.extra_attributes['calendar_date_conflict'])
        self.assertIn('calendar_date_conflict',conflict.product.extra_attributes['qualification'])

    def test_reviewed_stay_segments_keep_repeated_hotel_and_unknown_nights(self):
        url='https://narvanecotour.com/international/vietnam-tour/'
        data=detail((FIX/'vietnam-owned-signals.html').read_text(),url,'international')
        data['hotel_headings']=['هتل 5 ستاره Alpha Hoi An','هتل 5 ستاره Beta Hanoi']
        data['program']=[{'heading':f'روز {i}','text':body,'selector':f'.jet-listing-grid__item[{i}]'}
            for i,body in enumerate(('شب در Alpha Hoi An','شب در Beta Hanoi',
                'بازگشت و شب در Alpha Hoi An'),1)]
        digest=hashlib.sha256('\n'.join(day['text'] for day in data['program']).encode()).hexdigest()
        hotels=[{'name':name,'city':city,'kind':'hotel','heading':f'هتل 5 ستاره {name}'}
            for name,city in (('Alpha Hoi An','هوی‌آن'),('Beta Hanoi','هانوی'))]
        review={'program_sha256':digest,'stops':[], 'hotels':hotels,'stays':[
            {'hotel':'Alpha Hoi An','days':[1],'evidence':'Alpha Hoi An'},
            {'hotel':'Beta Hanoi','days':[2],'evidence':'Beta Hanoi'},
            {'hotel':'Alpha Hoi An','days':[3],'evidence':'Alpha Hoi An'}]}
        at='2026-10-14T12:00:00+00:00'
        source_key='url:narvanecotour.com/international/vietnam-tour/'
        ref=TourReference(id='narvan:'+source_key,agency_id='narvan',source_url=url,
            source_kind='detail_page',source_key=source_key)
        row={'id':source_key,'family':'international','date_text':'1 تا 11 آذر 1405',
            'stock':'unknown','sold_out':False,'selector':'article.elementor-element-f764766[0]'}
        raw=RawTourObservation(reference=ref,observed_at=at,payload={'detail':data,
            'listing':row,'listing_at':at,'listing_url':'https://narvanecotour.com/international/',
            'sitemap':[]})
        with patch.dict(normalize_module.REVIEWS,{'vietnam-tour':review}):
            bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
            NormalizedTourBundle.model_validate(bundle.model_dump(mode='json'))
            self.assertEqual([h.name for h in bundle.hotels],['Alpha Hoi An','Beta Hanoi'])
            stays=bundle.accommodation_options[0].stay_items
            self.assertEqual([x.hotel_id for x in stays],
                [bundle.hotels[0].id,bundle.hotels[1].id,bundle.hotels[0].id])
            self.assertTrue(all(x.nights is None for x in stays))
            self.assertEqual(bundle.product.extra_attributes['stay_review_status'],'reviewed')
            raw.payload['detail']['hotel_headings'][1]='هتل نامشخص'
            changed=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
            self.assertIn('needs_stay_review',changed.product.extra_attributes['qualification'])

    def test_normalized_bundle_withholds_unknown_traveler_basis(self):
        bundle=normalize(self.observation(),now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        NormalizedTourBundle.model_validate(bundle.model_dump(mode='json'))
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual(bundle.departures[0].start.iso_date,'2026-10-29')
        self.assertEqual(bundle.product.origin_options[0].address,'میدان آرژانتین')
        self.assertEqual(bundle.product.duration.nights,1)
        self.assertEqual(bundle.offers[0].price_lines[0].components[0].amount_decimal,'60000000')
        self.assertEqual(bundle.offers[0].price_lines[0].charge_basis,'unknown')
        self.assertNotIn('unknown_charge_basis',bundle.product.extra_attributes['qualification'])
        self.assertEqual(bundle.offers[0].price_kind,'indicative')

    def test_undated_category_stock_cannot_supply_a_future_departure(self):
        raw=self.observation()
        raw.payload['listing']['date_text']=None
        raw.payload['listing']['memberships']=[dict(listing_url='https://narvanecotour.com/trekking-tours/',
            selector='li.product[0]',date_text=None,stock='instock',sold_out=False)]
        raw.payload['listing_url']='https://narvanecotour.com/trekking-tours/'
        bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertFalse(bundle.product.currently_offered)
        self.assertIsNone(bundle.departures[0].start)
        self.assertIn('no_future_fixed_departure',bundle.product.extra_attributes['qualification'])
        self.assertEqual(bundle.product.current_listing_urls,['https://narvanecotour.com/trekking-tours/'])

    def test_sold_out_override_and_cart_mismatch(self):
        raw=self.observation()
        bad=copy.deepcopy(raw)
        bad.payload['listing']['sold_out']=True
        result=normalize(bad,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertIn('listing_sold_out',result.product.extra_attributes['qualification'])
        bad=copy.deepcopy(raw)
        bad.payload['detail']['cart_enabled']=False
        result=normalize(bad,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertIn('no_verified_product_registration',result.product.extra_attributes['qualification'])

    def test_explicit_per_person_basis_and_review_can_qualify(self):
        raw=self.observation()
        raw.payload['detail']['quantity_label']='تعداد نفرات'
        program=raw.payload['detail']['program']
        digest=hashlib.sha256('\n'.join(day['text'] for day in program).encode()).hexdigest()
        review={'program_sha256':digest,'stops':[
            {'day':1,'name':'کلاردشت','evidence':'به سمت کلاردشت'},
            {'day':1,'name':'مرداب دریوک','evidence':'به مرداب دریوک'},
            {'day':1,'name':'محل کمپ','evidence':'به محل کمپ'},
            {'day':2,'name':'ساحل','evidence':'به سمت ساحل'}]}
        with patch.dict(normalize_module.REVIEWS,{'kalardasht-to-motel-ghoo':review}):
            result=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertTrue(result.product.currently_offered)
        self.assertEqual(result.offers[0].price_lines[0].charge_basis,'per_person')
        self.assertEqual([s.name for s in result.product.destination_stops],
            ['کلاردشت','مرداب دریوک','محل کمپ','ساحل'])

    def test_named_hotel_is_owned_by_its_service_group(self):
        raw=self.observation()
        raw.payload['detail']['services']=[{'values':['دو شب اقامت هتل',
            'دو شب هتل هورامان (اتاق‌های ۳ و ۴ نفره)'],'selector':'.jet-listing-grid__item[2]'}]
        raw.payload['detail']['facts'].append('دو شب هتل هورامان')
        bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertEqual(bundle.hotels[0].name,'هتل هورامان')
        self.assertEqual(bundle.accommodation_options[0].stay_items[0].nights,2)
        self.assertIsNone(bundle.hotels[0].location)
        raw.payload['detail']['services'][0]['values'][1]='دو شب هتل سه ستاره'
        bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        self.assertEqual(bundle.hotels,[])

    def test_reviewed_route_survives_copy_edit_but_drops_missing_claim(self):
        raw=self.observation()
        program=raw.payload['detail']['program']
        digest=hashlib.sha256('\n'.join(day['text'] for day in program).encode()).hexdigest()
        review={'program_sha256':digest,'stops':[{'day':1,'name':'مرداب دریوک',
            'evidence':'مرداب دریوک'}]}
        with patch.dict(normalize_module.REVIEWS,{'kalardasht-to-motel-ghoo':review}):
            route,issue=reviewed_route(DETAIL,program)
            self.assertIsNone(issue)
            self.assertEqual(route[0]['name'],'مرداب دریوک')
            program[0]['text']+=' تغییر برنامه'
            route,issue=reviewed_route(DETAIL,program)
            self.assertIsNone(issue)
            self.assertEqual(route[0]['name'],'مرداب دریوک')
            program[0]['text']=program[0]['text'].replace('مرداب دریوک','مرداب دیگری')
            route,issue=reviewed_route(DETAIL,program)
            self.assertEqual(route,[])
            self.assertIsNone(issue)

    def test_international_partial_rates_keep_airfare_and_visa_separate(self):
        seed='https://narvanecotour.com/international/'
        row=listing((FIX/'international-listing.html').read_text(),seed,'international')[0]
        url=row['url']
        data=detail((FIX/'international-detail.html').read_text(),url,'international')
        at='2026-10-14T12:00:00+00:00'
        ref=TourReference(id='narvan:'+row['id'],agency_id='narvan',source_url=url,
            source_kind='detail_page',source_key=row['id'])
        raw=RawTourObservation(reference=ref,observed_at=at,payload={
            'detail':data,'listing':row,'listing_at':at,'listing_url':seed,'sitemap':[]})
        bundle=normalize(raw,now=datetime(2026,10,14,13,tzinfo=timezone.utc))
        offer=bundle.offers[0]
        self.assertEqual([line.components[0].amount_decimal for line in offer.price_lines],['3850','4650'])
        self.assertEqual([(part.component_type,part.currency_code,part.amount_decimal)
            for part in offer.price_components],[('flight','IRR','2900000000'),('visa','USD','100')])
        self.assertEqual(offer.price_completeness,'partial')
        self.assertEqual(bundle.product.duration.nights,10)
        self.assertFalse(bundle.product.currently_offered)

    def test_archive_units_are_incremental_and_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'source.sqlite3')
            row=self.observation().payload['listing']
            store.commit_listings({row['url']:row},'2026-10-14T12:00:00+00:00')
            store.save(row['id'],self.observation().payload['detail'],'2026-10-14T12:00:00+00:00')
            self.assertEqual(Store.raw(store.get(row['id']))['source_id'],'64014')
            self.assertEqual(store.summary()['details'],1)
            store.close()

    def test_sitemap_identity_migrates_when_source_lists_product(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'source.sqlite3')
            row=self.observation().payload['listing']
            store.add_url(row['url'],'domestic')
            old=store.db.execute('SELECT id FROM units WHERE url=?',(row['url'],)).fetchone()['id']
            store.save(old,{'version':'narvan-dom-3','source_id':'64014'},'2026-10-14T12:00:00+00:00')
            store.commit_listings({row['url']:row},'2026-10-14T12:00:00+00:00')
            self.assertIsNone(store.get(old))
            self.assertEqual(Store.raw(store.get('post-64014'))['source_id'],'64014')
            self.assertEqual(store.db.execute('SELECT id FROM captures').fetchone()['id'],'post-64014')
            store.close()

    def test_discovered_redirect_alias_is_archived_and_not_repeated(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'source.sqlite3')
            old='https://narvanecotour.com/opert-lamasieh-tour-2/'
            target='https://narvanecotour.com/opert-lamasieh-tour/'
            store.add_url(old,'domestic');store.add_url(target,'domestic')
            identity=store.db.execute('SELECT id FROM units WHERE url=?',(old,)).fetchone()['id']
            store.record_alias(identity,old,target,'2026-10-14T12:00:00+00:00')
            self.assertEqual([r['url'] for r in store.rows()],[target])
            self.assertEqual(len(list(store.rows(include_aliases=True))),2)
            self.assertEqual(store.summary()['redirect_aliases'],1)
            store.close()

    def test_registry_is_lazy_and_tours_disabled(self):
        spec=get_agency('narvan')
        self.assertFalse(spec.tours_enabled)
        self.assertNotIn(spec,tours_agencies())
        crawler=create_crawler('narvan',db=Path(tempfile.gettempdir())/'unused-narvan-test.sqlite3')
        self.assertIsInstance(crawler,BaseTravelCrawler)
        self.assertIsNone(crawler.store)
        self.assertIsNone(crawler.client.session)


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_scoped_refresh_uses_two_listings_without_sitemap_or_collateral_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            crawler=NarvanCrawler(db=Path(tmp)/'archive.sqlite3',force_refresh=True,
                max_requests=4,seconds=30)
            try:
                rows=listing((FIX/'domestic-listing.html').read_text(),DOMESTIC,'domestic')
                old='2026-10-14T12:00:00+00:00'
                crawler._store().commit_listings({r['url']:r for r in rows},old)
                async def fake_get(url):
                    if url==DOMESTIC:return (FIX/'domestic-listing.html').read_text(),url
                    if url=='https://narvanecotour.com/international/':
                        return (FIX/'international-listing.html').read_text(),url
                    raise AssertionError('unexpected request')
                with patch.object(crawler.client,'get',side_effect=fake_get) as get:
                    with patch('travel_crawlers.agencies.narvan.provider.Inventory.refresh',
                            side_effect=AssertionError('sitemap refresh in scoped mode')):
                        await crawler.refresh(CrawlScope(archive_only=False,urls=[DETAIL]),CrawlBudget(delay=.8))
                self.assertEqual(get.await_count,2)
                self.assertEqual(crawler._store().get(rows[1]['id'])['listing_at'],old)
                self.assertNotEqual(crawler._store().get(rows[0]['id'])['listing_at'],old)
            finally:await crawler.aclose()

    async def test_normalize_command_uses_old_complete_capture_without_http(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/'archive.sqlite3';catalog=Path(tmp)/'catalog.sqlite3'
            raw=NarvanTests().observation()
            old=copy.deepcopy(raw.payload['detail']);old['version']='narvan-dom-4'
            store=Store(db)
            card=raw.payload['listing'];card['listing_url']=DOMESTIC
            store.commit_listings({card['url']:card},raw.observed_at)
            store.save(card['id'],old,raw.observed_at)
            store.close()
            args=SimpleNamespace(command='normalize',db=db,catalog=catalog,max_requests=30,
                seconds=30,delay=.8,force_refresh=True,url=[DETAIL],listed_only=True,
                max_tours=1,force_normalize=True)
            output=io.StringIO()
            with patch('travel_crawlers.agencies.narvan.http.Client.get',new_callable=AsyncMock,
                    side_effect=AssertionError('offline normalization attempted HTTP')) as get:
                with redirect_stdout(output):status=await cli_run(args)
                get.assert_not_awaited()
            self.assertEqual(status,0)
            self.assertIn('"requests": 0',output.getvalue())
            saved=TourCatalog(catalog)
            try:self.assertEqual(saved.db.execute('SELECT count(*) FROM products').fetchone()[0],1)
            finally:saved.close()

    async def test_sold_out_detail_cache_is_reused_with_fresh_listing(self):
        with tempfile.TemporaryDirectory() as tmp:
            crawler=NarvanCrawler(db=Path(tmp)/'archive.sqlite3')
            try:
                row=listing((FIX/'domestic-listing.html').read_text(),DOMESTIC,'domestic')[1]
                row['listing_url']=DOMESTIC
                store=crawler._store()
                store.commit_listings({row['url']:row},'2026-10-14T12:00:00+00:00')
                store.save(row['id'],{'version':'narvan-dom-4','url':row['url']},
                    '2020-01-01T00:00:00+00:00')
                ref=TourReference(id='narvan:'+row['id'],agency_id='narvan',source_url=row['url'],
                    source_kind='detail_page',source_key=row['id'])
                result=await crawler.collect_tour(ref)
                self.assertEqual(result.payload['detail']['url'],row['url'])
                self.assertEqual(crawler.client.requests,0)
            finally:await crawler.aclose()

    async def test_budget_and_external_redirect_are_checked_before_follow(self):
        class Content:
            async def iter_chunked(self,_size):
                yield b'<html></html>'
        class Response:
            def __init__(self,status=200,location=None):
                self.status=status;self.headers={'Location':location} if location else {}
                self.content_type='text/html';self.charset='utf-8';self.content=Content()
            async def __aenter__(self):return self
            async def __aexit__(self,*args):pass
        class Session:
            def __init__(self,response):self.response=response;self.calls=0
            def get(self,*args,**kwargs):self.calls+=1;return self.response
            async def close(self):pass
        client=Client(max_requests=1,seconds=10)
        client.session=Session(Response())
        await client.get(DOMESTIC)
        with self.assertRaisesRegex(SourceError,'operation_budget_exhausted'):
            await client.get(DOMESTIC)
        self.assertEqual(client.session.calls,1)
        self.assertTrue(client.exhausted())
        client=Client(max_requests=2,seconds=10)
        client.session=Session(Response(302,'https://other.example/private'))
        with self.assertRaisesRegex(SourceError,'out_of_scope_redirect'):
            await client.get(DOMESTIC)
        self.assertEqual(client.session.calls,1)

    async def test_request_cutoff_keeps_cached_unit_for_offline_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'archive.sqlite3'
            crawler=NarvanCrawler(db=path,max_requests=1)
            try:
                store=crawler._store()
                store.add_url(DETAIL,'domestic')
                store.add_url('https://narvanecotour.com/shiraz-tour/','domestic')
                row=store.db.execute('SELECT id FROM units WHERE url=?',(DETAIL,)).fetchone()
                store.save(row['id'],{'version':'narvan-dom-3'},'2026-10-14T12:00:00+00:00')
                crawler.client.requests=1;crawler.client.started=time.monotonic()
                online=[r async for r in crawler.discover_tours(CrawlScope(archive_only=False))]
                self.assertEqual(online,[])
                self.assertTrue(crawler.coverage()['request_budget_exhausted'])
            finally:await crawler.aclose()
            crawler=NarvanCrawler(db=path,max_requests=1)
            try:
                archived=[r async for r in crawler.discover_tours(CrawlScope(archive_only=True))]
                self.assertEqual([r.source_url for r in archived],[DETAIL])
            finally:await crawler.aclose()


if __name__=='__main__':unittest.main()
