"""Bounded Dalahoo commands. Help/imports start no collection."""
import argparse
import asyncio
import json
import time
from pathlib import Path
from travel_crawlers.catalog import TourCatalog, DEFAULT_CATALOG
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.domain import CrawlScope, CrawlBudget
from .provider import DalahooCrawler

async def run(args):
    started,cpu=time.monotonic(),time.process_time()
    async with DalahooCrawler(db=args.db,max_requests=args.max_requests,seconds=args.seconds,force_refresh=args.force_refresh,
                              qualify=args.command=='qualify',listed_only=args.listed_only) as crawler:
        final=None
        discovery_status=None
        if args.command=='discover':
            await crawler.refresh(CrawlScope(archive_only=False,urls=args.url),CrawlBudget(delay=args.delay))
            print(json.dumps({'discovery':crawler.coverage()},ensure_ascii=False),flush=True)
            discovery_status=crawler.coverage()['sitemap']['status']
        else:
            catalog=TourCatalog(args.catalog)
            try:
                async for event in crawler.crawl(catalog,CrawlScope(archive_only=args.command=='normalize',urls=args.url),
                                                CrawlBudget(max_tours=args.max_tours,delay=args.delay),force=args.force_normalize):
                    print(event.model_dump_json(),flush=True)
                    final=event
                    if event.kind in {'saved','skipped'}:crawler.catalog_persisted(event.tour_id)
            finally:catalog.close()
        metrics={**crawler.client.metrics(),'elapsed_seconds':round(time.monotonic()-started,3),
                 'process_cpu_seconds':round(time.process_time()-cpu,3),
                 'process_vmhwm':next(l.strip() for l in Path('/proc/self/status').read_text().splitlines() if l.startswith('VmHWM')),
                 'memory_scope':'Fresh Python process; excludes Chrome; raw archive/catalog are separate'}
        print(json.dumps({'metrics':metrics}),flush=True)
    incomplete_listed=bool(args.listed_only and final and (final.coverage.get('budget_exhausted')
                         or final.coverage.get('resource_budget_exhausted')
                         or not final.coverage.get('listing_refresh_complete')))
    return 2 if final and (final.failed or args.command=='qualify' and not final.coverage['qualification']['complete']) or args.command=='discover' and discovery_status!='complete' or incomplete_listed else 0

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['crawl','normalize','status','discover','qualify'])
    parser.add_argument('--db',type=Path,default=agency_data_dir('dalahoo')/'archive.sqlite3')
    parser.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG)
    parser.add_argument('--url',action='append',default=[],help='Restrict details; primary listings and sitemap discovery are still checked')
    parser.add_argument('--max-tours',type=int,default=25)
    parser.add_argument('--max-requests',type=int,default=180)
    parser.add_argument('--seconds',type=float,default=600)
    parser.add_argument('--delay',type=float,default=.8)
    parser.add_argument('--force-refresh',action='store_true')
    parser.add_argument('--force-normalize',action='store_true')
    parser.add_argument('--listed-only',action='store_true',help='Crawl only fresh primary-listed detail IDs; skip sitemap-only candidates')
    args=parser.parse_args(argv)
    if args.listed_only and (args.command!='crawl' or args.url):
        parser.error('--listed-only requires live crawl without --url')
    if args.command=='status':
        if not args.db.exists():print(json.dumps({'archive_exists':False}));return 0
        # Read-only status cannot create/reset frontier state.
        import sqlite3
        from types import SimpleNamespace
        from .sitemap import Inventory
        from .qualification import Qualification
        from .normalize import VERSION
        db=sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True)
        db.row_factory=sqlite3.Row
        try:
            print(json.dumps({'units':db.execute('SELECT count(*) FROM units').fetchone()[0],
                              'states':dict(db.execute('SELECT status,count(*) FROM units GROUP BY status')),
                              'sitemap':Inventory(SimpleNamespace(db=db)).summary() if db.execute("SELECT 1 FROM sqlite_master WHERE name='sitemap_runs'").fetchone() else {'status':'not_checked'}}))
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='qualification'").fetchone():
                from .store import Store
                store=Store.__new__(Store);store.db=db
                print(json.dumps({'qualification':Qualification(store,VERSION).summary()}))
        finally:db.close()
        return 0
    return asyncio.run(run(args))

if __name__=='__main__':raise SystemExit(main())
