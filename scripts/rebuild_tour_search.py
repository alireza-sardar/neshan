"""Explicit offline additive search backfill; never starts a source crawl."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from travel_crawlers.catalog import DEFAULT_CATALOG,TourCatalog
from travel_crawlers.search_projection import rebuild
from travel_crawlers import registry


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG)
    args=parser.parse_args()
    with TourCatalog(args.catalog) as catalog:
        count=rebuild(catalog)
        offers=catalog.db.execute('SELECT COUNT(*) FROM offer_search').fetchone()[0]
        enabled={spec.slug for spec in registry.tours_agencies()}
        states={agency:status for agency,status in catalog.db.execute('SELECT agency_id,status FROM search_agency_state')
                if agency in enabled}
    print(json.dumps(dict(products_rebuilt=count,offers_indexed=offers,agencies=states)))
    if 'failed' in states.values():
        raise SystemExit(1)


if __name__=='__main__':main()
