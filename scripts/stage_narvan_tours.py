"""Build a private, reproducible Narvan preview catalog; never mutates inputs."""
import argparse
import asyncio
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from travel_crawlers import registry
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.miniapp import current_bundle
from travel_crawlers.search_projection import rebuild, VERSION
from travel_crawlers.search_v2 import UnifiedTours, SearchFilters


def fingerprint(catalog):
    digest = hashlib.sha256()
    for row in catalog.db.execute(
            "SELECT result_id,payload_json FROM offer_search WHERE agency_id!='narvan' ORDER BY result_id"):
        for value in row:
            digest.update(value.encode())
            digest.update(b'\0')
    return digest.hexdigest()


async def stage(base, source, output):
    base, source, output = (Path(p).resolve() for p in (base, source, output))
    if not registry.get_agency('narvan').tours_enabled:
        raise ValueError('Set NARVAN_TOURS_ENABLED=1 for staging and serving')
    if not base.is_file() or not source.is_file() or output.exists() or output in (base, source):
        raise ValueError('Existing distinct inputs and a new output file are required')
    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    start, cpu, now = time.monotonic(), time.process_time(), time.time()
    with sqlite3.connect(base.as_uri()+'?mode=ro', uri=True) as src:
        with sqlite3.connect(output) as dst:
            src.backup(dst)
    imported, examined = [], 0
    with TourCatalog(output) as catalog, TourCatalog(source, readonly=True) as narvan:
        rebuild(catalog)
        before = await UnifiedTours(output, clock=lambda: now).meta()
        old_facts = fingerprint(catalog)
        for row in narvan.db.execute('SELECT id FROM products ORDER BY id'):
            bundle = narvan.get_tour(row[0])
            examined += 1
            if current_bundle(bundle):
                catalog.save_bundle(bundle)
                imported.append(bundle.product.id)
        rebuilt = rebuild(catalog)
        if fingerprint(catalog) != old_facts:
            raise AssertionError('Other agency facts changed during Narvan import')
        if catalog.db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
            raise AssertionError('Staged SQLite integrity failed')
    service = UnifiedTours(output, clock=lambda: now)
    after = await service.meta()
    before_counts = {a['id']: a['current_count'] for a in before['agencies'] if a['id']!='narvan'}
    after_counts = {a['id']: a['current_count'] for a in after['agencies'] if a['id']!='narvan'}
    if before_counts != after_counts:
        raise AssertionError('Other agency current counts changed')
    places = {}
    for name in ('خلخال', 'کلاردشت', 'ژاپن'):
        items = (await service.places(name))['items']
        matching = [x for x in items if x['name_fa']==name]
        if len(matching) != 1:
            raise AssertionError('Expected one reviewed destination')
        places[name] = matching[0]
    narvan_count = next(a['current_count'] for a in after['agencies'] if a['id']=='narvan')
    if narvan_count != len(imported):
        raise AssertionError('Imported/current Narvan counts differ')
    matrix = {}
    for name, query in dict(origin=dict(origin_city_id='place:thr'),
                            price=dict(price_max_irr='60000000'),
                            stars=dict(stars_min=5),
                            meals=dict(meal_plans=['BB']),
                            transport=dict(transport_modes=['bus']),
                            day_trip=dict(trip_kinds=['day_trip']),
                            japan=dict(destination_ids=['place:jp'])).items():
        rows = (await service.search(SearchFilters(agency_ids=['narvan'], limit=50, **query)))['results']
        strict = await service.search(SearchFilters(agency_ids=['narvan'], match_mode='strict', **query))
        unknown = sum(bool(row['match']['unknown']) for row in rows)
        matrix[name] = dict(request=query, matched=len(rows)-unknown, unknown=unknown,
                            contradictions=narvan_count-len(rows), strict_total=strict['total'])
    return dict(projection=VERSION, examined=examined, imported_current=len(imported),
                narvan_current_count=narvan_count, products_rebuilt=rebuilt, places=places,
                other_agency_counts=after_counts, other_facts_unchanged=True,
                filter_matrix=matrix, integrity='ok', network_requests=0, concurrency=1,
                elapsed_seconds=round(time.monotonic()-start, 3),
                python_cpu_seconds=round(time.process_time()-cpu, 3),
                python_peak_rss_kib=int(next(line for line in Path('/proc/self/status').read_text().splitlines()
                                             if line.startswith('VmHWM:')).split()[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True)
    parser.add_argument('--narvan', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    result = asyncio.run(stage(args.base, args.narvan, args.output))
    args.report.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
