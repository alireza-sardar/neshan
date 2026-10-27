"""Bounded Alibaba dated-source collection and offline normalization."""
import argparse
import asyncio
import json
import sqlite3
import time
from pathlib import Path

from travel_crawlers.catalog import DEFAULT_CATALOG,TourCatalog
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.domain import CrawlBudget,CrawlScope

from .provider import AlibabaCrawler


def exit_code(final):
    """Return non-zero only when an attempted source item actually failed.

    Rotating runs intentionally leave deferred windows; their coverage remains
    visible in the final event and the next shard resumes them.
    """
    return 2 if final is not None and final.failed else 0


async def run(args):
    started,cpu=time.monotonic(),time.process_time()
    async with AlibabaCrawler(db=args.db,max_requests=args.max_requests,seconds=args.seconds,delay=args.delay,
            max_total_bytes=args.max_total_bytes) as crawler:
        final=None
        if args.command=='discover':
            await crawler.refresh(CrawlScope(archive_only=False,urls=args.url),CrawlBudget(delay=args.delay))
            print(json.dumps({'discovery':crawler.coverage()},ensure_ascii=False),flush=True)
        else:
            catalog=TourCatalog(args.catalog)
            try:
                async for event in crawler.crawl(catalog,CrawlScope(archive_only=args.command=='normalize',
                        include_unlisted=True,urls=args.url),CrawlBudget(max_tours=args.max_tours,delay=args.delay),
                        force=args.force_normalize):
                    print(event.model_dump_json(),flush=True);final=event
            finally:catalog.close()
        print(json.dumps({'metrics':{**crawler.client.metrics(),
            'elapsed_seconds':round(time.monotonic()-started,3),
            'process_cpu_seconds':round(time.process_time()-cpu,3),
            'process_vmhwm':next((x.strip() for x in Path('/proc/self/status').read_text().splitlines()
                if x.startswith('VmHWM')),None),
            'memory_scope':'fresh crawler process; excludes operator Chrome'}},ensure_ascii=False),flush=True)
        return exit_code(final)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['crawl','normalize','discover','status'])
    p.add_argument('--db',type=Path,default=agency_data_dir('alibaba')/'archive.sqlite3')
    p.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG)
    p.add_argument('--url',action='append',default=[])
    p.add_argument('--max-tours',type=int,default=0)
    p.add_argument('--max-requests',type=int,default=300)
    p.add_argument('--seconds',type=float,default=1200)
    p.add_argument('--max-total-bytes',type=int,default=96*1024*1024)
    p.add_argument('--delay',type=float,default=.9)
    p.add_argument('--force-normalize',action='store_true')
    args=p.parse_args(argv)
    if args.command=='status':
        if not args.db.exists():print(json.dumps({'archive_exists':False}));return 0
        db=sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True)
        try:print(json.dumps({'archive_exists':True,'units':db.execute('SELECT count(*) FROM units').fetchone()[0],
            'decisions':dict(db.execute('SELECT coalesce(decision,"pending"),count(*) FROM units GROUP BY decision'))}))
        finally:db.close()
        return 0
    return asyncio.run(run(args))


if __name__=='__main__':raise SystemExit(main())
