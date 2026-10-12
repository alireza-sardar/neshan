import asyncio,json,time
from pathlib import Path
from travel_crawlers.agencies.dalahoo.provider import DalahooCrawler
from travel_crawlers.domain import CrawlScope,CrawlBudget
from travel_crawlers.catalog import TourCatalog
async def main():
 t=time.monotonic();cpu=time.process_time();p=Path('var/health/dalahoo-expanded');p.mkdir(parents=True,exist_ok=True)
 async with DalahooCrawler(db=p/'archive.sqlite3',max_requests=180,seconds=600) as c:
  # All primary listings staged once, then explicitly restrict to type-2 plus owner examples.
  await c.refresh(CrawlScope(archive_only=False),CrawlBudget(max_tours=100,delay=.8))
  ids=[r['id'] for r in c.store.db.execute('select id,listing_json from units') if 'type=2' in r['listing_json']]
  ids+=['33375','33374']
  scope=CrawlScope(archive_only=True,urls=['https://dalahoo.com/trip.cfm?id='+i for i in ids])
  # collection uses already-refreshed memberships; no second discovery refresh.
  refs=[r async for r in c.discover_tours(scope)];cat=TourCatalog(p/'catalog.sqlite3')
  for ref in refs:
   try:
    raw=await c.collect_tour(ref);b=c.normalize_tour(raw);cat.save_bundle(b)
    print(json.dumps({'id':ref.source_key,'current':b.product.currently_offered,'reasons':b.product.extra_attributes['qualification']},ensure_ascii=False),flush=True)
   except Exception as e: print(json.dumps({'id':ref.source_key,'error':type(e).__name__}),flush=True)
  cat.close()
  metrics={**c.client.metrics(),'units':len(refs),'elapsed_seconds':round(time.monotonic()-t,3),'cpu_seconds':round(time.process_time()-cpu,3),'vmhwm':next(x.strip() for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmHWM')),'scope':'Python, excludes Chrome'}
  (p/'capture-metrics.json').write_text(json.dumps(metrics,indent=2));print(json.dumps(metrics),flush=True)
asyncio.run(main())
