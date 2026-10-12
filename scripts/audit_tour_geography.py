"""Compare safe projection geography against a fixed saved eligible-offer cohort.

Reads no source archive, browser session, credentials or user data. The baseline
is a bounded public projection capture, not a claim of exhaustive source coverage.
"""
import argparse
import json
import sqlite3
import sys
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from travel_crawlers.core import places
from travel_crawlers.core.serialization import utc


def run(catalog,baseline,sample_limit):
    if baseline.stat().st_size>4*1024*1024:raise ValueError('Baseline exceeds 4 MiB')
    before=json.loads(baseline.read_text());cohort={r['result_id']:r for r in before['offers'] if r['agency_id']=='dalahoo'}
    if len(cohort)>5000:raise ValueError('Cohort exceeds 5000 offers')
    stats=Counter();samples={};unknown=Counter();visited=Counter()
    db=sqlite3.connect(catalog.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        db.execute('PRAGMA cache_size=-4096')
        for id,b in cohort.items():
            row=db.execute('SELECT payload_json FROM offer_search WHERE result_id=?',(id,)).fetchone()
            if not row:stats['missing_after']+=1;continue
            f=json.loads(row[0]);route=f['route'];stats['offers']+=1
            stats['origin_before']+=b['origin'];stats['origin_after']+=route['origin']['city'] is not None
            stats['stops_before']+=len(b['stops']);stats['resolved_before']+=sum(s['resolved'] for s in b['stops'])
            stats['stops_after']+=len(route['stops']);stats['resolved_after']+=sum(s['resolved'] for s in route['stops'])
            stats['explicit_visited_region_offers']+=bool(route.get('visited_regions'))
            if not b['origin'] and route['origin']['city']:
                p=route['origin']['city'];name=route['origin']['meeting_point']
                samples[('origin',name)]=dict(type='origin',source_name=name,place_id=p['id'],name_fa=p['name_fa'],province=p.get('region'),evidence=route['origin'].get('resolution_evidence'),tour_id=f['tour_id'])
            for old,s in zip(b['stops'],route['stops']):
                if old['name']!=s['name_fa']:stats['order_changes']+=1
                if not old['resolved'] and s['resolved']:
                    p=places.BY_ID[s['id']]
                    samples[('stop',s['name_fa'])]=dict(type='stop',source_name=s['name_fa'],place_id=s['id'],name_fa=p['name_fa'],province=s.get('province'),evidence=s.get('resolution_evidence'),tour_id=f['tour_id'])
                if not s['resolved']:unknown[(s['name_fa'],s['resolution_status'])]+=1
            for r in route.get('visited_regions',[]):visited[r['name_fa']]+=1
    finally:db.close()
    # A varied review sample across source regions, with a few origin mappings.
    origins=[v for k,v in sorted(samples.items()) if k[0]=='origin'][:min(6,sample_limit)]
    groups=defaultdict(list)
    for k,v in sorted(samples.items()):
        if k[0]=='stop':groups[v['province'] or 'unknown'].append(v)
    selected=origins
    while groups and len(selected)<sample_limit:
        for region in sorted(list(groups)):
            selected.append(groups[region].pop(0))
            if not groups[region]:del groups[region]
            if len(selected)==sample_limit:break
    return dict(observed_at=utc(),comparison_timestamp=before['comparison_timestamp'],coverage=dict(stats),
                before_resolved_percent=round(100*stats['resolved_before']/stats['stops_before'],2),
                after_resolved_percent=round(100*stats['resolved_after']/stats['stops_after'],2),
                reviewed_new_unique_resolutions=len(samples),samples=selected,
                unresolved=[dict(name=k[0],status=k[1],count=n) for k,n in unknown.most_common(30)],
                explicit_visited_regions=dict(visited),
                scope='Same saved eligible Dalahoo offer ids; one safe projection row at a time; no crawl or inventory assertion')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',type=Path,default=Path('var/travel-catalog/catalog.sqlite3'))
    p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--samples',type=int,default=30)
    args=p.parse_args()
    if not 1<=args.samples<=100:p.error('samples must be 1..100')
    value=run(args.catalog,args.baseline,args.samples);args.output.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in value.items() if k not in {'samples','unresolved'}},ensure_ascii=False))


if __name__=='__main__':main()
