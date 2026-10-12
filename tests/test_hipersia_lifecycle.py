"""Behavioral acceptance for bounded work, durable staging and offline upgrades."""
import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from tests.test_hipersia import fixture, seed_archive
from travel_crawlers.agencies.hipersia.config import ORIGIN, SEEDS
from travel_crawlers.agencies.hipersia.crawl import CollectionLimits, PublicHTTP, collect
from travel_crawlers.agencies.hipersia.extract import MAX_DEPTH, MAX_NODES, Tree, parse_listing
from travel_crawlers.agencies.hipersia.store import Store, writer_lock
from travel_crawlers.domain import CrawlBudget


class Response:
    def __init__(self, body, *, status=200, headers=None, hold=None):
        self.body = body.encode()
        self.status, self.headers = status, headers or {'Content-Type': 'text/html'}
        self.content, self.hold = self, hold

    async def __aenter__(self):
        if self.hold:
            await self.hold.wait()
        return self

    async def __aexit__(self, *_):
        pass

    async def iter_chunked(self, size):
        for i in range(0, len(self.body), size):
            await asyncio.sleep(0)
            yield self.body[i:i + size]


class Session:
    def __init__(self, **kwargs):
        self.connector = kwargs['connector']
        self.calls, self.closed = [], False
        self.listing = fixture('listing-5.html')
        self.hold = None
        self.pages = {}

    def get(self, url, **kwargs):
        self.calls.append(url)
        if url.endswith('/robots.txt'):
            return Response('User-agent: *\nDisallow: /rasa')
        if '/servicelist' in url:
            return Response(self.pages.get(url, self.listing))
        sid = url.rsplit('/', 1)[1]
        return Response(fixture('detail-90907.html').replace('90907', sid), hold=self.hold)

    async def close(self):
        self.closed = True
        await self.connector.close()


