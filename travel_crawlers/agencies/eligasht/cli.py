import argparse,asyncio,json,time
from pathlib import Path
from travel_crawlers.catalog import DEFAULT_CATALOG,TourCatalog
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.domain import CrawlBudget,CrawlScope
from .provider import EligashtCrawler
async def run(a):
 started,cpu=time.monotonic(),time.process_time(); final=None
 async with EligashtCrawler(db=a.db,max_requests=a.max_requests,seconds=a.seconds,delay=a.delay) as c:
  cat=TourCatalog(a.catalog)
  try:
   async for e in c.crawl(cat,CrawlScope(archive_only=a.command=='normalize'),CrawlBudget(max_tours=a.max_tours,delay=a.delay),force=a.force_normalize):print(e.model_dump_json());final=e
  finally:cat.close()
  print(json.dumps({'metrics':{**c.client.metrics(),'elapsed_seconds':round(time.monotonic()-started,3),'process_cpu_seconds':round(time.process_time()-cpu,3),'process_vmhwm':next((x.strip() for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmHWM')),None)}}))
def main(argv=None):
 p=argparse.ArgumentParser();p.add_argument('command',choices=['crawl','normalize']);p.add_argument('--db',type=Path,default=agency_data_dir('eligasht')/'archive.sqlite3');p.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG);p.add_argument('--max-tours',type=int,default=0);p.add_argument('--max-requests',type=int,default=300);p.add_argument('--seconds',type=int,default=1200);p.add_argument('--delay',type=float,default=.9);p.add_argument('--force-normalize',action='store_true');a=p.parse_args(argv);return asyncio.run(run(a)) or 0
if __name__=='__main__':raise SystemExit(main())
