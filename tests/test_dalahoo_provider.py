"""Reproducible Dalahoo source ownership, safety, archive and shared-contract acceptance."""
import asyncio
import contextlib
import copy
import hashlib
import io
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch, AsyncMock
from types import SimpleNamespace

from travel_crawlers.agencies.dalahoo.extract import detail, listing, public_fixture_html
from travel_crawlers.agencies.dalahoo.normalize import normalize
from travel_crawlers.agencies.dalahoo.provider import DalahooCrawler
from travel_crawlers.agencies.dalahoo.scope import sanitize_groups, request_allowed, public_link, audit_url, browser_guard
from travel_crawlers.agencies.dalahoo.store import Store
from travel_crawlers.agencies.dalahoo.http import Client, SourceError
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import RawTourObservation, TourReference, CrawlScope, CrawlBudget, TourFilters
from travel_crawlers.service import TourQueryService
from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.search_v2 import UnifiedTours, DetailFilters

FIXTURES=Path(__file__).parent/'fixtures/dalahoo'

def record(id):return json.loads((FIXTURES/f'detail-{id}.json').read_text())

def raw(id=33417):
    r=record(id);cards=[]
    for f in FIXTURES.glob('listing-*.json'):
        listing_record=json.loads(f.read_text())
        cards.extend({**c,'listing_urls':[listing_record['source_url']]} for c in listing_record['payload'] if c['id']==str(id))
    return RawTourObservation(reference=TourReference(id=f'dalahoo:{id}',agency_id='dalahoo',source_url=r['source_url'],source_kind='detail_page',source_key=str(id)),
        observed_at=r['observed_at'],payload={'detail':r['payload'],'listing':cards[0] if cards else None,'listing_at':r['observed_at']})

def bundle(id=33417):
    r=raw(id);return normalize(r,now=datetime.fromisoformat(r.observed_at))

class SafetyTests(unittest.TestCase):
    def test_all_diagnostic_values_use_public_allowlists(self):
        groups={'cards':[{'text':'Tour','links':['trip.cfm?id=1&token=PRIVATE','trip.cfm?id=PRIVATE','trip.cfm?id=1#fragment','//outside.test/private']}],
            'forms':[{'id':'information_form','method':'post','action':'trip_order.cfm?id=1&email=PRIVATE'}, {'id':'account','action':'private'}],
            'controls':[{'id':'p_select','options':[{'text':'reserve','value':'3'},{'text':'private','value':'SECRET_VALUE'}]},
                        {'id':'private','options':[{'text':'private','value':'PRIVATE'}]}]}
        safe=sanitize_groups(groups,'https://dalahoo.com/')
        self.assertEqual(safe['cards'][0]['links'],['https://dalahoo.com/trip.cfm?id=1'])
        self.assertIsNone(safe['forms'][0]['action'])
        self.assertEqual(safe['controls'][0]['options'],[{'text':'reserve','value':'3'}])
        self.assertNotIn('PRIVATE',json.dumps(safe));self.assertNotIn('SECRET_VALUE',json.dumps(safe))
        self.assertFalse(audit_url('https://dalahoo.com/trip.cfm?id=PRIVATE'))
        self.assertIsNone(public_link('https://u:p@dalahoo.com/trip.cfm?id=1','https://dalahoo.com/'))

    def test_document_guard_rejects_redirect_before_request(self):
        self.assertTrue(request_allowed('GET','https://dalahoo.com/trip.cfm?id=1','document'))
        for url in ['https://outside.test/','https://dalahoo.com/account.cfm','https://dalahoo.com/trip_order.cfm?id=1']:
            self.assertFalse(request_allowed('GET',url,'document'))
        self.assertFalse(request_allowed('POST','https://dalahoo.com/trip.cfm?id=1','fetch'))
        self.assertFalse(request_allowed('GET','https://dalahoo.com/fumost_aj.cfm','xhr'))

    def test_fixture_markup_omits_unrelated_or_identity_values(self):
        html='''<article class="tour"><div class="tripline"><h1>Tour</h1>کد: 1</div>
        <section class="some"><input value="PRIVATE_INPUT"><div class="review">PRIVATE_REVIEW</div>Public</section>
        <section class="some">شماره شبا PRIVATE_BANK</section><script>PRIVATE_SCRIPT</script>
        <form id="information_form" action="trip_order.cfm?id=1"><select id="p_select"><option value="3">رزرو</option></select>
        <input name="email" value="PRIVATE_EMAIL"><input type="submit"></form></article>'''
        safe=public_fixture_html(html,'https://dalahoo.com/trip.cfm?id=1')
        self.assertNotIn('PRIVATE_',safe);self.assertIn('trip_order.cfm?id=1',safe)