class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'archive.sqlite3'
        self.sessions = []

        def factory(**kwargs):
            s = Session(**kwargs)
            self.sessions.append(s)
            return s
        self.factory_patch = patch('travel_crawlers.agencies.hipersia.crawl.aiohttp.ClientSession', side_effect=factory)
        self.pacer_patch = patch('travel_crawlers.agencies.hipersia.crawl.Pacer.wait', new=AsyncMock())
        self.factory_patch.start()
        self.pacer_patch.start()

    async def asyncTearDown(self):
        self.factory_patch.stop()
        self.pacer_patch.stop()
        self.temp.cleanup()

    async def run_collect(self, **kwargs):
        return await collect(self.path, seeds=[SEEDS[0]], **kwargs)

    async def test_request_cutoff_resume_and_idle_have_no_client_or_refetch(self):
        first = await self.run_collect(limits=CollectionLimits(max_requests=2))
        self.assertEqual(first['metrics']['requests'], 2)
        self.assertTrue(first['collection_budget_exhausted'])
        self.assertEqual(first['failed'], 0)
        self.assertEqual(first['saved'], 0)
        self.assertEqual(first['lists'][0]['completeness'], 'complete')
        self.assertTrue(self.sessions[0].closed)
        with Store(self.path, readonly=True) as store:
            self.assertEqual(store.status()['details'], {'pending': 6})
        second = await self.run_collect()
        self.assertEqual((second['saved'], second['metrics']['requests']), (6, 7))
        self.assertTrue(second['lists'][0]['cached'])
        self.assertNotIn(SEEDS[0], self.sessions[1].calls)
        self.assertEqual(second['metrics']['clients_created'], second['metrics']['clients_closed'])
        self.assertLessEqual(second['metrics']['max_concurrency'], 2)
        third = await self.run_collect()
        self.assertEqual(third['completeness'], 'complete')
        self.assertEqual((third['saved'], third['skipped'], third['metrics']['requests']), (0, 6, 0))
        self.assertEqual(third['metrics']['clients_created'], 0)
        self.assertEqual(len(self.sessions), 2)

    async def test_persisted_page_resume_and_atomic_membership(self):
        second_url = SEEDS[0] + '&page=2'
        root = fixture('listing-5.html').replace('6 رکورد یافت شد', '12 رکورد یافت شد') + f'<a href="{second_url}">next</a>'
        # Configure fixtures at creation; simulate interrupted first page discovery.
        self.factory_patch.stop()
        def factory(**kwargs):
            s = Session(**kwargs)
            s.listing = root
            body = fixture('listing-5.html').replace('6 رکورد یافت شد', '12 رکورد یافت شد')
            facts, _ = parse_listing(body, SEEDS[0])
            for card in facts['cards']:
                body = body.replace(card['service_id'], '8' + card['service_id'])
            s.pages[second_url] = body
            self.sessions.append(s)
            return s
        self.factory_patch = patch('travel_crawlers.agencies.hipersia.crawl.aiohttp.ClientSession', side_effect=factory)
        self.factory_patch.start()
        first = await self.run_collect(limits=CollectionLimits(max_requests=2))
        self.assertEqual(first['lists'][0]['pending_pages'], 1)
        with Store(self.path, readonly=True) as store:
            self.assertEqual(store.status()['visible_tours'], 0)
        resumed = await self.run_collect(limits=CollectionLimits(max_requests=2))
        self.assertNotIn(SEEDS[0], self.sessions[-1].calls)
        self.assertIn(second_url, self.sessions[-1].calls)
        self.assertEqual(resumed['lists'][0]['completeness'], 'complete')
        with Store(self.path, readonly=True) as store:
            self.assertEqual(store.status()['visible_tours'], 12)

    async def test_refresh_drift_does_not_change_committed_membership(self):
        await self.run_collect()
        with Store(self.path, readonly=True) as store:
            before = [tuple(r) for r in store.db.execute('SELECT * FROM members ORDER BY service_id')]
        def broken(**kwargs):
            s = Session(**kwargs)
            s.listing = '<h1>تور خارجی</h1><section>0 رکورد یافت شد.</section>'
            self.sessions.append(s)
            return s
        self.factory_patch.stop()
        self.factory_patch = patch('travel_crawlers.agencies.hipersia.crawl.aiohttp.ClientSession', side_effect=broken)
        self.factory_patch.start()
        report = await self.run_collect(refresh=True, budget=CrawlBudget(max_tours=1))
        self.assertEqual(report['lists'][0]['completeness'], 'partial')
        with Store(self.path, readonly=True) as store:
            self.assertEqual(before, [tuple(r) for r in store.db.execute('SELECT * FROM members ORDER BY service_id')])
            self.assertEqual(store.db.execute("SELECT status FROM frontier WHERE seed=?", (SEEDS[0],)).fetchone()[0], 'failed')

    async def test_frontier_admission_cap_leaves_page_retryable(self):
        def paged(**kwargs):
            s = Session(**kwargs)
            s.listing += ''.join(f'<a href="{SEEDS[0]}&page={i}">next</a>' for i in range(2, 5))
            self.sessions.append(s)
            return s
        self.factory_patch.stop()
        self.factory_patch = patch('travel_crawlers.agencies.hipersia.crawl.aiohttp.ClientSession', side_effect=paged)
        self.factory_patch.start()
        report = await self.run_collect(limits=CollectionLimits(max_pending_pages=2))
        self.assertTrue(report['budget_exhausted'])
        with Store(self.path, readonly=True) as store:
            self.assertEqual(store.status()['visible_tours'], 0)
            self.assertEqual(store.db.execute("SELECT status FROM frontier").fetchone()[0], 'pending')
            self.assertEqual(store.db.execute('SELECT COUNT(*) FROM staged_cards').fetchone()[0], 0)

    async def test_deadline_and_cancellation_join_workers_close_client_release_lock(self):
        # Prime discovery without details; subsequent requests block until cancellation.
        await self.run_collect(limits=CollectionLimits(max_requests=2))
        def blocked(**kwargs):
            s = Session(**kwargs)
            s.hold = asyncio.Event()
            self.sessions.append(s)
            return s
        self.factory_patch.stop()
        self.factory_patch = patch('travel_crawlers.agencies.hipersia.crawl.aiohttp.ClientSession', side_effect=blocked)
        self.factory_patch.start()
        report = await self.run_collect(limits=CollectionLimits(operation_seconds=.04))
        self.assertTrue(report['budget_exhausted'])
        self.assertEqual(report['failed'], 0)
        self.assertTrue(self.sessions[-1].closed)
        task = asyncio.create_task(self.run_collect())
        while len(self.sessions) < 3 or len(self.sessions[-1].calls) < 2:
            await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(self.sessions[-1].closed)
        self.assertFalse([t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()])
        with writer_lock(self.path), Store(self.path, readonly=True) as store:
            self.assertEqual(store.status()['details'], {'pending': 6})
            self.assertEqual(store.status()['last_run']['report']['completeness'], 'partial')

    async def test_initial_scope_and_redirects_never_admit_foreign_work(self):
        metrics = {}
        http = PublicHTTP(None, CrawlBudget(), metrics)
        http.robots.parse(['User-agent: *'])
        try:
            with self.assertRaises(ValueError):
                await http.get('https://evil.test/service/90907')
            self.assertFalse(self.sessions)
            session = http.client()
            with patch.object(session, 'get', return_value=Response('', status=302, headers={'Location': 'https://evil.test/service/90907'})):
                with self.assertRaises(ValueError):
                    await http.get(ORIGIN + '/service/90907')
            self.assertEqual(metrics['requests'], 1)
        finally:
            await http.close()

    async def test_source_throttle_long_wait_is_pending_not_early_retry(self):
        http = PublicHTTP(None, CrawlBudget(), {})
        http.robots.parse(['User-agent: *'])
        try:
            session = http.client()
            with patch.object(session, 'get', return_value=Response('', status=429, headers={'Retry-After': '120'})):
                from travel_crawlers.agencies.hipersia.crawl import BudgetStop
                with self.assertRaises(BudgetStop):
                    await http.get(ORIGIN + '/service/90907')
            self.assertEqual(http.metrics['requests'], 1)
        finally:
            await http.close()

    async def test_recognized_empty_refresh_commits_absence_without_erasing_details(self):
        await self.run_collect()
        def empty(**kwargs):
            s = Session(**kwargs)
            s.listing = '<section id="hipersiaListing"><h1>تور خارجی</h1><section>0 رکورد یافت شد.</section></section>'
            self.sessions.append(s)
            return s
        self.factory_patch.stop()
        self.factory_patch = patch('travel_crawlers.agencies.hipersia.crawl.aiohttp.ClientSession', side_effect=empty)
        self.factory_patch.start()
        report = await self.run_collect(refresh=True)
        self.assertEqual(report['completeness'], 'complete')
        self.assertEqual(report['lists'][0]['tours'], 0)
        with Store(self.path, readonly=True) as store:
            self.assertEqual(store.status()['visible_tours'], 0)
            self.assertEqual(store.status()['details'], {'complete': 6})
            self.assertTrue(store.verify()['passed'])


