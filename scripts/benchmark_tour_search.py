"""Measure v2 HTTP endpoints on a local saved catalog using isolated fixture auth.

No crawler, production session, deployed service or operator Chrome is used.
"""
import argparse
import asyncio
import json
import statistics
import sys
import tempfile
import time
from collections import Counter
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestClient,TestServer
from tests.test_telegram_app import TOKEN,signed
from telegram_app import create_app
from travel_crawlers.catalog import DEFAULT_CATALOG,TourCatalog
from travel_crawlers.search_v2 import UnifiedTours,SearchFilters
from travel_crawlers.core.serialization import utc
from travel_crawlers import registry


def timing(values):
    values=sorted(values)
    return dict(samples=len(values),p50_ms=round(statistics.median(values),3),p95_ms=round(values[max(0,int(len(values)*.95)-1)],3),max_ms=round(values[-1],3))


async def run(args):
    wall=time.perf_counter();cpu=time.process_time();service=UnifiedTours(args.catalog)
    search=[];meta=[];cold=[]
    agency_ids=[spec.slug for spec in registry.tours_agencies()]
    cases=[{},dict(origin_city_id='place:thr'),
           dict(price_max_irr='50000000',sort='price_asc'),dict(destination_ids=['place:ae'],transport_modes=['flight'],stars_min=4),
           dict(date_from='2026-10-15',date_to='2026-11-01',include_on_request_dates=True),
           dict(meal_plans=['BB'],match_mode='strict'),dict(query='تور'),dict(stars_min=5,match_mode='strict')]
    cases.extend(dict(agency_ids=[agency]) for agency in agency_ids)
    with tempfile.TemporaryDirectory() as td:
        app=create_app(token=TOKEN,state_dir=Path(td)/'jobs',catalog_db=args.catalog,secure_cookies=False,tours_v2_enabled=True)
        client=TestClient(TestServer(app));await client.start_server()
        try:
            assert (await client.post('/api/session',json={'init_data':signed()})).status==200
            headers={'X-CSRF-Token':(await (await client.get('/api/me')).json())['csrf']}
            t=time.perf_counter();r=await client.get('/api/tours/v2/meta');metadata=await r.json();assert r.status==200,metadata
            cold_meta=(time.perf_counter()-t)*1000
            for body in cases:
                t=time.perf_counter();r=await client.post('/api/tours/v2/search',json=body,headers=headers);data=await r.json();assert r.status==200,data
                cold.append((time.perf_counter()-t)*1000)
            for i in range(args.samples):
                t=time.perf_counter();r=await client.post('/api/tours/v2/search',json=cases[i%len(cases)],headers=headers);await r.read();assert r.status==200
                search.append((time.perf_counter()-t)*1000)
                t=time.perf_counter();r=await client.get('/api/tours/v2/meta');await r.read();assert r.status==200
                meta.append((time.perf_counter()-t)*1000)
        finally:await client.close()
    now=time.time();coverage={}
    # Read small safe offer projections one row at a time, not source archives.
    with closing(service._connect()) as db:
        where,params=service._base(SearchFilters(),now)
        for agency in agency_ids:
            counts=Counter();kinds=Counter();unresolved=Counter()
            tours=db.execute('SELECT COUNT(DISTINCT tour_id) FROM offer_search o WHERE '+where+' AND agency_id=?',params+[agency]).fetchone()[0]
            for r in db.execute('SELECT payload_json FROM offer_search o WHERE '+where+' AND agency_id=?',params+[agency]):
                v=json.loads(r[0]);counts['offers']+=1
                counts['origin_city']+=v['route']['origin']['city'] is not None
                counts['meeting_point']+=v['route']['origin']['meeting_point'] is not None
                counts['comparable_irr']+=v['price']['per_person_irr'] is not None
                counts['stops']+=len(v['route']['stops']);counts['resolved_stops']+=sum(s['resolved'] for s in v['route']['stops'])
                counts['availability_checked']+=v['availability']['checked_at'] is not None
                counts['duration_counts']+=v['duration']['nights'] is not None or v['duration']['days'] is not None
                kinds[v['trip_kind']]+=1;unresolved.update(s['name_fa'] for s in v['route']['stops'] if not s['resolved'])
            coverage[agency]=dict(counts,tours=tours,trip_kinds=dict(kinds),unresolved_stops=unresolved.most_common(10))
    status=dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
    example_request=dict(agency_ids=agency_ids[:1],origin_city_id='place:thr',duration_buckets=['day_trip'],limit=1,match_mode='strict')
    example=await service.search(SearchFilters(**example_request))
    result=dict(observed_at=utc(),catalog=str(args.catalog),catalog_version=example['catalog_version'],
                transport='in-process aiohttp HTTP/TestClient, fixture auth and isolated disposable state',
                samples=args.samples,search_http=timing(search),meta_http=timing(meta),cold_search_http=timing(cold),cold_meta_ms=round(cold_meta,3),
                elapsed_seconds=round(time.perf_counter()-wall,3),process_cpu_seconds=round(time.process_time()-cpu,3),
                process_peak_rss=status.get('VmHWM','').strip(),process_rss=status.get('VmRSS','').strip(),
                bounds=dict(upstream_requests=0,concurrent_db_workers=1,pending_requests=16,max_results=50,cache_entries=32,cache_serialized_bytes=4*1024*1024,sqlite_cache_kib=4096),coverage=coverage,
                limitations=['Single-process local catalog benchmark; excludes Chrome and deployed service; not a concurrent load test.','Freshness is measured at capture time; unresolved geography is intentionally retained.'],
                example_request=example_request,
                example_response=dict(results=example['results'],total=example['total'],next_cursor=example['next_cursor'],catalog_version=example['catalog_version']))
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('example_response','coverage')},ensure_ascii=False))
    print(json.dumps(coverage,ensure_ascii=False))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG)
    p.add_argument('--samples',type=int,default=120);p.add_argument('--output',type=Path)
    args=p.parse_args()
    if not 20<=args.samples<=1000:p.error('samples must be 20..1000')
    asyncio.run(run(args))


if __name__=='__main__':main()