class BrowserGuardTests(unittest.IsolatedAsyncioTestCase):
    def route(self, *, url='https://dalahoo.com/trip.cfm?id=1', status=200, body=b'public', kind='document'):
        response=SimpleNamespace(status=status,body=AsyncMock(return_value=body),dispose=AsyncMock())
        return SimpleNamespace(request=SimpleNamespace(method='GET',url=url,resource_type=kind),
                               fetch=AsyncMock(return_value=response),abort=AsyncMock(),
                               continue_=AsyncMock(),fulfill=AsyncMock()),response

    async def test_redirect_is_aborted_without_fulfillment_or_automatic_follow(self):
        for status in (301,302,303,307,308):
            route,response=self.route(status=status)
            await browser_guard(route)
            route.fetch.assert_awaited_once_with(max_redirects=0,max_retries=0,timeout=30000)
            route.abort.assert_awaited_once();route.fulfill.assert_not_awaited()
            route.continue_.assert_not_awaited();response.body.assert_not_awaited()
            response.dispose.assert_awaited_once()

    async def test_scope_rejection_happens_before_fetch(self):
        route,response=self.route(url='https://outside.test/private')
        await browser_guard(route)
        route.abort.assert_awaited_once();route.fetch.assert_not_awaited()
        response.dispose.assert_not_awaited();route.continue_.assert_not_awaited()

    async def test_public_response_and_oversize_cleanup(self):
        route,response=self.route()
        await browser_guard(route)
        route.fulfill.assert_awaited_once_with(response=response,body=b'public')
        response.dispose.assert_awaited_once();route.continue_.assert_not_awaited()
        route,response=self.route(body=b'x'*(4*1024*1024+1),kind='xhr')
        await browser_guard(route)
        route.abort.assert_awaited_once();route.fulfill.assert_not_awaited()
        response.dispose.assert_awaited_once()

