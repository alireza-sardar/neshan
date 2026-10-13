"""Graph completeness, bounded failures and candidate/availability separation."""
import gzip
import hashlib
import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
from travel_crawlers.agencies.dalahoo.sitemap import Inventory,parse_xml,robot_roots
from travel_crawlers.agencies.dalahoo.store import Store
from travel_crawlers.agencies.dalahoo.scope import sitemap_link
from travel_crawlers.agencies.dalahoo.http import SourceError,decode_body,Client
from travel_crawlers.agencies.dalahoo.provider import DalahooCrawler
from travel_crawlers.agencies.dalahoo import cli
from travel_crawlers.agencies.dalahoo.normalize import normalize
from travel_crawlers.agencies.dalahoo.extract import listing
from travel_crawlers.domain import CrawlScope,CrawlBudget
from travel_crawlers.catalog import TourCatalog
from tests.test_dalahoo_provider import raw,FIXTURES

BASE='https://dalahoo.com/'
def xml(kind,urls):
    tag='sitemap' if kind=='sitemapindex' else 'url'
    return f'<{kind} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<{tag}><loc>{u}</loc></{tag}>' for u in urls)+f'</{kind}>'

class FakeClient:
    def __init__(self,pages,limit=100):self.pages=pages;self.calls=[];self.limit=limit
    async def get(self,url):
        if len(self.calls)>=self.limit:raise SourceError('operation_budget_exhausted')
        self.calls.append(url)
        result=self.pages.get(url,SourceError('http_missing'))
        if isinstance(result,Exception):raise result
        return result,url

class ParserTests(unittest.TestCase):
    def test_observed_cdp_xml_projection(self):
        manifest=json.loads((FIXTURES/'sitemap-cdp.json').read_text())
        self.assertEqual(len(manifest['rows']),7)
        index,children=parse_xml((FIXTURES/'sitemap-index.xml').read_text())
        self.assertEqual(index,'sitemapindex');self.assertEqual(len(children),6)
        kind,values=parse_xml((FIXTURES/'sitemap-tour.xml').read_text())
        self.assertEqual(kind,'urlset');self.assertEqual(len(values),800)
        record=next(r for r in manifest['rows'] if r['url'].endswith('sitemap_tour.xml'))
        self.assertEqual(hashlib.sha256('\n'.join(sorted(set(values))).encode()).hexdigest(),record['set_sha256'])
        self.assertTrue(all(r['http_cdp_equal'] for r in manifest['rows']))

    def test_xml_and_gzip_bounds(self):
        self.assertEqual(parse_xml(xml('urlset',[BASE+'trip.cfm?id=1']))[1],[BASE+'trip.cfm?id=1'])
        for body in ['<html/>','<!DOCTYPE a [<!ENTITY x "bad">]><urlset/>','<urlset>'+ '<loc>x</loc>'*50001+'</urlset>']:
            with self.assertRaises(ValueError):parse_xml(body)
        zipped=gzip.compress(b'<urlset/>')
        self.assertEqual(decode_body(zipped,BASE+'maps/a.xml.gz',None,100),'<urlset/>')
        self.assertEqual(decode_body(b'<urlset/>',BASE+'maps/a.xml.gz',None,100,already_decoded=True),'<urlset/>')
        with self.assertRaisesRegex(SourceError,'decoded_byte_limit'):decode_body(gzip.compress(b'x'*1000),BASE+'a.xml.gz',None,100)
        with self.assertRaisesRegex(SourceError,'invalid_gzip'):decode_body(zipped[:-2],BASE+'a.xml.gz',None,100)

    def test_declared_scope(self):
        self.assertEqual(robot_roots('User-agent: *\nsItEmAp: /maps/a.xml\nSitemap: /maps/a.xml',BASE),[BASE+'maps/a.xml'])
        for url in ['https://outside.test/a.xml',BASE+'private/a.xml',BASE+'a.xml?token=1','https://[bad',BASE+'a.xml#secret']:
            self.assertIsNone(sitemap_link(url))
        with self.assertRaisesRegex(ValueError,'robots_sitemap_scope'):robot_roots('Sitemap: https://outside.test/a.xml',BASE)

