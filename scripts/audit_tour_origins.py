"""Read-only projection audit of Tahagasht origin ownership; no raw archives/network."""
import json
import sys
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import TourProduct, Offer, DepartureOption
from travel_crawlers.miniapp import clean_entity, current_bundle


def main():
    started, cpu = time.monotonic(), time.process_time()
    counts = Counter(saved_bundles=0,saved_multi_origin=0,eligible_bundles=0,eligible_multi_origin=0,eligible_offers_with_origin=0)
    with TourCatalog(readonly=True) as catalog:
        for row in catalog.db.execute("SELECT id,data_json FROM products WHERE agency_id='tahagasht'"):
            product = TourProduct.model_validate(clean_entity(json.loads(row['data_json'])))
            def entities(table, model):
                return [model.model_validate(clean_entity(json.loads(r[0]))) for r in
                        catalog.db.execute('SELECT data_json FROM '+table+' WHERE tour_id=?',(product.id,))]
            offers, departures = entities('offers',Offer), entities('departures',DepartureOption)
            counts['saved_bundles'] += 1
            counts['saved_multi_origin'] += len(product.origin_options) > 1
            if current_bundle(SimpleNamespace(product=product,offers=offers,departures=departures)):
                counts['eligible_bundles'] += 1
                counts['eligible_multi_origin'] += len(product.origin_options) > 1
                counts['eligible_offers_with_origin'] += sum(bool(o.origin) for o in offers)
    print(json.dumps({'counts':dict(counts),'elapsed_seconds':round(time.monotonic()-started,3),
                      'process_cpu_seconds':round(time.process_time()-cpu,3),
                      'process_vmhwm':next(l.strip() for l in Path('/proc/self/status').read_text().splitlines() if l.startswith('VmHWM')),
                      'scope':'Saved Tahagasht product/offer/departure projections, one product at a time; no source payloads or upstream requests'}))


if __name__ == '__main__':
    main()
