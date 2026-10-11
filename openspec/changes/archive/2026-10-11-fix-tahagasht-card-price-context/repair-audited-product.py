"""One-product correction using previously checked live + archived icon evidence.

Run from the repository root with PYTHONPATH=. and the project virtualenv.
This is an audit-specific migration, not a general catalog-refresh command.
"""

import asyncio
import copy
import fcntl
import hashlib
import json
import sqlite3
from pathlib import Path

from travel_crawlers.agencies.tahagasht.config import DEFAULT_DB
from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
from travel_crawlers.catalog import DEFAULT_CATALOG, TourCatalog
from travel_crawlers.domain import TourReference

URL = 'https://www.tahagasht.com/tours/item/kusadasi-iran-air-tour-6n'
ID = 'tahagasht:tour:ca3b5df0572b7a00248e6987b49f'
CHANGE = Path(__file__).resolve().parent


def fingerprint(db, sql, args=()):
    digest = hashlib.sha256()
    count = 0
    for row in db.execute(sql, args):
        digest.update(json.dumps(list(row), ensure_ascii=False, separators=(',', ':')).encode())
        count += 1
    return {'rows': count, 'sha256': digest.hexdigest()}


def comparable_rates(db):
    rows = [list(r) for r in db.execute('''SELECT hotel_id,hotel_name,hotel_stars,meal_plan,nights,
        price_line_id,original_label,room_occupancy,bed_requirement,charge_basis,components_json
        FROM offer_rate_context WHERE tour_id=? AND hotel_id IS NOT NULL
        ORDER BY hotel_id,price_line_id''', (ID,))]
    for row in rows:
        # Source IDs change when the same observation is re-extracted with new
        # unit evidence; compare every monetary fact independently of provenance.
        row[-1] = [{k:v for k,v in c.items() if k != 'source_ids'} for c in json.loads(row[-1])]
    return rows


async def main():
    audit = json.loads(Path('var/health/tahagasht-rates-cdp/category-unit-evidence.json').read_text())
    assert len(audit['categories']) == 3 and audit['operator_tabs_preserved']
    with DEFAULT_DB.with_suffix('.lock').open('a+') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with sqlite3.connect(DEFAULT_DB) as archive:
            before_raw = fingerprint(archive, 'SELECT id,url,observed_at,sha256 FROM page_versions ORDER BY id')
            saved_members = []
            with archive:
                for category in audit['categories']:
                    assert category['http_status'] == 200 and category['card']['visible']
                    assert category['archived_prices'] == category['card']['prices']
                    rows = archive.execute('''SELECT i.ordinal,i.item_key,i.data_json FROM tour_category_items i
                        JOIN tour_listing_catalog c ON c.item_key=i.item_key
                        WHERE i.seed_url=? AND c.item_url=?''', (category['url'], URL)).fetchall()
                    assert len(rows) == 1
                    ordinal, key, encoded = rows[0]
                    card = json.loads(encoded)
                    old_prices = card['prices']
                    prices = copy.deepcopy(category['archived_prices'])
                    fields = ('label', 'amount_text', 'display')
                    assert [[p.get(k) for k in fields] for p in old_prices] == [[p.get(k) for k in fields] for p in prices]
                    for price in prices:
                        assert price['unit'] == 'تومان' and not price['unit_conflict']
                        for evidence in price['unit_evidence']:
                            evidence['archive_version'] = category['archive_version']
                    card['prices'] = prices
                    archive.execute('UPDATE tour_category_items SET data_json=? WHERE seed_url=? AND ordinal=?',
                                    (json.dumps(card, ensure_ascii=False), category['url'], ordinal))
                    saved_members.append({'seed_url': category['url'], 'ordinal': ordinal, 'item_key': key,
                                          'old_prices': old_prices, 'prices': prices})
                assert len({m['item_key'] for m in saved_members}) == 1
                key = saved_members[0]['item_key']
                latest = json.loads(archive.execute('SELECT latest_data_json FROM tour_listing_catalog WHERE item_key=?', (key,)).fetchone()[0])
                assert [[p.get(k) for k in fields] for p in latest['prices']] == [[p.get(k) for k in fields] for p in saved_members[0]['prices']]
                latest['prices'] = saved_members[0]['prices']
                archive.execute('UPDATE tour_listing_catalog SET latest_data_json=? WHERE item_key=?', (json.dumps(latest, ensure_ascii=False), key))
            assert before_raw == fingerprint(archive, 'SELECT id,url,observed_at,sha256 FROM page_versions ORDER BY id')

        crawler = TahagashtCrawler()
        raw = await crawler.collect_tour(TourReference(id=ID, agency_id='tahagasht', source_url=URL,
                                                     source_kind='detail_page', source_key=URL))
        rebuilt = crawler.normalize_tour(raw)
        with TourCatalog(DEFAULT_CATALOG) as catalog:
            db = catalog.db
            before_others = fingerprint(db, 'SELECT id,data_json FROM products WHERE id<>? ORDER BY id', (ID,))
            before_rates = comparable_rates(db)
            before_times = [list(r) for r in db.execute('SELECT id,observed_at FROM offers WHERE tour_id=? ORDER BY id', (ID,))]
            before_product = json.loads(db.execute('SELECT data_json FROM products WHERE id=?', (ID,)).fetchone()[0])
            before_history = {tuple(r) for r in db.execute('SELECT tour_id,content_hash FROM bundle_versions')}
            assert rebuilt.product.listing_checked_at == before_product['listing_checked_at']
            assert rebuilt.product.currently_offered == before_product['currently_offered']
            assert len(rebuilt.offers) == 13
            sha = catalog.save_bundle(rebuilt)
            assert before_others == fingerprint(db, 'SELECT id,data_json FROM products WHERE id<>? ORDER BY id', (ID,))
            assert before_rates == comparable_rates(db)
            assert before_times == [list(r) for r in db.execute('SELECT id,observed_at FROM offers WHERE tour_id=? ORDER BY id', (ID,))]
            after_history = {tuple(r) for r in db.execute('SELECT tour_id,content_hash FROM bundle_versions')}
            assert before_history <= after_history
            assert len(after_history - before_history) <= 1  # Safe idempotent rerun.
            ads = [dict(r) for r in db.execute('''SELECT offer_id,source_url,price_kind,components_json
                FROM offer_rate_context WHERE tour_id=? AND hotel_id IS NULL ORDER BY offer_id''', (ID,))]
            assert len(ads) == 3 and all(a['price_kind'] == 'from' for a in ads)
            for ad in ads:
                c = json.loads(ad['components_json'])[0]
                assert (c['amount_decimal'], c['currency_code'], c['charge_basis']) == ('690900000', 'IRR', 'unknown')
            report = {'tour_id': ID, 'catalog_bundle_sha256': sha, 'archive_captures_unchanged': before_raw,
                      'other_products_unchanged': before_others, 'hotel_rate_rows_unchanged': len(before_rates),
                      'offer_observation_times_unchanged': True, 'listing_checked_at_unchanged': rebuilt.product.listing_checked_at,
                      'previous_bundle_versions_retained': len(before_history), 'added_bundle_versions': len(after_history - before_history),
                      'saved_members': saved_members, 'corrected_advertisements': ads}
            (CHANGE / 'data-correction.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
            print(json.dumps({k:v for k,v in report.items() if k not in {'saved_members','corrected_advertisements'}}, ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
