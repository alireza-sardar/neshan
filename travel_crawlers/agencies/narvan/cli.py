"""Bounded Narvan discovery, crawl, offline normalization and status."""
import argparse
import asyncio
import json
import sqlite3
import time
from pathlib import Path

from travel_crawlers.catalog import DEFAULT_CATALOG,TourCatalog
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.domain import CrawlBudget,CrawlScope

from .provider import NarvanCrawler


async def run(args):
    started,cpu=time.monotonic(),time.process_time()
    async with NarvanCrawler(db=args.db,max_requests=args.max_requests,seconds=args.seconds,
            delay=args.delay,force_refresh=args.force_refresh) as crawler:
        final=None
        if args.command=='discover':
            await crawler.refresh(CrawlScope(archive_only=False,urls=args.url),CrawlBudget(delay=args.delay))
            print(json.dumps({'discovery':crawler.coverage()},ensure_ascii=False),flush=True)
        else:
            catalog=TourCatalog(args.catalog)
            try:
                async for event in crawler.crawl(catalog,CrawlScope(
                        archive_only=args.command=='normalize',include_unlisted=not args.listed_only,urls=args.url),
                        CrawlBudget(max_tours=args.max_tours,delay=args.delay),force=args.force_normalize):
                    print(event.model_dump_json(),flush=True)
                    final=event
            finally:catalog.close()
        print(json.dumps({'metrics':{**crawler.client.metrics(),
            'elapsed_seconds':round(time.monotonic()-started,3),
            'process_cpu_seconds':round(time.process_time()-cpu,3),
            'process_vmhwm':next((line.strip() for line in Path('/proc/self/status').read_text().splitlines()
                if line.startswith('VmHWM')),None),
            'memory_scope':'fresh crawler process; excludes operator Chrome'}},ensure_ascii=False),flush=True)
        return 2 if final and final.failed else 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['crawl','normalize','discover','status'])
    p.add_argument('--db',type=Path,default=agency_data_dir('narvan')/'archive.sqlite3')
    p.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG)
    p.add_argument('--url',action='append',default=[])
    p.add_argument('--max-tours',type=int,default=0)
    p.add_argument('--max-requests',type=int,default=320)
    p.add_argument('--seconds',type=float,default=1200)
    p.add_argument('--delay',type=float,default=.8)
    p.add_argument('--listed-only',action='store_true')
    p.add_argument('--force-refresh',action='store_true')
    p.add_argument('--force-normalize',action='store_true')
    args=p.parse_args(argv)
    if args.command=='status':
        if not args.db.exists():print(json.dumps({'archive_exists':False}));return 0
        db=sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True)
        try:
            print(json.dumps({'archive_exists':True,
                'candidates':db.execute("SELECT count(*) FROM units WHERE family IN ('domestic','international')").fetchone()[0],
                'excluded_non_tour':db.execute("SELECT count(*) FROM units WHERE family='non_tour_product'").fetchone()[0],
                'redirect_aliases':db.execute('SELECT count(*) FROM aliases').fetchone()[0],
                'listed':db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL').fetchone()[0],
                'details':db.execute('SELECT count(*) FROM units WHERE detail_at IS NOT NULL').fetchone()[0],
                'decisions':dict(db.execute('SELECT coalesce(json_extract(decision,"$.status"),"pending"),count(*) FROM units GROUP BY 1'))}))
        finally:db.close()
        return 0
    return asyncio.run(run(args))


if __name__=='__main__':raise SystemExit(main())
