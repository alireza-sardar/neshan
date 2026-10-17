"""Candidate review is distinct from discovery, semantic work and persisted approval."""
import asyncio
import copy
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from travel_crawlers.agencies.dalahoo.normalize import normalize, VERSION
from travel_crawlers.agencies.dalahoo.narratives import fingerprint, review_for
from travel_crawlers.agencies.dalahoo.qualification import Qualification
from travel_crawlers.agencies.dalahoo.store import Store
from travel_crawlers.agencies.dalahoo.provider import DalahooCrawler
from travel_crawlers.agencies.dalahoo.http import SourceError
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import RawTourObservation, TourReference, CrawlScope, CrawlBudget, TourFilters
from travel_crawlers.service import TourQueryService

ROOT=Path(__file__).parent/'fixtures/dalahoo'

def raw(id):
    r=json.loads((ROOT/'narratives'/f'{id}.json').read_text())
    return RawTourObservation(reference=TourReference(id=f'dalahoo:{id}',agency_id='dalahoo',source_key=str(id),source_url=r['source_url'],source_kind='detail_page'),observed_at=r['observed_at'],payload={'detail':r['payload'],'listing':r['listing'],'listing_at':r['listing_at']})

def bundle(id):
    r=raw(id);return normalize(r,now=datetime.fromisoformat(r.observed_at))

class Readings(unittest.TestCase):
    def test_every_new_review_has_traceable_complete_fixture(self):
        manifest=json.loads((ROOT/'qualification-manifest.json').read_text())
        self.assertEqual(len(manifest),49)
        for m in manifest:
            with self.subTest(id=m['id']):
                file=ROOT/m['file'];self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),m['fixture_sha256'])
                r=raw(m['id']);self.assertEqual(fingerprint(r.payload['detail']),m['program_sha256'])
                b=normalize(r,now=datetime.fromisoformat(r.observed_at))
                self.assertTrue(b.product.route_order_known)
                self.assertNotIn('needs_semantic_review',b.product.extra_attributes['qualification'])

    def test_boarding_alternatives_own_locations_times_rates_and_departures(self):
        b=bundle(33426)
        self.assertTrue(b.product.currently_offered)
        self.assertEqual([o.origin.city for o in b.offers],['تهران','کرج'])
        self.assertEqual([d.start_datetime[-14:] for d in b.departures],['05:00:00+03:30','05:45:00+03:30'])
        self.assertNotIn('کرج',[s.name for s in b.product.destination_stops])
        self.assertEqual([o.departure_ids for o in b.offers],[[d.id] for d in b.departures])
        self.assertEqual([o.price_lines[0].offer_id for o in b.offers],[o.id for o in b.offers])
        self.assertEqual([o.price_lines[0].components[0].amount_decimal for o in b.offers],['27000000']*2)
        for o,t in zip(b.offers,b.transport_options):
            self.assertEqual(o.transport_option_id,t.id);self.assertEqual(t.segments[0].origin,o.origin)
        r=raw(33426)
        for g in r.payload['detail']['glance']:
            if g['label']=='زمان حرکت':g['value']=g['value'].replace('کرج: 5:45','زمان حضور')
        x=normalize(r,now=datetime.fromisoformat(r.observed_at))
        self.assertIsNone(x.departures[1].start_datetime)

    def test_optional_stops_returns_and_urban_endpoints_preserved(self):
        b=bundle(33453);self.assertNotIn('آبگرم بلیران',[s.name for s in b.product.destination_stops])
        self.assertIn('آبگرم بلیران',[s.name for s in bundle(33581).product.destination_stops])
        self.assertEqual([s.name for s in bundle(33459).product.destination_stops],['آهار','آبشار شکرآب','آهار'])
        b=bundle(33472);self.assertEqual(b.product.destination_stops[-1].name,'خانه تاریخی صدراعظم')
        self.assertEqual(b.transport_options[0].segments[0].mode,'walking');self.assertIsNone(b.product.return_destination)
        b=bundle(33488);self.assertEqual([s.mode for s in b.transport_options[0].segments],['walking','bus'])

    def test_movies_are_onsite_not_story_geography_and_detect_drift(self):
        b=bundle(33517);self.assertTrue(b.product.currently_offered)
        self.assertEqual([s.name for s in b.product.destination_stops],['پردیس سینمایی هدیش مال'])
        self.assertFalse(b.transport_options);self.assertFalse(b.hotels)
        self.assertEqual(b.product.extra_attributes['transport_applicability'],'not_applicable_onsite')
        r=raw(33517);r.payload['detail']['sections'][0]['text']+=' سپس به مکان دیگری می رویم.'
        self.assertIsNone(review_for(r.payload['detail']))
        self.assertIn('needs_semantic_review',normalize(r,now=datetime.fromisoformat(r.observed_at)).product.extra_attributes['qualification'])
        self.assertFalse(bundle(33543).product.currently_offered)
        self.assertIn('source_conflict_onsite_venue',bundle(33543).product.extra_attributes['qualification'])

    def test_free_is_known_zero_not_unannounced_price(self):
        b=bundle(33606);self.assertTrue(b.product.currently_offered)
        comp=b.offers[0].price_lines[0].components[0]
        self.assertEqual(comp.amount_decimal,'0');self.assertEqual(comp.original_amount_text,'رایگان')
        self.assertEqual(comp.amount_status,'known');self.assertEqual(b.transport_options[0].segments[0].mode,'walking')
        r=raw(33606);r.payload['detail']['booking']['per_person']='هزینه سفر به زودی اعلام می گردد.'
        self.assertIn('incomplete_or_unqualified_price',normalize(r,now=datetime.fromisoformat(r.observed_at)).product.extra_attributes['qualification'])

    def test_persisted_origin_filter_has_only_owned_offers(self):
        with tempfile.TemporaryDirectory() as tmp,TourCatalog(Path(tmp)/'catalog.sqlite3') as c:
            c.save_bundle(bundle(33426))
            # This assertion concerns offer ownership, independent of the
            # fixture departure's age at the wall clock.
            result=TourQueryService(c).search_tours(TourFilters(agency_id='dalahoo',origin='کرج',include_expired=True))
            self.assertEqual(result['total'],1)
            self.assertEqual(result['results'][0]['matching_offer_ids'],[bundle(33426).offers[1].id])
            self.assertEqual(result['results'][0]['departure_options'][0]['id'],bundle(33426).departures[1].id)
            self.assertEqual([o.origin.city for o in TourQueryService(c).get_offers('dalahoo:33426',TourFilters(origin='کرج',include_expired=True))],['کرج'])
            self.assertEqual(c.get_tour('dalahoo:33426').offers[1].origin.city,'کرج')
            self.assertEqual(len(c.get_tour('dalahoo:33426').offers),2)

