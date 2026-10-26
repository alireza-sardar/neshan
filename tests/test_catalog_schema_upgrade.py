import sqlite3
import tempfile
import unittest
from pathlib import Path

from tests.test_unified_tours_v2 import item
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.search_projection import rebuild
from travel_crawlers.search_v2 import UnifiedTours, SearchFilters


class LegacyCatalogUpgradeTests(unittest.IsolatedAsyncioTestCase):
    async def test_7d5b999_projection_migrates_before_family_indexes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'catalog.sqlite3'
            catalog=TourCatalog(path)
            catalog.save_bundle(item('legacy'))
            catalog.close()
            db=sqlite3.connect(path)
            db.execute('PRAGMA foreign_keys=OFF')
            for table in ('offer_search_values','offer_search_dates','offer_search_options','offer_search_option_dates',
                          'offer_search_option_axes','offer_search_cards','offer_search_facets','search_agency_state'):
                db.execute(f'DROP TABLE IF EXISTS {table}')
            db.execute('ALTER TABLE offer_search RENAME TO offer_search_new')
            old='''CREATE TABLE offer_search(
                result_id TEXT PRIMARY KEY,tour_id TEXT NOT NULL,agency_id TEXT NOT NULL,
                qualified INTEGER NOT NULL,checked REAL,valid_until REAL,origin_id TEXT,
                route_complete INTEGER,nights INTEGER,days INTEGER,bucket TEXT,trip_kind TEXT,
                price_irr TEXT,price_sort REAL,price_kind TEXT,stars REAL,availability TEXT,
                search_text TEXT,payload_json TEXT NOT NULL)'''
            db.execute(old)
            cols=['result_id','tour_id','agency_id','qualified','checked','valid_until','origin_id',
                  'route_complete','nights','days','bucket','trip_kind','price_irr','price_sort',
                  'price_kind','stars','availability','search_text','payload_json']
            names=','.join(cols)
            db.execute(f'INSERT INTO offer_search({names}) SELECT {names} FROM offer_search_new')
            for row in db.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='offer_search_new'").fetchall():
                if not row[0].startswith('sqlite_autoindex_'):
                    db.execute(f'DROP INDEX IF EXISTS "{row[0]}"')
            db.execute('DROP TABLE offer_search_new')
            db.execute("UPDATE catalog_meta SET value='offer-search-3' WHERE key='search_projection_version'")
            db.commit();db.close()

            with TourCatalog(path) as upgraded:
                columns={row[1] for row in upgraded.db.execute('PRAGMA table_info(offer_search)')}
                self.assertTrue({'family_id','hotel_key','accommodation_key','hotel_name_key','board_key','departure_sort'} <= columns)
                self.assertIsNotNone(upgraded.db.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name='offer_search_family'").fetchone())
                before=await UnifiedTours(path).search(SearchFilters())
                self.assertEqual(before['total'],1)
                rebuild(upgraded)
                after=await UnifiedTours(path).search(SearchFilters())
                self.assertEqual(after['total'],1)
