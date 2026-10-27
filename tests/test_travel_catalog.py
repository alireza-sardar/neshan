"""Cross-agency contract, persistence, source binding and price integrity tests."""

import asyncio
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer
from pydantic import ValidationError

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.catalog import TourCatalog, content_hash
from travel_crawlers.catalog_api import create_app
from travel_crawlers.domain import (
    AccommodationOption,
    AgencyIdentity,
    CrawlerCapabilities,
    DateSpec,
    DepartureOption,
    Evidence,
    Hotel,
    Location,
    MoneyComponent,
    NormalizedTourBundle,
    Offer,
    Party,
    PriceLine,
    QuoteRequest,
    RawTourObservation,
    StayItem,
    TourFilters,
    TourProduct,
    TourReference,
    TourVariant,
    Traveler,
)
from travel_crawlers.normalization import decimal_amount, money_component, parse_dates
from travel_crawlers.service import TourQueryService, price_party

AT = "2026-10-11T00:00:00+00:00"


def bundle(agency="example", amount="100"):
    from travel_crawlers.domain import SourceObservation
    prefix = agency + ":"
    tour = prefix + "tour"
    source = prefix + "source"
    meta = {"agency_id": agency, "source_ids": [source], "observed_at": AT}
    line = PriceLine(id=prefix + "adult", offer_id=prefix + "offer", traveler_category="adult",
                     room_occupancy=2, charge_basis="per_person", source_ids=[source], components=[
                         MoneyComponent(id=prefix + "amount", amount_decimal=amount, currency_code="USD", amount_status="known",
                                        component_type="package", charge_basis="per_person", mandatory=True, source_ids=[source])])
    return NormalizedTourBundle(
        agency=AgencyIdentity(id=agency, slug=agency, name=agency, website_url="https://example.test"),
        product=TourProduct(id=tour, title="تور دبی Dubai", canonical_url="https://example.test/tour", duration={"nights": 4},
                            destination_stops=[Location(city="Dubai", names_by_language={"fa": "دبی", "en": "Dubai"})], **meta),
        variants=[TourVariant(id=prefix + "variant", tour_id=tour, duration={"nights": 4}, **meta)],
        departures=[DepartureOption(id=prefix + "departure", tour_id=tour, schedule_type="fixed",
                                   start=DateSpec(iso_date="2099-01-01", precision="day", year_known=True), **meta)],
        hotels=[Hotel(id=prefix + "hotel", name="Five Star", star_rating=5, **meta)],
        accommodation_options=[AccommodationOption(id=prefix + "stay", tour_id=tour,
                                                   stay_items=[StayItem(hotel_id=prefix + "hotel", nights=4, meal_plan="BB")], **meta)],
        offers=[Offer(id=prefix + "offer", tour_id=tour, variant_id=prefix + "variant", departure_scope="specified",
                      departure_ids=[prefix + "departure"], accommodation_option_id=prefix + "stay",
                      price_lines=[line], price_kind="exact", price_completeness="complete", requires_confirmation=False, availability_status="available", **meta)],
        sources=[SourceObservation(id=source, agency_id=agency, source_url="https://example.test/tour", observed_at=AT,
                                   source_type="detail_page", content_hash=content_hash({"price": amount}), raw_payload={"price": amount})],
        evidence=[Evidence(id=prefix + "proof", entity_id=prefix + "amount", field_path="amount_decimal", source_id=source,
                           raw_value=amount, extraction_method="fixture", observed_at=AT)])


class ExampleCrawler(BaseTravelCrawler):
    def __init__(self, agency="example", amount="100", fail=False):
        self._bundle, self.fail = bundle(agency, amount), fail

    @property
    def agency(self):
        return self._bundle.agency

    @property
    def capabilities(self):
        return CrawlerCapabilities()

    async def discover_tours(self, scope):
        yield TourReference(id=self._bundle.product.id, agency_id=self.agency.id, source_url="https://example.test/tour", source_kind="detail", source_key="tour")

    async def collect_tour(self, reference):
        if self.fail:
            raise ValueError("Temporary provider failure")
        return RawTourObservation(reference=reference, observed_at=AT, payload={"amount": self._bundle.offers[0].price_lines[0].components[0].amount_decimal})

    def normalize_tour(self, observation):
        return self._bundle


