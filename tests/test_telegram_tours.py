"""Tour browsing: source visibility, price binding, authentication and quota isolation."""

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from telegram_app import APP_STATE, create_app
from tests.test_telegram_app import TOKEN, signed
from tests.test_travel_catalog import bundle
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import NormalizedTourBundle
from travel_crawlers.miniapp import LISTING_MAX_AGE_SECONDS, BrowseFilters, MiniAppTours


def tour(key, amount="100", *, visibility="visible", currency="USD"):
    raw = bundle("tahagasht", amount).model_dump(mode="json")
    raw = json.loads(json.dumps(raw).replace("tahagasht:", "tahagasht:" + key + ":"))
    raw["product"].update(title="تور " + key, listing_visibility=visibility,
                          currently_offered=visibility in ("visible", "mixed"),
                          listing_checked_at=datetime.now(timezone.utc).isoformat(),
                          current_listing_urls=["https://www.tahagasht.com/tours/dubai-tour"],
                          extra_attributes={"private_archive_path": "/private/archive.sqlite3"})
    raw["offers"][0]["price_lines"][0]["components"][0]["currency_code"] = currency
    return NormalizedTourBundle.model_validate(raw)


class BrowseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "catalog.sqlite3"
        self.catalog = TourCatalog(self.path)
        self.catalog.save_bundle(tour("one", "100"))
        self.catalog.save_bundle(tour("two", "200"))
        self.catalog.save_bundle(tour("archived", visibility="unlisted"))
        self.browser = MiniAppTours(self.path)

    async def asyncTearDown(self):
        self.catalog.close()
        self.temp.cleanup()

    async def test_default_source_listing_and_archive_are_separate(self):
        current = await self.browser.search(BrowseFilters())
        self.assertEqual(current["total"], 2)
        self.assertEqual(current["catalog"]["record_count"], 2)
        self.assertEqual((await self.browser.search(BrowseFilters(listing_scope="all", include_excluded=True, include_expired=True)))["total"], 2)
        self.assertIsNone(await self.browser.detail(tour("archived").product.id, BrowseFilters(listing_scope="all")))

    async def test_stale_unverified_and_sold_out_tours_cannot_be_reopened(self):
        for kind in ["stale", "unverified", "future", "sold_out"]:
            item = tour(kind)
            if kind == "stale":
                item.product.listing_checked_at = (datetime.now(timezone.utc) - timedelta(seconds=LISTING_MAX_AGE_SECONDS + 1)).isoformat()
            elif kind == "unverified":
                item.product.currently_offered = None
            elif kind == "future":
                item.product.listing_checked_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            else:
                item.offers[0].availability_status = "sold_out"
            self.catalog.save_bundle(item)
            self.assertIsNone(await self.browser.detail(item.product.id, BrowseFilters(listing_scope="all", include_expired=True)))
        result = await self.browser.search(BrowseFilters(listing_scope="all", include_expired=True, include_excluded=True))
        self.assertEqual(result["total"], 2)
        self.assertTrue(result["catalog"]["current_only"])

    async def test_filters_are_bound_to_the_same_hotel_offer_and_price(self):
        filters = BrowseFilters(destination="دبی", nights=4, hotel_stars_min=5, meal_plan="BB", currency="USD", price_min="150", price_max="250")
        rows = await self.browser.search(filters)
        self.assertEqual(rows["total"], 1)
        self.assertEqual(rows["results"][0]["title"], "تور two")
        self.assertEqual((await self.browser.search(filters.model_copy(update={"hotel_name": "missing"})))["total"], 0)
        self.assertEqual((await self.browser.search(filters.model_copy(update={"meal_plan": "FB"})))["total"], 0)

    async def test_location_filters_use_exact_names_and_source_aliases(self):
        self.assertEqual((await self.browser.search(BrowseFilters(destination="بی")))["total"],0)
        self.assertEqual((await self.browser.search(BrowseFilters(destination="دبی")))["total"],2)
        item=tour("route")
        # Pydantic model instances preserve exact stops and sequence in summaries.
        from travel_crawlers.domain import Location
        item.product.origin_options=[Location(name="تهران",code="THR")]
        item.product.destination_stops=[Location(name="پاریس"),Location(name="نیس")]
        item.product.route_order_known=True
        self.catalog.save_bundle(item)
        rows=await self.browser.search(BrowseFilters(origin="THR",destination="نیس"))
        self.assertEqual(rows["total"],1)
        self.assertEqual(rows["results"][0]["destinations"],["پاریس","نیس"])
        self.assertTrue(rows["results"][0]["route_order_known"])

    async def test_mixed_currency_is_not_a_single_currency_price(self):
        item = tour("mixed")
        component = item.offers[0].price_lines[0].components[0].model_copy(update={"id": "tahagasht:mixed:extra", "currency_code": "EUR"})
        item.offers[0].price_lines[0].components.append(component)
        self.catalog.save_bundle(item)
        rows = await self.browser.search(BrowseFilters(currency="USD"))
        self.assertEqual(rows["total"], 2)
        self.assertNotIn("تور mixed", [r["title"] for r in rows["results"]])

    async def test_toman_budget_and_sorted_pagination(self):
        self.catalog.save_bundle(tour("toman", "10000000", currency="IRR"))
        rows = await self.browser.search(BrowseFilters(currency="IRR", price_max="1000000"))
        self.assertEqual(rows["total"], 1)
        rows = await self.browser.search(BrowseFilters(currency="USD", sort="price_desc", limit=1, offset=1))
        self.assertEqual(rows["total"], 2)
        self.assertEqual(rows["results"][0]["title"], "تور one")

    async def test_cache_updates_and_details_never_expose_archive(self):
        first = await self.browser.search(BrowseFilters())
        self.catalog.save_bundle(tour("one", "500"))
        second = await self.browser.search(BrowseFilters(sort="price_desc", currency="USD"))
        self.assertEqual(first["total"], second["total"])
        self.assertEqual(second["results"][0]["prices"][0]["components"], {"USD": "500"})
        detail = await self.browser.detail(second["results"][0]["id"], BrowseFilters())
        self.assertNotIn("/private/", json.dumps(detail))
        self.assertNotIn("sources", detail)
        self.assertTrue(detail["matching_offer_ids"])

    async def test_source_listing_links_and_unbound_hotels_remain_visible(self):
        item = tour("listing")
        item.product.canonical_url = None
        item.product.source_urls = ["https://www.tahagasht.com/tours/outboard-tours", "https://www.tahagasht.com/tours/dubai-tour"]
        for offer in item.offers:
            offer.accommodation_option_id = None
        self.catalog.save_bundle(item)
        rows = await self.browser.search(BrowseFilters(query="listing"))
        found = rows["results"][0]
        self.assertEqual(found["url"], "https://www.tahagasht.com/tours/dubai-tour")
        self.assertEqual(found["url_kind"], "listing")
        self.assertTrue(found["hotels"])
        self.assertFalse(found["hotels_bound_to_offers"])
        self.assertEqual((await self.browser.search(BrowseFilters(query="listing", hotel_stars_min=5)))["total"], 0)
        data = await self.browser.detail(item.product.id, BrowseFilters())
        self.assertEqual(data["source_link"]["kind"], "listing")
        self.assertIsNone(data["product"].get("canonical_url"))

    async def test_past_and_unknown_dates_do_not_match_future_exact_filters(self):
        item = tour("past")
        item.departures[0].start.iso_date = "2000-01-01"
        self.catalog.save_bundle(item)
        rows = await self.browser.search(BrowseFilters())
        self.assertEqual(rows["total"], 2)
        self.assertEqual((await self.browser.search(BrowseFilters(include_expired=True)))["total"], 2)
        self.assertIsNone(await self.browser.detail(item.product.id, BrowseFilters(include_expired=True)))
        self.assertEqual((await self.browser.search(BrowseFilters(start_date="2099-01-02")))["total"], 0)


class ToursApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "catalog.sqlite3"
        with TourCatalog(self.path) as catalog:
            catalog.save_bundle(tour("one"))
        self.app = create_app(token=TOKEN, state_dir=Path(self.temp.name) / "jobs", catalog_db=self.path, secure_cookies=False)
        self.client = TestClient(TestServer(self.app))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()
        self.temp.cleanup()

    async def login(self):
        self.assertEqual((await self.client.post("/api/session", json={"init_data": signed()})).status, 200)
        return (await (await self.client.get("/api/me")).json())["csrf"]

    async def test_auth_csrf_and_exhausted_map_quota_are_independent(self):
        self.assertEqual((await self.client.get("/api/tours/meta")).status, 401)
        self.assertEqual((await self.client.post("/api/tours/search", json={})).status, 401)
        csrf = await self.login()
        self.assertEqual((await self.client.post("/api/tours/search", json={})).status, 403)
        jobs = self.app[APP_STATE]["jobs"]
        jobs.db.execute("INSERT INTO users(id,next_at,search_count) VALUES(1,9999999999,5)")
        jobs.db.commit()
        headers = {"X-CSRF-Token": csrf}
        meta = await self.client.get("/api/tours/meta")
        self.assertEqual(meta.status, 200)
        self.assertFalse((await meta.json())["quota_applies"])
        for _ in range(3):
            r = await self.client.post("/api/tours/search", json={}, headers=headers)
            self.assertEqual(r.status, 200)
        self.assertEqual(jobs.quota(1)["search_count"], 5)
        self.assertEqual(jobs.db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0], 0)

    async def test_validation_unknown_ids_and_private_data(self):
        csrf = await self.login()
        headers = {"X-CSRF-Token": csrf}
        for values in ({"limit": 500}, {"start_date": "not-a-date"}, {"agency_id": "other"}, {"file": "/private"}, {"price_min": "300", "price_max": "100"}):
            self.assertEqual((await self.client.post("/api/tours/search", json=values, headers=headers)).status, 400)
        search = await self.client.post("/api/tours/search", json={}, headers=headers)
        data = await search.json()
        ident = data["results"][0]["id"]
        detail = await self.client.post("/api/tours/" + ident, json={}, headers=headers)
        self.assertEqual(detail.status, 200)
        self.assertNotIn("private_archive", await detail.text())
        self.assertEqual((await self.client.post("/api/tours/missing", json={}, headers=headers)).status, 404)


if __name__ == "__main__":
    unittest.main()