class NormalizationTests(unittest.TestCase):
    def test_manifest_checksums_and_safe_actual_markup_reproduce_groups(self):
        manifest=json.loads((FIXTURES/'manifest.json').read_text())
        self.assertEqual(len(manifest),12)
        for m in manifest:
            self.assertEqual(hashlib.sha256((FIXTURES/m['file']).read_bytes()).hexdigest(),m['fixture_sha256'])
            html=(FIXTURES/m['html_file']).read_text()
            self.assertEqual(hashlib.sha256(html.encode()).hexdigest(),m['html_sha256'])
            expected=json.loads((FIXTURES/m['file']).read_text())['payload']
            actual=(detail if m['file'].startswith('detail') else listing)(html,m['source_url'])
            if isinstance(actual,dict):
                actual.pop('source_sha256');expected.pop('source_sha256')
                # Historical parsed fixtures predate the additive display boundaries.
                self.assertEqual(actual['version'],'dalahoo-dom-3')
                actual['version']=expected['version']
                for day in actual['program']:
                    for part in day['parts']:
                        part.pop('display_lines')
            if isinstance(actual,list):
                # Privacy fixture drops unrelated compare buttons; their label is not a tour fact.
                for c in expected:c['text']=c['text'].replace('مقایسه ','')
            self.assertEqual(actual,expected,m['file'])

    def test_daily_display_lines_preserve_source_fragments_and_review_text(self):
        source=(FIXTURES/'detail-33612.html').read_text()
        parsed=detail(source,'https://dalahoo.com/trip.cfm?id=33612')
        first=parsed['program'][0]['parts'][0]
        self.assertEqual(first['display_lines'],[
            'برای آغاز سفری جذاب به‌ سوی تبریز حرکت می‌کنیم.',
            'اتوبوس',
            'حدود 8 ساعت در وسیله نقلیه',
        ])
        self.assertIn(' = اتوبوس',first['text'])
        self.assertEqual(parsed['program'][0]['text'],record(33612)['payload']['program'][0]['text'])
        self.assertEqual(parsed['program'][1]['parts'][1]['display_lines'],[
            'صبحانه در رستوران توسط دالاهو',
            'ناهار در رستوران توسط گردشگر',
            'شام در رستوران توسط گردشگر',
        ])
        observation=raw(33612)
        observation.payload['detail']=parsed
        normalized=normalize(observation,now=datetime.fromisoformat(observation.observed_at))
        self.assertTrue(normalized.product.currently_offered)
        self.assertIn('حرکت می‌کنیم.\nاتوبوس\nحدود 8 ساعت',normalized.product.itinerary[0].description)
        self.assertNotIn(' = ',normalized.product.itinerary[0].description)
        self.assertIn(' = اتوبوس',normalized.sources[0].raw_payload['program'][0]['text'])
        self.assertEqual(bundle(33612).product.itinerary[0].description,
                         record(33612)['payload']['program'][0]['text'])

    def test_nested_icon_and_all_retained_fixture_words(self):
        nested=detail((FIXTURES/'detail-33374.html').read_text(),
                      'https://dalahoo.com/trip.cfm?id=33374')
        self.assertEqual(nested['program'][0]['parts'][0]['display_lines'],[
            'برای آغاز تور ویتنام این سفر جذاب از تهران به سوی هوشی مین پرواز می‌کنیم.',
            'پرواز',
        ])
        for file in FIXTURES.glob('detail-*.html'):
            parsed=detail(file.read_text(),'https://dalahoo.com/trip.cfm?id='+file.stem.split('-')[1])
            for day in parsed['program']:
                for part in day['parts']:
                    source=re.sub(r'\s+|=', '', part['text'])
                    display=re.sub(r'\s+', '', ''.join(part['display_lines']))
                    self.assertEqual(display,source,file.name)

    def test_literal_equals_without_icon_is_not_stripped(self):
        source=(FIXTURES/'itinerary-separators.html').read_text()
        parsed=detail(source,'https://dalahoo.com/trip.cfm?id=1')
        self.assertEqual(parsed['program'][0]['parts'][0]['display_lines'],[
            '۱ + ۱ = ۲. توضیح',
            'اقامت',
            'پیاده‌روی',
        ])

    def test_qualified_day_offer_has_exact_owned_facts(self):
        b=bundle()
        self.assertTrue(b.product.currently_offered)
        self.assertEqual([s.name for s in b.product.destination_stops],['فیروزکوه','شیرگاه','جنگل برنجستانک','دریاچه برنجستانک'])
        self.assertEqual(b.product.return_destination.name,'تهران')
        self.assertEqual(b.offers[0].origin.name,'میدان آرژانتین، بالاتر از فروشگاه شهروند')
        self.assertEqual(b.departures[0].start.iso_date,'2026-10-16')
        self.assertEqual(b.departures[0].start_datetime,'2026-10-16T04:30:00+03:30')
        self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'35000000')
        self.assertEqual(b.offers[0].price_lines[0].charge_basis,'per_person')
        self.assertTrue(b.offers[0].requires_confirmation)
        self.assertIsNone(b.departures[0].remaining_capacity)
        self.assertEqual(b.product.duration.nights,0)
        self.assertFalse(b.hotels)

    def test_event_stays_at_actual_venue_and_credit_is_not_added(self):
        b=bundle(33617)
        self.assertTrue(b.product.currently_offered)
        self.assertEqual([s.name for s in b.product.destination_stops],['خانه تاریخی صدراعظم'])
        self.assertEqual(b.offers[0].origin.city,'تهران')
        self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'34000000')
        self.assertEqual(len(b.offers[0].price_lines),1)
        self.assertFalse(b.transport_options)
        self.assertIn('۱٫۵ میلیون تومان',b.product.description)

    def test_rendered_venue_aliases_and_all_day_activity_blocks(self):
        r=raw(33617)
        mapping={'محل حرکت':'محل برگزاری','زمان حرکت':'شروع پذیرش','زمان بازگشت':'پایان برنامه'}
        for g in r.payload['detail']['glance']:
            g['label']=mapping.get(g['label'],g['label'])
            if g['label']=='محل برگزاری':g['value']='خانه تاریخی صدراعظم؛ کمتر از ۱۰ دقیقه پیاده روی از مترو امام خمینی'
        b=normalize(r,now=datetime.fromisoformat(r.observed_at))
        self.assertTrue(b.product.currently_offered)
        self.assertEqual(b.offers[0].origin.name,'خانه تاریخی صدراعظم')
        self.assertIn('کمتر از ۱۰ دقیقه',b.offers[0].origin.address)
        self.assertEqual(b.departures[0].start_datetime,'2026-10-20T19:00:00+03:30')
        d=record(33612)['payload']
        self.assertTrue(any(len(p['parts'])>1 for p in d['program']))
        for day in d['program']:
            self.assertEqual(day['text'],'\n'.join(p['text'] for p in day['parts']))

    def test_overnight_hotel_and_fractional_days_do_not_round_or_duplicate(self):
        b=bundle(33612)
        self.assertIsNone(b.product.duration.days)
        self.assertEqual(b.product.extra_attributes['fractional_days'],'3.5')
        self.assertEqual(b.product.duration.nights,3)
        self.assertEqual(len(b.hotels),1)
        self.assertEqual(b.hotels[0].name,'ایل گلی تبریز')
        self.assertEqual(b.hotels[0].star_rating,5)
        self.assertEqual(b.accommodation_options[0].stay_items[0].nights,2)
        self.assertEqual(b.offers[0].accommodation_option_id,b.accommodation_options[0].id)
        self.assertEqual(len(b.offers[0].price_lines),1)
        self.assertTrue(b.product.currently_offered)

    def test_foreign_shared_rates_keep_all_hotel_members_and_partial_price(self):
        b=bundle(33375)
        self.assertEqual([h.name for h in b.hotels],['هتل Yeniceri City','هتل Tonoz Beach','هتل Highclere','هتل Belinda','هتل Yonca','هتل Falcon'])
        self.assertEqual([s.nights for s in b.accommodation_options[0].stay_items],[1,1,1,2,1,1])
        self.assertEqual(b.offers[0].price_completeness,'partial')
        self.assertEqual(b.offers[0].accommodation_option_id,b.accommodation_options[0].id)
        self.assertEqual([l.components[0].amount_decimal for l in b.offers[0].price_lines],['1000','1400','950',None,None])
        self.assertEqual(b.offers[0].price_components[0].amount_decimal,'700000000')
        self.assertIsNone(b.departures[0].start_datetime)
        self.assertTrue(b.product.route_order_known)
        self.assertTrue(b.product.currently_offered)

    def test_partial_group_never_borrows_a_hotel(self):
        r=raw(33375);r.payload['detail']['hotel_group']['members'].pop()
        b=normalize(r,now=datetime.fromisoformat(r.observed_at))
        self.assertIsNone(b.offers[0].accommodation_option_id)
        self.assertFalse(b.hotels)
        self.assertEqual(len(b.offers[0].price_lines),5)

    def test_repeated_hotel_names_remain_distinct_members(self):
        r=raw(33375);members=r.payload['detail']['hotel_group']['members'];members[1]['name']=members[0]['name']
        b=normalize(r,now=datetime.fromisoformat(r.observed_at))
        self.assertEqual(len(b.hotels),6)
        self.assertNotEqual(b.hotels[0].id,b.hotels[1].id)
        self.assertNotEqual(b.hotels[0].location.city,b.hotels[1].location.city)

    def test_positive_gates_and_negative_overrides(self):
        for id in [33372,31359,19260]:self.assertFalse(bundle(id).product.currently_offered,id)
        # The Dolab walking program now has a complete source-owned review.
        self.assertTrue(bundle(33670).product.currently_offered)
        for mutation in ['disabled','soldout','stale','future_capture','unknown_route','no_listing','yearless','mixed_fare','date_conflict','closed_card']:
            r=raw();now=datetime.fromisoformat(r.observed_at)
            if mutation=='mixed_fare':r.payload['detail']['booking']['per_person']+=' + 10 دلار'
            if mutation=='date_conflict':r.payload['detail']['program'][0]['date']='1405/07/25'
            if mutation=='closed_card':r.payload['listing']['text']+=' تکمیل ظرفیت'
            if mutation=='disabled':r.payload['detail']['booking']['enabled']=False
            if mutation=='soldout':r.payload['detail']['primary']+=' تکمیل ظرفیت'
            if mutation=='stale':now+=timedelta(days=2)
            if mutation=='future_capture':now-=timedelta(seconds=1)
            if mutation=='unknown_route':r.payload['detail']['program'][0]['text']+=' سپس به مقصد جدید می رویم.'
            if mutation=='no_listing':r.payload['listing']=None
            if mutation=='yearless':
                for g in r.payload['detail']['glance']:
                    if g['label']=='زمان حرکت':g['value']='24 مهر ساعت 04:30'
            self.assertFalse(normalize(r,now=now).product.currently_offered,mutation)

    def test_persisted_relationships_search_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmp, TourCatalog(Path(tmp)/'catalog.sqlite3') as catalog:
            for id in [33417,33375,33612]:catalog.save_bundle(bundle(id))
            saved=catalog.get_tour('dalahoo:33375')
            self.assertEqual(saved.offers[0].accommodation_option_id,saved.accommodation_options[0].id)
            rows=catalog.db.execute("SELECT hotel_name,price_line_id FROM offer_rate_context WHERE tour_id='dalahoo:33375'").fetchall()
            self.assertEqual(len(rows),30)
            self.assertTrue(catalog.get_evidence(saved.hotels[0].id,'name'))
            service=TourQueryService(catalog)
            with patch('travel_crawlers.service.datetime',wraps=datetime) as clock:
                clock.now.return_value=datetime(2026,10,12,12,tzinfo=timezone.utc)
                result=service.search_tours(TourFilters(agency_id='dalahoo',destination='شیرگاه',transport_mode='bus'))
                self.assertEqual([r['tour_id'] for r in result['results']],['dalahoo:33417'])
                self.assertEqual(service.search_tours(TourFilters(agency_id='dalahoo'))['total'],3)
                clock.now.return_value=datetime(2026,10,14,12,tzinfo=timezone.utc)
                self.assertEqual(service.search_tours(TourFilters(agency_id='dalahoo'))['total'],2)

    def test_schema_drift_and_identity_fail_closed(self):
        with self.assertRaises(ValueError):listing('<h1>unknown</h1>','https://dalahoo.com/tourlist.cfm?type=2')
        with self.assertRaises(ValueError):detail('<h1>unknown</h1>','https://dalahoo.com/trip.cfm?id=1')
        self.assertEqual(listing('<p>در حال حاضر توری برای اجرا وجود ندارد.</p>','https://dalahoo.com/tourlist.cfm?type=2'),[])