class OfflineTests(unittest.TestCase):
    def test_empty_requires_recognized_structure_and_positive_count_requires_cards(self):
        empty = '<section id="hipersiaListing"><h1>تور خارجی</h1><section>0 رکورد یافت شد.</section></section>'
        facts, saved = parse_listing(empty, SEEDS[0])
        self.assertEqual((facts['total'], facts['cards']), (0, []))
        for body in ('<h1>تور خارجی</h1>', empty.replace('0 رکورد', '1 رکورد'),
                     empty.replace('</section></section>', '<article class="col-12 h-100"><h2>broken</h2></article></section></section>')):
            with self.subTest(body=body), self.assertRaises(ValueError):
                parse_listing(body, SEEDS[0])

    def test_html_complexity_rejected_before_recursive_extraction(self):
        for body in ('<div>' * MAX_DEPTH, '<br>' * (MAX_NODES + 1), 'x' * (2 * 1024 * 1024 + 1)):
            with self.assertRaisesRegex(ValueError, 'cap'):
                Tree(body)

    def test_versioned_reprocessing_is_offline_selective_and_immutable(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'archive.sqlite3'
            seed_archive(path)
            with Store(path) as store:
                original = [tuple(r) for r in store.db.execute('SELECT * FROM snapshots ORDER BY id')]
                self.assertEqual(store.reprocess(), 0)
                with patch('travel_crawlers.agencies.hipersia.store.PARSER_VERSION', 'test-parser-v3'), patch.object(PublicHTTP, 'get', side_effect=AssertionError('offline means no HTTP')):
                    self.assertEqual(store.reprocess(), 6)
                    self.assertEqual(store.reprocess(), 0)
                    self.assertEqual(store.observation('90907')['detail']['parser_version'], 'test-parser-v3')
                self.assertEqual(original, [tuple(r) for r in store.db.execute('SELECT * FROM snapshots ORDER BY id')])
                self.assertTrue(store.verify()['passed'])
                store.db.execute("UPDATE extractions SET facts='{}' WHERE parser_version='test-parser-v3'")
                store.db.commit()
                self.assertFalse(store.verify()['passed'])
