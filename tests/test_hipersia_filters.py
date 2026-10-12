"""Hipersia facts tested through the actual catalog/Mini App filter functions."""
import asyncio
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import ValidationError

from tests.test_hipersia import fixture, seed_archive
from tests.test_hipersia_relationships import bundle, table
from travel_crawlers.agencies.hipersia.normalize import meal_code, transport_mode
from travel_crawlers.agencies.hipersia.provider import HipersiaCrawler
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import TourFilters
from travel_crawlers.miniapp import BrowseFilters, MiniAppTours, current_bundle, exact_location_matches, future_dates, published_prices
from travel_crawlers.normalization import text_key
from travel_crawlers.service import TourQueryService


def compact(b):
    fields = ('product', 'variants', 'departures', 'hotels', 'accommodation_options', 'transport_options', 'offers')
    got = SimpleNamespace(**{key: getattr(b, key) for key in fields})
    got.search_text = text_key(' '.join([b.product.title, b.product.summary or '', b.product.description or '',
                                      *[h.name for h in b.hotels]]))
    return got


class HipersiaFilterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        root = Path(cls.temp.name)
        seed_archive(root / 'archive.sqlite3')
        async def load():
            with TourCatalog(root / 'catalog.sqlite3') as catalog:
                crawler = HipersiaCrawler(archive_db=root / 'archive.sqlite3')
                events = [e async for e in crawler.crawl(catalog)]
                assert events[-1].failed == 0
                return {b.product.source_tour_id: b for b in
                        (catalog.get_tour(row[0]) for row in catalog.db.execute('SELECT id FROM products'))}
        with patch('aiohttp.ClientSession', side_effect=AssertionError('fixture replay is offline')):
            cls.saved = asyncio.run(load())
        cls.service = TourQueryService(None)
        body = fixture('relationships-synthetic.html').replace('1401/11/20', '1405/12/01')
        body = body.replace('مدت: 7 روزه', 'مدت: 7 شب و 8 روزه').replace('مدت: 9 روزه', 'مدت: 9 شب و 10 روزه')
        body = body.replace('محل حرکت: تهران', 'محل حرکت: تهران<br>وسیله نقلیه اصلی: قطار')
        body = body.replace('محل حرکت: تبریز', 'محل حرکت: تبریز<br>وسیله نقلیه اصلی: اتوبوس')
        body = body.replace('وعده غذایی: BB', 'وعده غذایی: صبحانه').replace('COMPANION A</li>', 'COMPANION A | وعده غذایی: bb</li>')
        body = body.replace('SHARED HOTEL</li>', 'SHARED HOTEL | وعده غذایی: HB</li>')
        cls.owned_body = body
        _, cls.owned = bundle(body)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def matches(self, b, **filters):
        return [o for o in b.offers if self.service._offer_matches(o, b, TourFilters(**filters))]

    def test_exact_locations_source_names_and_no_invented_aliases(self):
        brazil = self.saved['90907'].product
        self.assertTrue(exact_location_matches(brazil.origin_options[0], 'فرودگاه امام خمینی'))
        self.assertFalse(exact_location_matches(brazil.origin_options[0], 'تهران'))
        self.assertTrue(exact_location_matches(brazil.destination_stops[0], 'سائوپائولو'))
        self.assertFalse(exact_location_matches(brazil.destination_stops[0], 'سائو'))
        self.assertEqual([l.name for l in brazil.destination_stops], ['سائوپائولو', 'مانائوس', 'ایگواسو', 'ریودوژانیرو'])
        self.assertFalse(self.saved['111689'].product.origin_options)
        self.assertTrue(all(l.code is None and not l.aliases for l in brazil.origin_options))

    def test_owned_exact_date_matches_and_unknown_schedules_do_not(self):
        b = self.owned
        day = b.departures[0].start.iso_date
        self.assertEqual(len(self.matches(b, start_date=day)), 2)
        self.assertFalse(self.matches(b, start_date='2099-01-01'))
        self.assertEqual(future_dates(b, b.offers), [day])
        for raw in ('با شما', '20 بهمن', '20 تا 22 بهمن 1405', '1405/12/01 تا 1405/12/05', '1405/12/01 و 1405/12/05'):
            _, unknown = bundle(self.owned_body.replace('1405/12/01', raw))
            self.assertTrue(all(o.departure_scope == 'unknown' for o in unknown.offers))
            self.assertFalse(self.matches(unknown, start_date=day))
            self.assertEqual(future_dates(unknown, unknown.offers), [])

    def test_nights_are_stated_or_owned_stays_not_days_minus_one(self):
        self.assertTrue(self.matches(self.saved['109102'], nights=8))
        self.assertFalse(self.matches(self.saved['109102'], nights=9))
        self.assertFalse(self.matches(self.saved['90907'], nights=11, include_expired=True))
        self.assertIsNone(self.saved['90907'].product.duration.nights)
        self.assertEqual([o.advertised_price_text for o in self.matches(self.owned, nights=7)], ['1,000 $'])
        self.assertEqual([o.advertised_price_text for o in self.matches(self.owned, nights=9)], ['2,000 $'])

    def test_stars_and_meals_are_same_offer_all_stays(self):
        self.assertEqual(len(self.matches(self.owned, hotel_stars_min=3, meal_plan='BB')), 1)
        self.assertEqual(len(self.matches(self.owned, hotel_stars_min=4, meal_plan='HB')), 1)
        self.assertFalse(self.matches(self.owned, hotel_stars_min=4, meal_plan='BB'))
        # China's known hotels have no associated rate: never borrow them.
        self.assertFalse(self.matches(self.saved['109102'], hotel_stars_min=4))
        self.assertFalse(self.matches(self.saved['109102'], meal_plan='BB'))

    def test_missing_group_duration_does_not_borrow_other_groups_nights(self):
        _, b = bundle(self.owned_body.replace('مدت: 9 شب و 10 روزه<br>', ''))
        self.assertIsNone(b.product.duration.nights)
        self.assertIn('partially_scoped_source_duration', b.product.quality_flags)
        self.assertEqual([o.advertised_price_text for o in self.matches(b, nights=7)], ['1,000 $'])
        self.assertEqual([o.advertised_price_text for o in self.matches(b, nights=9)], ['2,000 $'])

    def test_member_meal_vocabulary_unknown_and_raw_label(self):
        for raw, expected in [('bb','BB'), ('صبحانه','BB'), ('صبحانه و شام','HB'), ('سه وعده','FB'),
                              ('AI','AI'), ('uai','UAI'), ('UI','UI'), ('RO','RO'), ('پذیرایی ویژه',None), (None,None)]:
            self.assertEqual(meal_code(raw), expected)
        _, b = bundle(self.owned_body.replace('وعده غذایی: صبحانه', 'وعده غذایی: پذیرایی ویژه'))
        stay = b.accommodation_options[0].stay_items[0]
        self.assertIsNone(stay.meal_plan)
        self.assertEqual(stay.meal_plan_description, 'پذیرایی ویژه')
        self.assertFalse(self.matches(b, meal_plan='BB'))

    def test_transport_owned_origins_and_combined_filters(self):
        self.assertEqual([o.origin.name for o in self.owned.offers], ['تهران','تبریز'])
        self.assertEqual([l.name for l in self.owned.product.origin_options], ['تهران','تبریز'])
        self.assertEqual(len(self.matches(self.owned, transport_mode='train', nights=7)), 1)
        self.assertFalse(self.matches(self.owned, transport_mode='train', nights=9))
        self.assertEqual(len(self.matches(self.owned, transport_mode='bus', nights=9)), 1)
        self.assertFalse(self.matches(self.saved['111689'], transport_mode='flight'))
        for raw, mode in [('هواپیما تهران-سائوپائولو','flight'), ('قطار','train'), ('اتوبوس','bus'),
                          ('خودرو','car'), ('فری','ferry'), ('کروز','cruise'), ('پیاده','walking'),
                          ('وسیلۀ نقلیۀ توریستی (+ پرواز داخلی)','unknown'), ('قطار یا اتوبوس','unknown')]:
            self.assertEqual(transport_mode(raw), mode)

    def test_unbound_date_and_transport_cannot_borrow_other_group(self):
        _, b = bundle(self.owned_body.replace('aria-labelledby="headingB"','aria-labelledby="missing"'))
        rate = b.offers[1]
        self.assertEqual(rate.departure_scope, 'unknown')
        self.assertFalse(rate.departure_ids)
        self.assertIsNone(rate.origin)
        self.assertIsNone(rate.transport_option_id)
        self.assertIsNone(rate.variant_id)

    def test_currency_decimal_toman_and_unknown_traveler_room_basis(self):
        _, b = bundle(table('<tr class="servicePriceRow"><td>نرخ</td><td>1,234.50 تومان + 0 $</td></tr>'))
        parts = b.offers[0].price_lines[0].components
        self.assertEqual([(p.amount_decimal,p.currency_code) for p in parts], [('12345.00','IRR'),('0','USD')])
        self.assertEqual(parts[0].canonical_unit_factor, '10')
        self.assertTrue(all(isinstance(p.amount_decimal,str) for p in parts))
        self.assertEqual(published_prices(b.offers), [])
        self.assertTrue(all(o.price_lines[0].traveler_category == 'unspecified' and
                            o.price_lines[0].room_occupancy is None for o in self.saved['90907'].offers))
        self.assertEqual(published_prices(self.saved['90907'].offers), [])
        _, malformed = bundle(table('<tr class="servicePriceRow"><td>نرخ</td><td>12,34 تومان</td></tr>'))
        self.assertFalse(malformed.offers[0].price_lines)

    def test_actual_miniapp_query_hotel_price_and_sort_logic_in_isolated_diagnostic(self):
        # Deliberate TEST-ONLY gate override exercises inner filters; publication
        # never changes to current in normalized records or production code.
        browser = MiniAppTours()
        browser.records = [compact(self.owned)]
        with patch('travel_crawlers.miniapp.current_bundle', return_value=True):
            self.assertEqual(len(browser._matches(BrowseFilters(query='ساختار'))), 1)
            self.assertFalse(browser._matches(BrowseFilters(query='absent')))
            self.assertEqual(len(browser._matches(BrowseFilters(hotel_name='companion a', meal_plan='BB'))), 1)
            self.assertFalse(browser._matches(BrowseFilters(hotel_name='companion b', meal_plan='BB')))
            self.assertFalse(browser._matches(BrowseFilters(hotel_name='missing')))
            for currency in ('IRR','USD','EUR'):
                self.assertFalse(browser._matches(BrowseFilters(currency=currency)))
            self.assertFalse(browser._matches(BrowseFilters(price_min='0')))
            self.assertFalse(browser._matches(BrowseFilters(price_max='10000')))
            for order in ('title','newest','departure','price_asc','price_desc','stars'):
                self.assertEqual(len(browser._matches(BrowseFilters(sort=order))), 1)

    def test_listing_freshness_historical_flags_and_agency_boundary(self):
        for b in self.saved.values():
            self.assertIsNone(b.product.currently_offered)
            self.assertIsNone(b.product.listing_checked_at)
            self.assertEqual(b.product.current_listing_urls, [])
            self.assertTrue(b.product.extra_attributes['publication_listing']['checked_at'])
            self.assertTrue(b.product.extra_attributes['publication_listing']['urls'])
            self.assertFalse(current_bundle(b))
        b = self.owned.model_copy(deep=True)
        b.product.currently_offered = True  # synthetic positive-evidence gate mechanism
        b.product.current_listing_urls = ['https://www.hipersia.com/servicelist?menuId=5']
        b.product.listing_checked_at = datetime.now(timezone.utc).isoformat()
        self.assertTrue(current_bundle(b))
        for bad in ('2000-01-01T00:00:00+00:00', '2099-01-01T00:00:00+00:00', '2026-10-12', 'invalid'):
            b.product.listing_checked_at = bad
            self.assertFalse(current_bundle(b))
        browser = MiniAppTours()
        browser.records = [compact(v) for v in self.saved.values()]
        for scope in ('listed','all','unlisted'):
            self.assertFalse(browser._matches(BrowseFilters(listing_scope=scope, include_expired=True, include_excluded=True)))
        with self.assertRaises(ValidationError):
            BrowseFilters(agency_id='hipersia')
