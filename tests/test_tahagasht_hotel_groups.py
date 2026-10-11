"""Published card boundaries bind repeated hotel combinations to their rates."""
from contextlib import closing
import copy
import json
import sqlite3
import unittest
from pathlib import Path

from travel_crawlers.agencies.tahagasht.entities import SCHEMA, save
from travel_crawlers.agencies.tahagasht.html import entities
from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
from travel_crawlers.domain import RawTourObservation, TourReference

FIXTURES = Path(__file__).parent / "fixtures/tahagasht"
URL = "https://www.tahagasht.com/tours/item/phuket-pattaya-mahan-7night"


def observation(data):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE pages(url TEXT PRIMARY KEY)")
        db.execute("INSERT INTO pages VALUES(?)", (URL,))
        db.executescript(SCHEMA)
        save(db, URL, "fixture", copy.deepcopy(data))
        payload = {"detail": dict(db.execute("SELECT * FROM tour_details").fetchone()),
                   "memberships": [], "listing_records": []}
        for table in ["tour_hotels", "tour_hotel_attributes", "tour_prices"]:
            payload[table] = [dict(r) for r in db.execute("SELECT * FROM " + table)]
    return RawTourObservation(reference=TourReference(id="fixture", agency_id="tahagasht", source_url=URL,
                              source_kind="detail_page", source_key=URL),
                              observed_at="2026-10-11T15:00:00+00:00", payload=payload)


class HotelGroupTests(unittest.TestCase):
    def parsed(self, name="hotel-combinations.html"):
        return entities((FIXTURES / name).read_text(), URL, [])

    def test_source_members_and_displayed_price_fidelity(self):
        data = self.parsed()["tour"]
        self.assertEqual(len(data["prices"]), 15)
        first = data["hotels"][0]["attributes"]
        self.assertEqual(first["priceGroupOrdinal"], 0)
        self.assertEqual([m["name"] for m in first["priceGroupMembers"]], ["ROYAL PARADISE", "CENTARA PATTAYA"])
        self.assertEqual([m["attributes"]["city"] for m in first["priceGroupMembers"]], ["PHUKET", "PATTAYA"])
        self.assertEqual(data["prices"][0]["components"][0]["amount_text"], "246,690,000")
        self.assertNotEqual(first["priceTwoBed"], "246690000")
        for i, row in enumerate(data["prices"]):
            self.assertEqual(row["components"][0]["hotel_group_ordinal"], i // 5)

    def test_repeated_first_hotel_has_distinct_complete_combinations(self):
        bundle = TahagashtCrawler().normalize_tour(observation(self.parsed()))
        hotels = {h.id: h for h in bundle.hotels}
        combos = [[hotels[s.hotel_id].name for s in a.stay_items] for a in bundle.accommodation_options]
        self.assertEqual(combos, [["ROYAL PARADISE", "CENTARA PATTAYA"], ["DUANGJITT", "PATTAYA SEA VIEW"], ["DUANGJITT", "VISTA PATTAYA"]])
        self.assertEqual(len(bundle.offers), 3)
        self.assertEqual(len({o.accommodation_option_id for o in bundle.offers}), 3)
        self.assertEqual([o.price_lines[0].components[0].amount_decimal for o in bundle.offers], ["2466900000", "2617100000", "2631700000"])
        self.assertTrue(all(len(o.price_lines) == 5 for o in bundle.offers))
        self.assertTrue(all(h.star_rating == 4 for h in hotels.values()))
        self.assertTrue(all(s.meal_plan == "BB" and s.nights is None for a in bundle.accommodation_options for s in a.stay_items))
        self.assertFalse(any("accommodation_not_bound_to_price" in o.quality_flags for o in bundle.offers))

    def test_three_city_card(self):
        bundle = TahagashtCrawler().normalize_tour(observation(self.parsed("hotel-three-city.html")))
        self.assertEqual([h.name for h in bundle.hotels], ["Jiraporn Patong", "Welcome Plaza", "Pj Watergate"])
        self.assertEqual([h.location.city for h in bundle.hotels], ["PHUKET", "PATTAYA", "BANGKOK"])
        self.assertEqual(len(bundle.accommodation_options), 1)
        self.assertEqual(len(bundle.accommodation_options[0].stay_items), 3)
        self.assertEqual(bundle.offers[0].accommodation_option_id, bundle.accommodation_options[0].id)

    def test_single_hotel_keeps_stars_nights_meals_and_rates(self):
        bundle = TahagashtCrawler().normalize_tour(observation(self.parsed("hotel-single.html")))
        self.assertEqual((bundle.hotels[0].name, bundle.hotels[0].star_rating), ("MELIKE", 3))
        stay = bundle.accommodation_options[0].stay_items[0]
        self.assertEqual((stay.nights, stay.meal_plan), (6, "BB"))
        self.assertEqual(bundle.offers[0].price_lines[0].components[0].amount_decimal, "690900000")

    def test_all_currency_components_retain_card_context(self):
        body = '<div class="tours-item-page"><h1>Example</h1><div class="hotelPrice"><div class="card" data-hotel-name="A"><h6>A</h6><div class="priceItem"><small>2 تخته هر نفر</small><div class="priceItemToman"><span>100</span><i class="icon-toman"></i></div><div class="priceItemDollar"><span>10</span><p>دلار</p></div></div></div></div></div>'
        data = entities(body, URL, [])
        parts = data["tour"]["prices"][0]["components"]
        self.assertEqual([p["hotel_group_ordinal"] for p in parts], [0, 0])
        bundle = TahagashtCrawler().normalize_tour(observation(data))
        self.assertIsNotNone(bundle.offers[0].accommodation_option_id)
        self.assertEqual([c.currency_code for c in bundle.offers[0].price_lines[0].components], ["IRR", "USD"])

    def test_unknown_or_conflicting_card_does_not_bind_by_first_hotel(self):
        raw = observation(self.parsed())
        for row in raw.payload["tour_prices"][:5]:
            parts = json.loads(row["components_json"])
            parts[0]["hotel_group_ordinal"] = 999
            parts[0]["hotel_name"] = "ROYAL PARADISE"
            row["components_json"] = json.dumps(parts)
        bundle = TahagashtCrawler().normalize_tour(raw)
        self.assertIsNone(bundle.offers[0].accommodation_option_id)
        self.assertEqual(len(bundle.offers[0].price_lines), 5)

    def test_incomplete_member_extraction_stays_unbound(self):
        data = self.parsed()
        data["tour"]["hotels"][0]["attributes"].pop("priceGroupMembers")
        bundle = TahagashtCrawler().normalize_tour(observation(data))
        self.assertIsNone(bundle.offers[0].accommodation_option_id)

    def test_partial_member_list_stays_unbound(self):
        data = self.parsed()
        data['tour']['hotels'][0]['attributes']['priceGroupMembers'].pop()
        bundle = TahagashtCrawler().normalize_tour(observation(data))
        self.assertIsNone(bundle.offers[0].accommodation_option_id)

    def test_missing_member_meal_is_not_inherited_from_card(self):
        data = self.parsed()
        data['tour']['hotels'][0]['attributes']['priceGroupMembers'][0]['attributes']['roomService'] = ''
        bundle = TahagashtCrawler().normalize_tour(observation(data))
        stays = bundle.accommodation_options[0].stay_items
        self.assertIsNone(stays[0].meal_plan)
        self.assertEqual(stays[1].meal_plan, 'BB')


if __name__ == "__main__":
    unittest.main()
