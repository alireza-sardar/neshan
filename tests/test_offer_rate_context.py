"""Rate-to-hotel inspection must not cross-associate or multiply totals."""

import json
import tempfile
import unittest
from pathlib import Path

from tests.test_travel_catalog import bundle
from travel_crawlers.catalog import OFFER_RATE_CONTEXT_SQL, TourCatalog
from travel_crawlers.domain import AccommodationOption, Hotel, Offer, StayItem


class RateContextTests(unittest.TestCase):
    def test_distinct_hotels_unknown_ad_and_ordered_stays(self):
        b = bundle()
        b.hotels.append(Hotel(id="example:other", agency_id="example", name="هتل دوم"))
        b.accommodation_options.append(AccommodationOption(id="example:route", agency_id="example", tour_id=b.product.id,
            stay_items=[StayItem(hotel_id="example:other", nights=2, meal_plan="HB"),
                        StayItem(hotel_id="example:hotel", nights=3, meal_plan="BB")]))
        alternate = b.offers[0].model_copy(deep=True)
        alternate.id = "example:alternate"
        alternate.accommodation_option_id = "example:route"
        alternate.price_lines[0].id = "example:alt-line"
        alternate.price_lines[0].offer_id = alternate.id
        alternate.price_lines[0].components[0].id = "example:alt-amount"
        alternate.price_lines[0].components[0].amount_decimal = "250"
        alternate.price_lines[0].original_label = "اتاق 2 تخته"
        b.offers.extend([alternate, Offer(id="example:advert", agency_id="example", tour_id=b.product.id,
                                         advertised_price_text="از 100 دلار", price_kind="from")])
        with tempfile.TemporaryDirectory() as temp, TourCatalog(Path(temp) / "catalog.db") as db:
            db.save_bundle(b)
            rows = [dict(r) for r in db.db.execute("SELECT * FROM offer_rate_context ORDER BY offer_id,stay_ordinal")]
            first = next(r for r in rows if r["offer_id"] == "example:offer")
            self.assertEqual(first["hotel_name"], "Five Star")
            self.assertEqual(json.loads(first["components_json"])[0]["amount_decimal"], "100")
            route = [r for r in rows if r["offer_id"] == alternate.id]
            self.assertEqual([(r["stay_ordinal"],r["hotel_name"],r["meal_plan"]) for r in route],
                             [(0,"هتل دوم","HB"),(1,"Five Star","BB")])
            self.assertTrue(all(json.loads(r["components_json"])[0]["amount_decimal"] == "250" for r in route))
            self.assertEqual(route[0]["original_label"], "اتاق 2 تخته")
            ad = next(r for r in rows if r["offer_id"] == "example:advert")
            self.assertEqual(ad["association_status"], "unbound")
            self.assertIsNone(ad["hotel_id"])
            self.assertIsNone(ad["price_line_id"])
            snapshot = db.db.execute("SELECT bundle_json FROM products").fetchone()[0]
            versions = db.db.execute("SELECT count(*) FROM bundle_versions").fetchone()[0]
            db.db.execute("DROP VIEW offer_rate_context")
            db.db.executescript(OFFER_RATE_CONTEXT_SQL)
            self.assertEqual(db.db.execute("SELECT bundle_json FROM products").fetchone()[0], snapshot)
            self.assertEqual(db.db.execute("SELECT count(*) FROM bundle_versions").fetchone()[0], versions)
            self.assertEqual(db.db.execute("SELECT count(*) FROM offer_rate_context").fetchone()[0], 4)


if __name__ == "__main__":
    unittest.main()