class ItineraryDetailTests(unittest.IsolatedAsyncioTestCase):
    async def test_v2_detail_exposes_lines_without_changing_source_evidence(self):
        observation=raw(33612)
        observation.payload['detail']=detail((FIXTURES/'detail-33612.html').read_text(),observation.reference.source_url)
        at='2026-10-12T12:00:00+00:00'
        observation.observed_at=at
        observation.payload['listing_at']=at
        normalized=normalize(observation,now=datetime.fromisoformat(at))
        self.assertTrue(normalized.product.currently_offered)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'catalog.sqlite3'
            with TourCatalog(path) as catalog:
                catalog.save_bundle(normalized)
            result=await UnifiedTours(path,clock=lambda:datetime.fromisoformat(at).timestamp()).detail(
                normalized.product.id,DetailFilters())
        self.assertIsNotNone(result)
        self.assertEqual(result['itinerary_days'][0]['description'].splitlines()[:3],[
            'برای آغاز سفری جذاب به‌ سوی تبریز حرکت می‌کنیم.',
            'اتوبوس',
            'حدود 8 ساعت در وسیله نقلیه',
        ])
        self.assertIn(' = اتوبوس',normalized.sources[0].raw_payload['program'][0]['text'])

class ProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_lazy_identity_help_and_shared_abc(self):
        from travel_crawlers.agencies.dalahoo.cli import main
        from travel_crawlers.registry import create_crawler
        from travel_crawlers.cli import main as dispatch
        with tempfile.TemporaryDirectory() as tmp:
            crawler=DalahooCrawler(db=Path(tmp)/'not-created.sqlite3')
            self.assertIsInstance(crawler,BaseTravelCrawler)
            self.assertEqual(crawler.agency.id,'dalahoo')
            self.assertFalse(crawler.capabilities.dynamic_quotes)
            self.assertFalse(Path(tmp,'not-created.sqlite3').exists())
            with patch('sqlite3.connect',side_effect=AssertionError('Help started DB')),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit):main(['crawl','--help'])
            with patch('sqlite3.connect',side_effect=AssertionError('Identity opened DB')),patch('aiohttp.ClientSession',side_effect=AssertionError('Identity started HTTP')):
                other=create_crawler('dalahoo',archive_db=Path(tmp)/'alias.sqlite3',cdp_url='http://127.0.0.1:9339')
                self.assertEqual(other.agency.id,'dalahoo')
                for command in ['crawl','normalize','status','discover']:
                    with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit):dispatch(['dalahoo',command,'--help'])
            await crawler.aclose()

    async def test_staged_refresh_failure_preserves_membership(self):
        with tempfile.TemporaryDirectory() as tmp:
            async with DalahooCrawler(db=Path(tmp)/'archive.sqlite3') as c:
                store=c._store();r=raw();store.commit_listings({'33417':r.payload['listing']},r.observed_at)
                async def get(url):
                    if 'type=1' in url:return (FIXTURES/'listing-1.html').read_text(),url
                    raise SourceError('network_failed')
                with patch.object(c.client,'get',get),self.assertRaises(SourceError):await c.refresh(CrawlScope(archive_only=False),CrawlBudget())
                self.assertEqual(store.get('33417')['listing_at'],r.observed_at)
                self.assertEqual(store.status()['listed'],1)

    async def test_cutoff_resume_cache_and_normalizer_checkpoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            async with DalahooCrawler(db=Path(tmp)/'archive.sqlite3') as c:
                async def get(url):
                    calls.append(url)
                    if url.endswith(('/robots.txt','/sitemap.xml')):raise SourceError('http_missing')
                    kind='listing-'+url.split('type=')[-1] if 'tourlist' in url else 'detail-'+url.split('id=')[-1]
                    return (FIXTURES/(kind+'.html')).read_text(),url
                with patch.object(c.client,'get',get),TourCatalog(Path(tmp)/'catalog.sqlite3') as catalog:
                    scope=CrawlScope(archive_only=False,urls=[record(i)['source_url'] for i in [33417,33617]])
                    events=[e async for e in c.crawl(catalog,scope,CrawlBudget(max_tours=1))]
                    self.assertEqual(events[-1].saved,1);self.assertTrue(events[-1].coverage['budget_exhausted'])
                    self.assertEqual(c._store().status()['states']['pending'],c._store().status()['units']-1)
                    events=[e async for e in c.crawl(catalog,scope,CrawlBudget(max_tours=2))]
                    self.assertEqual(events[-1].saved,2)
                    self.assertEqual(len([u for u in calls if 'trip.cfm' in u]),2)
                    scope.archive_only=True
                    events=[e async for e in c.crawl(catalog,scope,CrawlBudget(max_tours=2))]
                    self.assertEqual(events[-1].skipped,2)
                    offline=[ref async for ref in c.discover_tours(CrawlScope())]
                    self.assertEqual(len(offline),2)
                    c.normalizer_version='test-changed'
                    events=[e async for e in c.crawl(catalog,scope,CrawlBudget(max_tours=2))]
                    self.assertEqual(events[-1].saved,2)
            self.assertIsNone(c.client.session);self.assertIsNone(c.store)

    async def test_budget_redirect_and_stream_caps(self):
        class Content:
            async def iter_chunked(self,size):yield b'123456'
        class Response:
            status=200;content_type='text/html';charset='utf-8';headers={};content=Content()
            async def __aenter__(self):return self
            async def __aexit__(self,*exc):pass
        class Session:
            def __init__(self,response):self.response=response;self.calls=[];self.closed=False
            def get(self,url,**kw):self.calls.append(url);return self.response
            async def close(self):self.closed=True
        client=Client(max_requests=1,max_bytes=5);session=Session(Response());client.session=session
        with self.assertRaisesRegex(SourceError,'response_byte_limit'):await client.get('https://dalahoo.com/trip.cfm?id=1')
        with self.assertRaisesRegex(SourceError,'operation_budget_exhausted'):await client.get('https://dalahoo.com/trip.cfm?id=1')
        self.assertEqual(len(session.calls),1)
        await client.close();self.assertTrue(session.closed)
        redirect=Response();redirect.status=302;redirect.headers={'Location':'https://outside.test/secret'}
        client=Client();session=Session(redirect);client.session=session
        with self.assertRaisesRegex(SourceError,'out_of_scope_redirect'):await client.get('https://dalahoo.com/trip.cfm?id=1')
        self.assertEqual(len(session.calls),1);await client.close()

if __name__=='__main__':unittest.main()
