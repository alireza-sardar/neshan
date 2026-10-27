import argparse
import asyncio
import json
import time
from datetime import date
from pathlib import Path

from travel_crawlers.catalog import DEFAULT_CATALOG, TourCatalog
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.domain import CrawlBudget, CrawlScope
from .provider import EligashtCrawler
from .http import DEFAULT_MAX_REQUESTS, DEFAULT_SECONDS
from .store import Store

async def run(a):
    if a.command == 'status':
        store = Store(a.db)
        try:
            print(json.dumps({'archive': str(a.db), 'window_statuses': store.coverage()}, ensure_ascii=False))
        finally:
            store.close()
        return
    started, cpu = time.monotonic(), time.process_time()
    today = date.fromisoformat(a.today) if a.today else None
    async with EligashtCrawler(db=a.db, max_requests=a.max_requests, seconds=a.seconds,
                               delay=a.delay, shard=a.shard, today=today) as crawler:
        catalog = TourCatalog(a.catalog)
        try:
            async for event in crawler.crawl(catalog, CrawlScope(archive_only=a.command == 'normalize'),
                                             CrawlBudget(max_tours=a.max_tours, delay=a.delay),
                                             force=a.force_normalize):
                print(event.model_dump_json())
        finally:
            catalog.close()
        hwm = next((line.strip() for line in Path('/proc/self/status').read_text().splitlines()
                    if line.startswith('VmHWM')), None)
        print(json.dumps({'metrics': {**crawler.client.metrics(),
            'elapsed_seconds': round(time.monotonic() - started, 3),
            'process_cpu_seconds': round(time.process_time() - cpu, 3), 'process_vmhwm': hwm}}, ensure_ascii=False))

def parse_args(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['crawl', 'normalize', 'status'])
    parser.add_argument('--db', type=Path, default=agency_data_dir('eligasht')/'archive.sqlite3')
    parser.add_argument('--catalog', type=Path, default=DEFAULT_CATALOG)
    parser.add_argument('--max-tours', type=int, default=0)
    parser.add_argument('--max-requests', type=int, default=DEFAULT_MAX_REQUESTS)
    parser.add_argument('--seconds', type=int, default=DEFAULT_SECONDS)
    parser.add_argument('--delay', type=float, default=.9)
    parser.add_argument('--shard', type=int, choices=range(4))
    parser.add_argument('--today', help='test-only ISO current day')
    parser.add_argument('--force-normalize', action='store_true')
    return parser.parse_args(argv)

def main(argv=None):
    args = parse_args(argv)
    return asyncio.run(run(args)) or 0

if __name__ == '__main__':
    raise SystemExit(main())