class Decisions(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.s=Store(Path(self.tmp.name)/'archive.sqlite3');self.addCleanup(self.s.close)
        self.r=raw(33426);self.at=self.r.observed_at;self.now=datetime.fromisoformat(self.at)
        self.s.commit_listings({'33426':self.r.payload['listing']},self.at)
        self.s.save('33426',self.r.payload['detail'],self.at)
        self.q=Qualification(self.s,VERSION)

    def record(self,b):
        with patch('travel_crawlers.agencies.dalahoo.qualification.utc',return_value=self.at):self.q.record('33426',b)

    def test_crash_before_catalog_write_stays_due_then_version_age_membership_change(self):
        self.record(bundle(33426));self.assertTrue(self.q.due(self.s.get('33426'),now=self.now))
        self.q.persisted('33426');self.assertFalse(self.q.due(self.s.get('33426'),now=self.now))
        self.assertTrue(Qualification(self.s,VERSION+'-next').due(self.s.get('33426'),now=self.now))
        self.assertTrue(self.q.due(self.s.get('33426'),now=self.now+timedelta(days=2)))
        changed=copy.deepcopy(self.r.payload['listing']);changed['text']+=' تکمیل ظرفیت'
        self.s.commit_listings({'33426':changed},self.at)
        self.assertTrue(self.q.due(self.s.get('33426'),now=self.now))

    def test_source_rejection_and_pending_semantics_are_distinct(self):
        r=self.r.model_copy(deep=True);r.payload['detail']['program'][0]['text']+=' مکان جدید'
        self.record(normalize(r,now=self.now));self.assertEqual(self.q.decision('33426')['status'],'pending_review')
        r.payload['detail']['booking']['enabled']=False
        self.record(normalize(r,now=self.now));self.assertEqual(self.q.decision('33426')['status'],'rejected')
        r=self.r.model_copy(deep=True);r.payload['detail']['booking']['per_person']='هزینه سفر به زودی اعلام می گردد.'
        self.record(normalize(r,now=self.now));self.assertEqual(self.q.decision('33426')['status'],'source_incomplete')
        self.q.persisted('33426');self.assertTrue(self.q.summary(now=self.now)['complete'])

    def test_failed_attempt_not_completed_cohort_and_force_retry(self):
        with patch('travel_crawlers.agencies.dalahoo.qualification.utc',return_value=self.at):self.q.record('33426',error='SourceError')
        self.assertFalse(self.q.due(self.s.get('33426'),now=self.now))
        self.assertTrue(self.q.due(self.s.get('33426'),force=True,now=self.now))
        summary=self.q.summary(now=self.now)
        self.assertEqual(summary['states'],{'failed':1});self.assertFalse(summary['complete'])

    def test_fresh_sitemap_only_detail_is_not_stale_or_endlessly_due(self):
        r=self.r.model_copy(deep=True)
        r.payload['listing']=None;r.payload['listing_at']=None
        self.s.commit_listings({},self.at)
        b=normalize(r,now=self.now)
        self.assertIn('no_matching_primary_listing',b.product.extra_attributes['qualification'])
        self.assertNotIn('stale_or_unverified_capture',b.product.extra_attributes['qualification'])
        self.record(b);self.q.persisted('33426')
        self.assertEqual(self.q.decision('33426')['status'],'source_incomplete')
        self.assertFalse(self.q.due(self.s.get('33426'),now=self.now))

    def test_legacy_retired_marker_reconciliation_preserves_response_evidence(self):
        from travel_crawlers.agencies.dalahoo.http import RetiredTrip
        self.q.retired('33426',RetiredTrip('https://dalahoo.com/destination.cfm?loc=2&id=18946',301))
        before=tuple(self.s.db.execute('SELECT * FROM retired_trips').fetchone())
        with self.s.db:
            self.s.db.execute("UPDATE units SET status='failed',error='RetiredTrip'")
            self.s.db.execute('UPDATE qualification SET reasons=?',(json.dumps(['trip_redirected_to_destination']),))
        self.s.close()
        reopened=Store(Path(self.tmp.name)/'archive.sqlite3')
        try:
            self.assertEqual(reopened.get('33426')['status'],'retired')
            self.assertEqual(tuple(reopened.db.execute('SELECT * FROM retired_trips').fetchone()),before)
            self.assertEqual(json.loads(reopened.db.execute('SELECT reasons FROM qualification').fetchone()[0]),['trip_redirected_to_retired_target'])
        finally:reopened.close()

class Resume(unittest.IsolatedAsyncioTestCase):
    async def test_budget_denied_before_request_leaves_candidate_unexamined(self):
        with tempfile.TemporaryDirectory() as tmp,TourCatalog(Path(tmp)/'catalog.sqlite3') as catalog:
            async with DalahooCrawler(db=Path(tmp)/'archive.sqlite3',qualify=True) as c:
                c.archive_only=False
                r=raw(33426);c._store().commit_listings({'33426':r.payload['listing']},datetime.now(timezone.utc).isoformat())
                with patch.object(c,'refresh',return_value=None),patch.object(c.client,'get',side_effect=SourceError('operation_budget_exhausted')):
                    events=[e async for e in c.crawl(catalog,CrawlScope(archive_only=False),CrawlBudget(max_tours=1))]
                coverage=events[-1].coverage['qualification']
                self.assertEqual(coverage['examined'],0);self.assertEqual(coverage['unexamined'],1)
                self.assertFalse(coverage['complete']);self.assertEqual(c.store.get('33426')['status'],'pending')
                self.assertIsNone(Qualification(c.store,VERSION).decision('33426'))

    async def test_qualified_frontier_progresses_and_library_events_can_acknowledge_persistence(self):
        with tempfile.TemporaryDirectory() as tmp,TourCatalog(Path(tmp)/'catalog.sqlite3') as catalog:
            async with DalahooCrawler(db=Path(tmp)/'archive.sqlite3',qualify=True) as c:
                store=c._store()
                now=datetime.now(timezone.utc).isoformat()
                rows={}
                for id in ['33426','33439']:
                    r=raw(id);rows[id]=r.payload['listing']
                store.commit_listings(rows,now)
                for id in rows:store.save(id,raw(id).payload['detail'],now)
                with patch.object(c,'refresh',return_value=None):
                    for expected in ['dalahoo:33426','dalahoo:33439']:
                        events=[]
                        async for e in c.crawl(catalog,CrawlScope(archive_only=False),CrawlBudget(max_tours=1)):
                            events.append(e)
                            if e.kind=='saved':c.catalog_persisted(e.tour_id)
                        self.assertEqual(events[-1].saved,1)
                        self.assertEqual(next(e.tour_id for e in events if e.kind=='saved'),expected)
                    self.assertFalse([r async for r in c.discover_tours(CrawlScope(archive_only=False))])
                    self.assertEqual(c.coverage()['qualification']['catalog_saved'],2)
                self.assertEqual(c.client.requests,0)

class RedirectDecisions(unittest.IsolatedAsyncioTestCase):
    async def test_retired_public_trip_response_never_requests_destination(self):
        from travel_crawlers.agencies.dalahoo.http import Client,RetiredTrip
        class Response:
            status=301;headers={'Location':'destination.cfm?loc=2&id=18946'}
            async def __aenter__(self):return self
            async def __aexit__(self,*exc):pass
        class Session:
            def __init__(self):self.calls=[]
            def get(self,url,**kwargs):self.calls.append(url);return Response()
            async def close(self):pass
        client=Client();client.session=Session()
        with self.assertRaises(RetiredTrip) as caught:
            await client.get('https://dalahoo.com/trip.cfm?id=17743')
        self.assertEqual(client.session.calls,['https://dalahoo.com/trip.cfm?id=17743'])
        self.assertEqual(caught.exception.target,'https://dalahoo.com/destination.cfm?loc=2&id=18946')
        await client.close()

    async def test_retired_is_terminal_examined_without_invented_catalog_bundle(self):
        from travel_crawlers.agencies.dalahoo.http import RetiredTrip
        with tempfile.TemporaryDirectory() as tmp,TourCatalog(Path(tmp)/'catalog.sqlite3') as catalog:
            async with DalahooCrawler(db=Path(tmp)/'archive.sqlite3',qualify=True) as c:
                c.archive_only=False
                c._store().commit_listings({'17743':{'id':'17743','url':'https://dalahoo.com/trip.cfm?id=17743'}},datetime.now(timezone.utc).isoformat())
                with patch.object(c,'refresh',return_value=None),patch.object(c.client,'get',side_effect=RetiredTrip('https://dalahoo.com/destination.cfm?loc=2&id=18946',301)):
                    events=[e async for e in c.crawl(catalog,CrawlScope(archive_only=False),CrawlBudget(max_tours=1))]
                self.assertEqual(events[-1].saved,0)
                self.assertEqual(events[-1].coverage['qualification']['states'],{'retired':1})
                self.assertTrue(events[-1].coverage['qualification']['complete'])
                self.assertIsNone(catalog.get_tour('dalahoo:17743'))
                self.assertIsNone(c._store().get('17743')['raw_gzip'])
                self.assertTrue(c.store.db.execute('select hash from retired_trips').fetchone()[0])

class Costs(unittest.TestCase):
    def test_free_registration_with_additional_ticket_is_partial_not_zero_total(self):
        b=bundle(33672)
        self.assertTrue(b.product.currently_offered)
        o=b.offers[0];self.assertEqual(o.price_completeness,'partial')
        self.assertEqual(o.price_kind,'indicative')
        self.assertEqual(o.price_lines[0].components[0].amount_decimal,'0')
        self.assertEqual(o.price_components[0].amount_status,'unpriced')
        self.assertTrue(o.price_components[0].mandatory)
        self.assertFalse(o.price_components[0].included_in_displayed_total)
        self.assertIn('بلیط سینما',o.price_components[0].conditions)

    def test_contestant_credit_and_prize_do_not_change_fare(self):
        o=bundle(33673).offers[0]
        self.assertEqual(o.price_lines[0].components[0].amount_decimal,'15000000')
        self.assertEqual(o.extra_attributes['included_credit']['amount_decimal'],'5000000')
        self.assertFalse(o.price_components)
        self.assertIn('noncontestant',o.extra_attributes['price_basis_context'])

class TransportBounds(unittest.IsolatedAsyncioTestCase):
    async def test_four_slots_overlap_but_fifth_waits_and_budget_pacing_is_shared(self):
        from travel_crawlers.agencies.dalahoo.http import Client
        import time
        release=asyncio.Event();two=asyncio.Event()
        class Content:
            async def iter_chunked(self,size):yield b'<html></html>'
        class Response:
            status=200;content_type='text/html';charset='utf-8';headers={};content=Content()
            async def __aenter__(self):
                session.active+=1;session.peak=max(session.peak,session.active)
                if session.active==4:two.set()
                await release.wait();return self
            async def __aexit__(self,*exc):session.active-=1
        class Session:
            active=peak=0
            def __init__(self):self.starts=[]
            def get(self,url,**kw):self.starts.append(time.monotonic());return Response()
            async def close(self):pass
        session=Session();client=Client(concurrency=4,max_requests=4);client.session=session
        tasks=[asyncio.create_task(client.get(f'https://dalahoo.com/trip.cfm?id={i}')) for i in (1,2,3,4,5)]
        try:
            await asyncio.wait_for(two.wait(),5)
            self.assertEqual(len(session.starts),4);self.assertEqual(session.peak,4)
            self.assertTrue(all(b-a>=.79 for a,b in zip(session.starts,session.starts[1:])))
            release.set();results=await asyncio.gather(*tasks,return_exceptions=True)
            self.assertEqual(sum(isinstance(r,SourceError) for r in results),1)
            self.assertEqual(str(results[4]),'operation_budget_exhausted')
            self.assertEqual(client.requests,4);self.assertEqual(len(session.starts),4)
            self.assertEqual(client.metrics()['pool_limit'],4)
            self.assertEqual(client.metrics()['peak_active_requests'],4)
            self.assertEqual(client.active_requests,0)
        finally:
            release.set();await asyncio.gather(*tasks,return_exceptions=True);await client.close()

if __name__=='__main__':unittest.main()