class DomainTests(unittest.TestCase):
    def test_contract_requires_all_abstract_methods(self):
        with self.assertRaises(TypeError):
            BaseTravelCrawler()

    def test_rejects_mismatched_offer_and_money_floats(self):
        data = bundle().model_dump(mode="json")
        data["offers"][0]["price_lines"][0]["offer_id"] = "another"
        with self.assertRaises(ValidationError):
            NormalizedTourBundle.model_validate(data)
        with self.assertRaises(ValidationError):
            MoneyComponent(id="float", amount_decimal=0.1, currency_code="USD", amount_status="known")

    def test_missing_year_is_not_filled_and_jalali_conversion_is_explicit(self):
        _, missing = parse_dates("۲۰ دی")
        self.assertIsNone(missing[0].iso_date)
        self.assertFalse(missing[0].year_known)
        _, exact = parse_dates("09 دی 1404")
        self.assertEqual(exact[0].iso_date, "2025-12-30")
        self.assertEqual(exact[0].value_status, "derived")
        kind, window = parse_dates("1 تا 30 مهر")
        self.assertEqual(kind, "window")
        self.assertEqual([x.original_day for x in window], [1, 30])

    def test_toman_zero_and_unavailable_are_distinct(self):
        c = money_component("m", {"amount_text": "۱۰,۰۰۰", "unit": "تومان"}, source_ids=[])
        self.assertEqual((c.amount_decimal, c.currency_code, c.original_unit), ("100000", "IRR", "تومان"))
        self.assertEqual(decimal_amount(0), "0")
        zero = money_component("zero", {"amount_text": "0", "unit": "USD"}, source_ids=[])
        na = money_component("na", {"amount_text": "NA"}, source_ids=[])
        self.assertEqual(zero.amount_status, "known")
        self.assertEqual(na.amount_status, "unavailable")