class GraphTests(unittest.IsolatedAsyncioTestCase):
    async def test_cached_detail_still_refreshes_catalog_listing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            async with DalahooCrawler(db=Path(tmp)/'archive.sqlite3',listed_only=True) as crawler:
                card=next(r for r in listing((FIXTURES/'listing-3.html').read_text(),BASE+'tourlist.cfm?type=3')
                          if r['id']=='33417')
                card['listing_urls']=[BASE+'tourlist.cfm?type=3']
                now=datetime.now(timezone.utc)
                times=[(now-timedelta(minutes=2)).isoformat(),(now-timedelta(minutes=1)).isoformat()]
                async def refresh(_scope,_budget):
                    crawler.archive_only=False
                    crawler.discovery_complete=True
                    crawler.discovery_count=1
                    crawler._store().commit_listings({'33417':card},times.pop(0))
                async def get(url):
                    return (FIXTURES/'detail-33417.html').read_text(),url
                with patch.object(crawler,'refresh',refresh),patch.object(crawler.client,'get',get), \
                     TourCatalog(Path(tmp)/'catalog.sqlite3') as catalog:
                    first=[e async for e in crawler.crawl(catalog,CrawlScope(archive_only=False),CrawlBudget())]
                    first_at=catalog.get_tour('dalahoo:33417').product.listing_checked_at
                    second=[e async for e in crawler.crawl(catalog,CrawlScope(archive_only=False),CrawlBudget())]
                    second_at=catalog.get_tour('dalahoo:33417').product.listing_checked_at
                self.assertEqual(first[-1].saved,1)
                self.assertEqual(second[-1].saved,1)
                self.assertGreater(second_at,first_at)
                self.assertEqual(crawler.detail_reused,1)

    async def test_scheduled_scope_uses_only_primary_listings_and_detail_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            async with DalahooCrawler(db=Path(tmp)/'archive.sqlite3',listed_only=True) as crawler:
                calls=[]
                async def get(url):
                    calls.append(url)
                    if 'tourlist.cfm' in url:return (FIXTURES/('listing-'+url.split('type=')[-1]+'.html')).read_text(),url
                    if url.endswith('robots.txt'):return 'User-agent: *\nAllow: /',url
                    if url.endswith('sitemap.xml'):return xml('urlset',[BASE+'trip.cfm?id=31359']),url
                    return (FIXTURES/('detail-'+url.split('id=')[-1]+'.html')).read_text(),url
                with patch.object(crawler.client,'get',get):
                    await crawler.refresh(CrawlScope(archive_only=False),CrawlBudget())
                    refs=[r async for r in crawler.discover_tours(CrawlScope(archive_only=False))]
                    ids={r.source_key for r in refs}
                    self.assertIn('33417',ids)
                    self.assertNotIn('31359',ids)
                    self.assertEqual(len(ids),crawler.discovery_count)
                    ref=next(r for r in refs if r.source_key=='33417')
                    first=await crawler.collect_tour(ref)
                    second=await crawler.collect_tour(ref)
                    self.assertEqual(first.payload,second.payload)
                    self.assertEqual(crawler.detail_reused,1)
                    self.assertNotIn(BASE+'trip.cfm?id=31359',calls)

    async def test_listed_scope_reports_candidate_cap_instead_of_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            async def get(_client,url):
                if 'tourlist.cfm' in url:return (FIXTURES/('listing-'+url.split('type=')[-1]+'.html')).read_text(),url
                if url.endswith('robots.txt'):return 'User-agent: *\nAllow: /',url
                if url.endswith('sitemap.xml'):return xml('urlset',[BASE+'trip.cfm?id=31359']),url
                return (FIXTURES/('detail-'+url.split('id=')[-1]+'.html')).read_text(),url
            # cli.main uses asyncio.run, so invoke its async run directly here.
            from argparse import Namespace
            args=Namespace(command='crawl',db=Path(tmp)/'archive.sqlite3',catalog=Path(tmp)/'catalog.sqlite3',
                           max_requests=20,seconds=30,force_refresh=False,listed_only=True,url=[],
                           max_tours=1,delay=.8,force_normalize=False)
            with patch.object(Client,'get',get),contextlib.redirect_stdout(io.StringIO()) as output:
                result=await cli.run(args)
            self.assertEqual(result,2)
            self.assertIn('"budget_exhausted":true',output.getvalue())

    async def test_listed_scope_reports_request_budget_exhaustion(self):
        with tempfile.TemporaryDirectory() as tmp:
            async def get(client,url):
                client.requests+=1
                if client.requests>3:raise SourceError('operation_budget_exhausted')
                return (FIXTURES/('listing-'+url.split('type=')[-1]+'.html')).read_text(),url
            from argparse import Namespace
            args=Namespace(command='crawl',db=Path(tmp)/'archive.sqlite3',catalog=Path(tmp)/'catalog.sqlite3',
                           max_requests=3,seconds=30,force_refresh=False,listed_only=True,url=[],
                           max_tours=180,delay=.8,force_normalize=False)
            with patch.object(Client,'get',get),contextlib.redirect_stdout(io.StringIO()) as output:
                result=await cli.run(args)
            self.assertEqual(result,2)
            self.assertIn('"resource_budget_exhausted":true',output.getvalue())

    async def test_default_fallback_nested_overlap_cycle_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'a.sqlite3');inventory=Inventory(store)
            try:
                pages={BASE+'robots.txt':'User-agent: *\nAllow: /\nSitemap: /maps/root.xml\nSitemap: /maps/a.xml',
                       BASE+'maps/root.xml':xml('sitemapindex',[BASE+'maps/a.xml',BASE+'maps/root.xml']),
                       BASE+'maps/a.xml':xml('urlset',[BASE+'trip.cfm?id=1',BASE+'trip.cfm?id=1',BASE+'news.cfm?id=2'])}
                client=FakeClient(pages)
                result=await inventory.refresh(client)
                self.assertEqual(result['status'],'complete');self.assertEqual(result['url_records'],3)
                self.assertEqual(result['unique_urls'],2);self.assertEqual(result['sitemap_only_trips'],1)
                self.assertIsNone(store.get('1')['listing_at'])
                self.assertEqual(len(inventory.provenance(BASE+'trip.cfm?id=1')),1)
                calls=len(client.calls);await inventory.refresh(client);self.assertEqual(len(client.calls),calls)
                self.assertEqual(store.db.execute('select count(*) from sitemap_edges where child=?',(BASE+'maps/a.xml',)).fetchone()[0],2)
            finally:store.close()

    async def test_persisted_cutoff_resume_failed_child_and_fresh_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'a.sqlite3'
            pages={BASE+'robots.txt':'User-agent: *\nAllow: /',BASE+'sitemap.xml':xml('sitemapindex',[BASE+'a.xml',BASE+'b.xml']),
                   BASE+'a.xml':xml('urlset',[BASE+'trip.cfm?id=1']),BASE+'b.xml':xml('urlset',[BASE+'trip.cfm?id=2'])}
            store=Store(path);result=await Inventory(store).refresh(FakeClient(pages,3))
            self.assertEqual(result['status'],'partial');store.close()
            store=Store(path)
            try:
                client=FakeClient(pages);result=await Inventory(store).refresh(client)
                self.assertEqual(result['status'],'complete');self.assertEqual(result['url_families']['trip'],2)
                self.assertEqual(client.calls,[BASE+'robots.txt',BASE+'b.xml'])
                for _ in range(4):await Inventory(store).refresh(FakeClient(pages),force=True)
                self.assertEqual(store.db.execute('select count(*) from sitemap_runs').fetchone()[0],3)
            finally:store.close()

    async def test_invalid_default_and_child_are_not_empty_success(self):
        for default in ['<html>soft error</html>', '<broken']:
            with tempfile.TemporaryDirectory() as tmp:
                store=Store(Path(tmp)/'a.sqlite3')
                try:
                    pages={BASE+'robots.txt':'Sitemap: /a.xml',BASE+'sitemap.xml':default,BASE+'a.xml':xml('urlset',[BASE+'trip.cfm?id=1'])}
                    self.assertEqual((await Inventory(store).refresh(FakeClient(pages)))['status'],'complete')
                    pages[BASE+'a.xml']='<html/>'
                    result=await Inventory(store).refresh(FakeClient(pages),force=True)
                    self.assertEqual(result['status'],'partial');self.assertEqual(result['maps']['failed'],1)
                finally:store.close()

    async def test_absent_robots_failure_unsafe_and_record_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'a.sqlite3');i=Inventory(store)
            try:
                self.assertEqual((await i.refresh(FakeClient({})))['status'],'unavailable')
                pages={BASE+'robots.txt':SourceError('network_failed')}
                result=await i.refresh(FakeClient(pages),force=True)
                self.assertEqual(result['status'],'partial');self.assertEqual(result['robots_status'],'failed')
                pages={BASE+'robots.txt':'User-agent: *\nAllow: /',BASE+'sitemap.xml':xml('sitemapindex',['https://outside.test/a.xml',BASE+'a.xml']),BASE+'a.xml':xml('urlset',[BASE+'trip.cfm?id=1',BASE+'trip.cfm?id=2'])}
                client=FakeClient(pages)
                with patch('travel_crawlers.agencies.dalahoo.sitemap.MAX_RECORDS',3):result=await i.refresh(client,force=True)
                self.assertEqual(result['status'],'partial');self.assertFalse(any('outside' in u for u in client.calls))
                self.assertEqual(result['url_families'],{});self.assertEqual(result['excluded_records'],1)
            finally:store.close()

    async def test_provider_combined_frontier_and_normalized_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            async with DalahooCrawler(db=Path(tmp)/'a.sqlite3') as crawler:
                async def get(url):
                    if 'tourlist' in url:return (FIXTURES/('listing-'+url.split('type=')[-1]+'.html')).read_text(),url
                    if url.endswith('robots.txt'):return 'User-agent: *\nAllow: /',url
                    if url.endswith('sitemap.xml'):return xml('urlset',['https://www.dalahoo.com/trip.cfm?id=33417',BASE+'trip.cfm?id=31359']),url
                    return (FIXTURES/('detail-'+url.split('id=')[-1]+'.html')).read_text(),url
                with patch.object(crawler.client,'get',get):
                    await crawler.refresh(CrawlScope(archive_only=False),CrawlBudget())
                    refs=[r async for r in crawler.discover_tours(CrawlScope(archive_only=False))]
                    self.assertIn('dalahoo:31359',[r.id for r in refs])
                    self.assertEqual(crawler.coverage()['sitemap']['sitemap_only_trips'],1)
                    self.assertEqual(crawler.coverage()['sitemap']['listed_and_indexed'],1)
                    ref=next(r for r in refs if r.id=='dalahoo:33417')
                    observed=await crawler.collect_tour(ref);bundle=normalize(observed)
                    self.assertTrue(any(s.source_type=='document' for s in bundle.sources))
                    # Primary listing omission from map does not remove source membership.
                    self.assertTrue(crawler._store().get('33617')['listing_at'])
                    historical=next(r for r in refs if r.id=='dalahoo:31359')
                    other=normalize(await crawler.collect_tour(historical))
                    self.assertFalse(other.product.currently_offered)
                    self.assertIn('no_matching_primary_listing',other.product.extra_attributes['qualification'])
                    with TourCatalog(Path(tmp)/'catalog.sqlite3') as catalog:
                        catalog.save_bundle(bundle)
                        self.assertTrue(any(s.raw_payload.get('candidate_url')=='https://www.dalahoo.com/trip.cfm?id=33417' for s in catalog.get_tour(bundle.product.id).sources))

    async def test_atomic_map_and_trip_limits_and_robots_denial(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'a.sqlite3');i=Inventory(store)
            try:
                pages={BASE+'robots.txt':'User-agent: *\nDisallow: /a.xml',BASE+'sitemap.xml':xml('sitemapindex',[BASE+'a.xml'])}
                client=FakeClient(pages);result=await i.refresh(client)
                self.assertEqual(result['status'],'partial');self.assertNotIn(BASE+'a.xml',client.calls)
                pages[BASE+'robots.txt']='User-agent: *\nAllow: /'
                pages[BASE+'a.xml']=xml('urlset',[BASE+'trip.cfm?id=1',BASE+'trip.cfm?id=2'])
                with patch('travel_crawlers.agencies.dalahoo.sitemap.MAX_TRIPS',1):result=await i.refresh(FakeClient(pages),force=True)
                self.assertEqual(result['status'],'partial');self.assertEqual(result['trip_candidates'],0)
                self.assertIsNone(store.get('1'))
                with patch('travel_crawlers.agencies.dalahoo.sitemap.MAX_MAPS',1):result=await i.refresh(FakeClient(pages),force=True)
                self.assertEqual(result['status'],'partial');self.assertEqual(result['maps'],{'failed':1})
            finally:store.close()

    async def test_transport_scope_before_redirect_and_admission(self):
        client=Client()
        with self.assertRaisesRegex(SourceError,'out_of_scope'):await client.get(BASE+'private/a.xml')
        self.assertIsNone(client.session)
        with tempfile.TemporaryDirectory() as tmp:
            async with DalahooCrawler(db=Path(tmp)/'a.sqlite3',max_requests=1) as c:
                c.client.requests=1
                self.assertEqual([r async for r in c.discover_tours(CrawlScope(archive_only=False))],[])

    async def test_reference_cap_does_not_relabel_successful_listing_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            async with DalahooCrawler(db=Path(tmp)/'a.sqlite3') as c:
                c.discovery_complete=True
                def rows(*args):
                    for i in range(10001):yield {'id':str(i),'url':BASE+'trip.cfm?id='+str(i)}
                with patch.object(c._store(),'rows',rows):
                    count=0
                    async for ref in c.discover_tours(CrawlScope(archive_only=False)):count+=1
                self.assertEqual(count,10000)
                self.assertTrue(c.coverage()['candidate_frontier_truncated'])
                self.assertTrue(c.coverage()['listing_refresh_complete'])

    async def test_sitemap_transport_content_type_and_redirect(self):
        class Content:
            async def iter_chunked(self,size):yield b'<urlset/>'
        class Response:
            status=200;content_type='application/xml';charset='utf-8';headers={};content=Content()
            async def __aenter__(self):return self
            async def __aexit__(self,*args):pass
        class Session:
            def __init__(self,response):self.response=response;self.calls=[]
            def get(self,url,**kwargs):self.calls.append(url);return self.response
            async def close(self):pass
        client=Client();client.session=Session(Response())
        self.assertEqual(await client.get(BASE+'sitemap.xml'),('<urlset/>',BASE+'sitemap.xml'))
        await client.close()
        response=Response();response.status=302;response.headers={'Location':BASE+'private/a.xml'}
        client=Client();session=Session(response);client.session=session
        with self.assertRaisesRegex(SourceError,'out_of_scope_redirect'):await client.get(BASE+'sitemap.xml')
        self.assertEqual(session.calls,[BASE+'sitemap.xml']);await client.close()

if __name__=='__main__':unittest.main()
