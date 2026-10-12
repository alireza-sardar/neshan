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
    async with DalahooCrawler(db=args.db,max_requests=args.max_requests,seconds=args.seconds,force_refresh=args.force_refresh) as crawler:
        catalog=TourCatalog(args.catalog)
        final=None
        try:
            async for event in crawler.crawl(catalog,CrawlScope(archive_only=args.command=='normalize',urls=args.url),
                                            CrawlBudget(max_tours=args.max_tours,delay=args.delay),force=args.force_normalize):
                print(event.model_dump_json(),flush=True)
                final=event
        finally:catalog.close()
        metrics={**crawler.client.metrics(),'elapsed_seconds':round(time.monotonic()-started,3),
                 'process_cpu_seconds':round(time.process_time()-cpu,3),
                 'process_vmhwm':next(l.strip() for l in Path('/proc/self/status').read_text().splitlines() if l.startswith('VmHWM')),
                 'memory_scope':'Fresh Python process; excludes Chrome; raw archive/catalog are separate'}
        print(json.dumps({'metrics':metrics}),flush=True)
    return 2 if final and final.failed else 0

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['crawl','normalize','status'])
    parser.add_argument('--db',type=Path,default=agency_data_dir('dalahoo')/'archive.sqlite3')
    parser.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG)
    parser.add_argument('--url',action='append',default=[],help='Restrict details; primary listing is still checked')
    parser.add_argument('--max-tours',type=int,default=25)
    parser.add_argument('--max-requests',type=int,default=180)
    parser.add_argument('--seconds',type=float,default=600)
    parser.add_argument('--delay',type=float,default=.8)
    parser.add_argument('--force-refresh',action='store_true')
    parser.add_argument('--force-normalize',action='store_true')
    args=parser.parse_args(argv)
    if args.command=='status':
        if not args.db.exists():print(json.dumps({'archive_exists':False}));return 0
        # Read-only status cannot create/reset frontier state.
        import sqlite3
        db=sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            print(json.dumps({'units':db.execute('SELECT count(*) FROM units').fetchone()[0],
                              'states':dict(db.execute('SELECT status,count(*) FROM units GROUP BY status'))}))
        finally:db.close()
        return 0
    return asyncio.run(run(args))

if __name__=='__main__':raise SystemExit(main())