class CatalogTests(unittest.TestCase):
    def test_product_replacement_foreign_keys_are_indexed(self):
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            indexes = {row[0] for row in c.db.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'")}
            self.assertTrue({
                "variants_tour", "departures_tour", "hotels_tour",
                "accommodation_options_tour", "accommodation_stays_hotel",
                "transport_options_tour", "transport_segments_transport",
                "offers_variant", "offers_accommodation", "offers_transport",
                "offer_departures_departure", "price_lines_offer",
                "price_components_offer", "price_components_line",
                "sources_tour", "evidence_tour", "evidence_source",
                "offer_search_tour",
            }.issubset(indexes))

    def test_bounded_write_batch_commits_at_limit_and_rolls_back_tail(self):
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            observer = sqlite3.connect(c.path)
            try:
                with self.assertRaisesRegex(RuntimeError, "stop"):
                    with c.write_batch(max_operations=2):
                        c.save_bundle(bundle("first"))
                        self.assertEqual(observer.execute("SELECT COUNT(*) FROM products").fetchone()[0], 0)
                        c.save_checkpoint("first", "one", "hash", "v", "complete", "first:tour")
                        self.assertEqual(observer.execute("SELECT COUNT(*) FROM products").fetchone()[0], 1)
                        c.save_bundle(bundle("tail"))
                        raise RuntimeError("stop")
                self.assertIsNotNone(c.get_tour("first:tour"))
                self.assertIsNone(c.get_tour("tail:tour"))
            finally:
                observer.close()

    def test_history_update_is_atomic_and_preserves_source_evidence(self):
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            c.save_bundle(bundle())
            c.save_bundle(bundle())
            self.assertEqual(len(c.versions("example:tour")), 1)
            c.save_bundle(bundle(amount="200"))
            self.assertEqual(len(c.versions("example:tour")), 2)
            self.assertEqual(c.get_source("example:source").raw_payload["price"], "200")
            self.assertEqual(c.get_evidence("example:amount", "amount_decimal")[0]["raw_value"], "200")
            self.assertEqual(c.stats()["foreign_key_violations"], 0)
            self.assertEqual(c.db.execute("SELECT COUNT(*) FROM catalog_search").fetchone()[0], 1)

    def test_two_providers_resume_independently_and_retry_failure(self):
        async def exercise(c):
            first = [e async for e in ExampleCrawler().crawl(c)]
            other = [e async for e in ExampleCrawler("other").crawl(c)]
            again = [e async for e in ExampleCrawler().crawl(c)]
            failure = [e async for e in ExampleCrawler("failing", fail=True).crawl(c)]
            retry = [e async for e in ExampleCrawler("failing").crawl(c)]
            self.assertEqual((first[-1].saved, other[-1].saved, again[-1].skipped), (1, 1, 1))
            self.assertEqual(failure[-1].failed, 1)
            self.assertEqual(retry[-1].saved, 1)
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            asyncio.run(exercise(c))
            self.assertEqual(c.stats()["counts"]["products"], 3)

    def test_search_filters_bind_hotel_and_meal_to_the_same_offer(self):
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            b = bundle()
            b.accommodation_options[0].stay_items[0].meal_plan = "RO"
            b.hotels.append(Hotel(id="example:budget_hotel", agency_id="example", name="Budget", star_rating=3))
            b.accommodation_options.append(AccommodationOption(id="example:budget_stay", agency_id="example", tour_id=b.product.id,
                                                               stay_items=[StayItem(hotel_id="example:budget_hotel", nights=4, meal_plan="BB")]))
            b.offers.append(Offer(id="example:budget_offer", agency_id="example", tour_id=b.product.id, accommodation_option_id="example:budget_stay"))
            c.save_bundle(b)
            service = TourQueryService(c)
            self.assertEqual(service.search_tours(TourFilters(destination="دبی"))["total"], 1)
            self.assertEqual(service.search_tours(TourFilters(hotel_stars_min=5, meal_plan="BB"))["total"], 0)
            self.assertEqual(service.search_tours(TourFilters(hotel_stars_min=5, meal_plan="RO"))["total"], 1)

    def test_unknown_date_does_not_match_exact_date(self):
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            b = bundle()
            b.departures[0].start = parse_dates("ویژه دی")[1][0]
            b.offers[0].departure_scope = "unknown"
            c.save_bundle(b)
            self.assertEqual(TourQueryService(c).search_tours(TourFilters(start_date="2099-01-01"))["total"], 0)

    def test_export_round_trip_keeps_unknown_and_raw_fields(self):
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            b = bundle()
            b.product.extra_attributes = {"unknown_vendor_field": {"value": "نمونه"}}
            c.save_bundle(b)
            output = Path(temporary) / "data.jsonl"
            c.export(output)
            decoded = NormalizedTourBundle.model_validate_json(output.read_text().strip())
            self.assertEqual(decoded.product.extra_attributes, b.product.extra_attributes)

    def test_verification_detects_corrupted_original_source(self):
        from travel_crawlers.catalog_verify import verify_catalog
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            c.save_bundle(bundle())
            self.assertTrue(verify_catalog(c)["passed"])
            c.db.execute("UPDATE sources SET content_hash='wrong'")
            c.db.commit()
            report = verify_catalog(c)
            self.assertFalse(report["passed"])
            self.assertEqual(report["source_checksum_failures"], ["example:source"])


class PricingTests(unittest.TestCase):
    def party(self):
        return Party(travelers=[{"id": "a1", "category": "adult"}, {"id": "a2", "category": "adult"}], room_occupancy=2)

    def test_exact_party_total_and_mixed_currencies_stay_separate(self):
        offer = bundle().offers[0]
        offer.price_lines[0].components.append(MoneyComponent(id="eur", amount_decimal="20", currency_code="EUR", amount_status="known", charge_basis="per_person"))
        priced = price_party(offer, self.party())
        self.assertEqual(priced["complete_total"], {"USD": "200", "EUR": "40"})

    def test_unknown_component_never_becomes_zero(self):
        offer = bundle().offers[0]
        offer.price_lines[0].components.append(MoneyComponent(id="flight", amount_status="unpriced", mandatory=True))
        priced = price_party(offer, self.party())
        self.assertIsNone(priced["complete_total"])
        self.assertEqual(priced["status"], "partial")

    def test_child_age_and_bed_rules_are_required(self):
        offer = bundle().offers[0]
        offer.price_lines.append(PriceLine(id="child", offer_id=offer.id, traveler_category="child", age_min=4, age_max=12,
                                           bed_requirement="with_bed", charge_basis="per_person", components=[
                                               MoneyComponent(id="child_amount", amount_decimal="50", currency_code="USD", amount_status="known", charge_basis="per_person")]))
        party = self.party()
        party.travelers.append(Traveler(id="c1", category="child", age=5))
        party = Party.model_validate(party.model_dump())
        self.assertIsNone(price_party(offer, party)["complete_total"])
        party.travelers[-1].bed_requirement = "with_bed"
        self.assertEqual(price_party(offer, party)["complete_total"], {"USD": "250"})
        party.travelers[-1].age = 4
        self.assertIsNone(price_party(offer, party)["complete_total"])

    def test_indicative_price_never_becomes_confirmed_quote(self):
        offer = bundle().offers[0]
        offer.price_kind = "indicative"
        offer.requires_confirmation = True
        priced = price_party(offer, self.party())
        self.assertIsNone(priced["complete_total"])
        self.assertEqual(priced["published_components_total"], {"USD": "200"})
        self.assertEqual(priced["status"], "indicative")

    def test_occupancy_mismatch_does_not_select_cheapest_adult_rate(self):
        offer = bundle().offers[0]
        party = Party(travelers=[{"id": "solo", "category": "adult"}], room_occupancy=1)
        self.assertEqual(price_party(offer, party)["status"], "needs_quote")

    def test_exact_amount_without_complete_cost_coverage_is_not_complete(self):
        offer = bundle().offers[0]
        offer.price_completeness = "unknown"
        self.assertIsNone(price_party(offer, self.party())["complete_total"])


class TahagashtMappingTests(unittest.TestCase):
    def observation(self):
        return RawTourObservation(
            reference=TourReference(id="tahagasht:test", agency_id="tahagasht", source_url="https://www.tahagasht.com/tours/item/test", source_kind="detail_page", source_key="test"),
            observed_at=AT, payload={"detail": {"title": "تور دبی", "itinerary": "دبی", "info_json": json.dumps([
                {"label": "تاریخ شروع تور", "value": "ویژه دی"}, {"label": "تعداد شب و روز", "value": "4 شب و 5 روز"}]),
                "conditions": "هزینه کودک زیر 2 سال 4/000/000 تومان است. پرداخت 50٪ از مبلغ تور الزامی است. تور غیر قابل استرداد است",
                "inclusions_json": "[]", "pdf_links_json": "[]"},
                "tour_hotels": [{"ordinal": 0, "name": "A", "description": "4 شب", "links_json": "[]", "images_json": "[]"},
                                {"ordinal": 1, "name": "B", "description": "4 شب", "links_json": "[]", "images_json": "[]"}],
                "tour_hotel_attributes": [{"hotel_ordinal": 0, "attributes_json": '{"stars":"5","city":"Dubai","roomService":"BB"}'}],
                "tour_prices": [{"ordinal": 0, "traveler_room_label": "2 تخته هر نفر", "original_text": "100 تومان", "components_json": '[{"amount_text":"100","unit":"تومان","hotel_name":"A"}]'},
                                {"ordinal": 1, "traveler_room_label": "2 تخته هر نفر", "original_text": "200 تومان", "components_json": '[{"amount_text":"200","unit":"تومان","hotel_name":"B"}]'}],
                "listing_records": [], "memberships": []})

    def test_prices_remain_bound_to_each_hotel_and_policy_is_not_discount(self):
        from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
        result = TahagashtCrawler().normalize_tour(self.observation())
        self.assertEqual(len(result.offers), 2)
        self.assertEqual(len({o.accommodation_option_id for o in result.offers}), 2)
        adult_amounts = sorted(o.price_lines[0].components[0].amount_decimal for o in result.offers)
        self.assertEqual(adult_amounts, ["1000", "2000"])
        self.assertEqual(result.offers[0].payment_policy.deposit_percentage, 50)
        self.assertEqual(result.offers[0].discounts, [])
        self.assertEqual(result.offers[0].policies.refundability, "non_refundable")
        self.assertIsNone(result.departures[0].start)
        self.assertFalse(result.departures[0].start_window[0].year_known)

    def test_current_listing_requires_completed_origin_audit_and_enabled_card(self):
        from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
        observation = self.observation()
        member = {"seed_url": "https://www.tahagasht.com/tours/europe-tour", "item_key": "card", "ordinal": 0,
                  "excluded_by_page": 0, "category_status": "complete", "in_current_sitemap": 1,
                  "category_evidence_json": '{"mode":"published_availability_v4"}',
                  "data_json": json.dumps({"native_filter_checked": True, "upcoming_filter_applied": True, "offered_now": True, "title": "Tour", "visible": True,
                      "links": [{"url": "https://www.tahagasht.com/tours/item/example", "text": "مشاهده پکیج", "enabled": True}]}),
                  "observed_at": AT}
        observation.payload["memberships"] = [member]
        mapped = TahagashtCrawler().normalize_tour(observation)
        self.assertTrue(mapped.product.currently_offered)
        self.assertEqual(mapped.product.listing_checked_at, AT)
        for changes in [{"category_status": "failed"}, {"in_current_sitemap": 0},
                        {"category_evidence_json": '{"mode":"native_show_more"}'},
                        {"data_json": '{"offered_now":false}'},
                        {"data_json": '{"offered_now":true,"upcoming_filter_applied":false}'}]:
            observation.payload["memberships"] = [{**member, **changes}]
            self.assertFalse(TahagashtCrawler().normalize_tour(observation).product.currently_offered)
        observation.payload["memberships"] = []
        self.assertFalse(TahagashtCrawler().normalize_tour(observation).product.currently_offered)

    def test_fresh_future_card_overrides_old_detail_departure(self):
        from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
        observation = self.observation()
        observation.payload["detail"]["info_json"] = '[{"label":"تاریخ شروع تور","value":"6 شهریور 1405"}]'
        card = {"native_filter_checked": True, "offered_now": True, "visible": True, "title": "China",
                "upcoming_filter_applied": False, "availability_basis": "published_future_departure",
                "tags": ["20 آبان، 4 و 18 آذر", "پاییز 1405"],
                "links": [{"url": "https://www.tahagasht.com/tours/item/china", "enabled": True}]}
        observation.payload["memberships"] = [{"seed_url": "https://www.tahagasht.com/tours/china-tour",
                "item_key": "card", "ordinal": 0, "excluded_by_page": 0, "category_status": "complete",
                "in_current_sitemap": 1, "category_evidence_json": '{"mode":"published_availability_v4"}',
                "data_json": json.dumps(card), "observed_at": AT}]
        mapped = TahagashtCrawler().normalize_tour(observation)
        self.assertTrue(mapped.product.currently_offered)
        self.assertEqual([(d.start.original_month, d.start.original_day) for d in mapped.departures], [(8,20),(9,4),(9,18)])

    def test_blank_detail_title_and_origin_recovered_from_actual_card(self):
        from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
        observation = self.observation()
        observation.payload["detail"]["title"] = ""
        observation.payload["listing_records"] = [{"title": "نام واقعی تور در کارت", "subtitle": "",
            "search_config_json": "{}", "latest_data_json": json.dumps({"attributes": {
                "data-pkg-source": "همه فرودگاه ها|all airports|ایران|Iran|تهران|Tehran|THR|IR|is_all"}})}]
        mapped = TahagashtCrawler().normalize_tour(observation)
        self.assertEqual(mapped.product.title, "نام واقعی تور در کارت")
        self.assertEqual(mapped.product.origin_options[0].city, "تهران")
        self.assertEqual(mapped.product.origin_options[0].names_by_language["en"], "Tehran")
        self.assertTrue(any(e.field_path == "title" and e.json_path == "$.listing_records[0].title" for e in mapped.evidence))
        self.assertTrue(any("data-pkg-source" in (e.json_path or "") for e in mapped.evidence))

    def test_explicit_itinerary_destinations_recovered_without_title_inference(self):
        from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
        observation = self.observation()
        observation.payload["tour_hotels"] = []
        observation.payload["tour_hotel_attributes"] = []
        observation.payload["detail"]["itinerary"] = "۴ شب پاریس، 2 شب نیس"
        observation.payload["listing_records"] = [{"title":"Tour","subtitle":"","search_config_json":'{"dest-code":"CDG","dest-city-fa":"پاریس"}',"latest_data_json":"{}"}]
        mapped = TahagashtCrawler().normalize_tour(observation)
        self.assertEqual([location.name for location in mapped.product.destination_stops], ["پاریس", "نیس"])
        self.assertTrue(mapped.product.route_order_known)
        self.assertTrue(any(e.field_path == "destination_stops" and e.json_path == "$.detail.itinerary" for e in mapped.evidence))
        observation.payload["detail"]["itinerary"] = "4 شب و 5 روز"
        observation.payload["listing_records"] = []
        mapped = TahagashtCrawler().normalize_tour(observation)
        self.assertEqual(mapped.product.destination_stops, [])

    def test_itinerary_keeps_named_stops_despite_missing_separator_and_source_count_typo(self):
        from travel_crawlers.agencies.tahagasht.normalize import itinerary_locations
        source="ا شب سائو پائولو، ۳ شب فوز دو ایگواسو، ۱ شب مانائوس ۳ شب کشتی کروز در جنگل آمازون، ۴ شب ریو دوژانیرو"
        self.assertEqual([location.name for location in itinerary_locations(source)],
                         ["سائو پائولو","فوز دو ایگواسو","مانائوس","کشتی کروز در جنگل آمازون","ریو دوژانیرو"])

    def test_connecting_flights_are_not_tour_stops_and_return_is_explicit(self):
        from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
        observation = self.observation()
        observation.payload["tour_hotels"] = []
        observation.payload["tour_hotel_attributes"] = []
        observation.payload["tour_flight_segments"] = [
            {"ordinal":0,"label":"بلیط رفت","text":"تهران فرودگاه (IKA) Airline استانبول فرودگاه (IST)","airlines_json":'[{"name":"Airline"}]'},
            {"ordinal":1,"label":"بلیط رفت","text":"استانبول فرودگاه (IST) Airline پاریس فرودگاه (CDG)","airlines_json":'[{"name":"Airline"}]'},
            {"ordinal":2,"label":"بلیط برگشت","text":"نیس فرودگاه (NCE) Airline تهران فرودگاه (IKA)","airlines_json":'[{"name":"Airline"}]'}]
        observation.payload["detail"]["itinerary"] = "4 شب پاریس، 2 شب نیس"
        mapped = TahagashtCrawler().normalize_tour(observation).product
        self.assertEqual([location.name for location in mapped.origin_options],["تهران"])
        self.assertEqual([location.name for location in mapped.destination_stops],["پاریس","نیس"])
        self.assertEqual(mapped.return_destination.code,"IKA")
        observation.payload["detail"]["itinerary"] = ""
        mapped = TahagashtCrawler().normalize_tour(observation).product
        self.assertEqual([location.name for location in mapped.destination_stops],["پاریس"])

    def test_infant_policy_has_explicit_age_and_preserves_original_amount(self):
        from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
        result = TahagashtCrawler().normalize_tour(self.observation())
        infant = next(p for p in result.offers[0].price_lines if p.traveler_category == "infant")
        self.assertEqual((infant.age_min, infant.age_max, infant.age_max_inclusive), (0, 2, False))
        self.assertEqual(infant.components[0].amount_decimal, "40000000")
        self.assertEqual(infant.components[0].original_amount_text, "4/000/000")
        self.assertTrue(any(e.entity_id == infant.components[0].id for e in result.evidence))


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_local_agent_endpoints_and_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "catalog.sqlite3"
            with TourCatalog(path) as c:
                c.save_bundle(bundle())
            async with TestClient(TestServer(create_app(path))) as client:
                self.assertEqual((await client.get("/v1/health")).status, 200)
                response = await client.post("/v1/search", json={"destination": "دبی", "hotel_stars_min": 5})
                self.assertEqual((await response.json())["total"], 1)
                comparison = await client.post("/v1/compare", json={"offer_ids": ["example:offer"], "party": PricingTests().party().model_dump(mode="json")})
                self.assertEqual((await comparison.json())["comparisons"][0]["complete_total"], {"USD": "200"})
                self.assertEqual((await client.get("/v1/tours/example:tour")).status, 200)
                self.assertEqual((await client.get("/v1/sources/example:source")).status, 200)
                self.assertEqual((await client.get("/v1/evidence/example:amount")).status, 200)
                self.assertEqual((await client.get("/v1/schema")).status, 200)
                self.assertEqual((await client.get("/v1/tools")).status, 200)
                self.assertEqual((await client.post("/v1/search", json={"hotel_stars_min": 9})).status, 400)
                self.assertEqual((await client.post("/v1/search", data="{")).status, 400)
                self.assertEqual((await client.get("/v1/tours/missing")).status, 404)

    async def test_unsupported_package_quotes_are_explicit_and_preserve_request(self):
        with tempfile.TemporaryDirectory() as temporary, TourCatalog(Path(temporary) / "db.sqlite3") as c:
            c.save_bundle(bundle("tahagasht"))
            request = QuoteRequest(agency_id="tahagasht", tour_id="tahagasht:tour", party=PricingTests().party())
            result = await TourQueryService(c).request_quote("tahagasht", request)
            self.assertEqual(result.status, "unsupported")
            self.assertIsNone(result.complete_total)
            self.assertEqual(result.request, request)
            self.assertIsNotNone(result.request_fingerprint)
            self.assertEqual(c.db.execute("SELECT COUNT(*) FROM quotes").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
