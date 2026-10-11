"""Global catalogs, region filtering, world scheduling and compatible resumes."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer
from test_google_maps import FakeReader, record

from google_maps_api import create_app
from google_maps_browser import ActionBudget
from google_maps_regions import (
    GeographicMask,
    GlobalCountryMask,
    GlobalRegionMask,
    list_countries,
    list_regions,
    resolve_country,
    resolve_region,
)
from google_maps_search import (
    GoogleStore,
    checkpoint_name,
    collect,
    prepare_options,
    search_browser,
)
from neshan_search import Bounds


class CatalogTests(unittest.TestCase):
    def test_fresh_replaces_a_google_area_and_regular_resume_rejects_it(self):
        first, _, _, _ = prepare_options("q", country="US", state="CA", min_depth=0)
        other, _, _, _ = prepare_options("q", country="Canada", min_depth=0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "area.sqlite3"
            store = GoogleStore(path, first, fresh=False)
            store.close()
            with self.assertRaises(RuntimeError):
                GoogleStore(path, other, fresh=False)
            store = GoogleStore(path, other, fresh=True)
            try:
                self.assertEqual(store.config["geography"]["country"]["code"], "CAN")
            finally:
                store.close()

    def test_all_country_codes_and_global_region_integrity(self):
        countries = list_countries()
        self.assertEqual(len(countries), 258)
        self.assertEqual(len({c["code"] for c in countries}), len(countries))
        for c in countries:
            self.assertEqual(resolve_country(c["code"])["code"], c["code"])
            regions = list_regions(c["code"])
            self.assertEqual(c["region_count"], len(regions))
            self.assertEqual(c["regions_available"], bool(regions))
            self.assertEqual(len({r["code"] for r in regions}), len(regions))
            self.assertTrue(all(r["country_code"] == c["code"] for r in regions))
            self.assertTrue(all(r["name_en"] for r in regions))

    def test_country_aliases_prefer_iso_over_shared_postal_aliases(self):
        for canonical, aliases in {
            "USA": ["US", "USA", "United States", "آمریکا"],
            "GBR": ["GB", "UK", "United Kingdom"],
            "FRA": ["FR", "France", "فرانسه"],
            "CAN": ["CA", "Canada", "کانادا"],
        }.items():
            for alias in aliases:
                self.assertEqual(resolve_country(alias)["code"], canonical)
        self.assertEqual(resolve_country("CLP")["name_en"], "Clipperton Island")
        for bad in (None, True, "unknown-country", "x" * 151):
            with self.assertRaises(ValueError):
                resolve_country(bad)

    def test_state_names_codes_native_aliases_and_country_validation(self):
        for alias in ("California", "CA", "US-CA", "کالیفرنیا", "State of California"):
            self.assertEqual(resolve_region("US", alias)["code"], "US-CA")
        self.assertEqual(len(list_regions("US")), 51)
        self.assertEqual(len(list_regions("CA")), 13)
        with self.assertRaises(ValueError):
            resolve_region("Canada", "US-CA")
        with self.assertRaises(ValueError):
            resolve_region("USA", "Ontario")

    def test_higher_region_groups_and_accents(self):
        self.assertEqual(len(list_regions("France")), 18)
        self.assertEqual(len(list_regions("UK")), 4)
        self.assertEqual(resolve_region("UK", "Scotland")["code"], "GB-SCT")
        self.assertTrue(GlobalRegionMask("UK", "Scotland").contains(-3.1883, 55.9533))
        self.assertFalse(GlobalRegionMask("UK", "England").contains(-3.1883, 55.9533))
        a = resolve_region("FR", "Île-de-France")
        self.assertEqual(a, resolve_region("France", "Ile de France"))
        self.assertEqual(a["kind"], "regional_group")
        self.assertTrue(GlobalRegionMask("FR", a["code"]).contains(2.3522, 48.8566))

    def test_coordinate_filters_exclude_neighbors_inside_rectangles(self):
        california = GlobalRegionMask("USA", "California")
        self.assertTrue(california.contains(-122.4194, 37.7749))
        self.assertTrue(california.bounds.contains(-119.8138, 39.5296))
        self.assertFalse(california.contains(-119.8138, 39.5296))  # Reno, Nevada
        ontario = GlobalRegionMask("Canada", "Ontario")
        self.assertTrue(ontario.contains(-79.3832, 43.6532))
        self.assertTrue(ontario.bounds.contains(-83.0458, 42.3314))
        self.assertFalse(ontario.contains(-83.0458, 42.3314))  # Detroit, US

    def test_holes_disjoint_islands_and_antimeridian(self):
        geometry = {
            "type": "MultiPolygon",
            "coordinates": [
                [
                    [[178, 0], [180, 0], [180, 2], [178, 2], [178, 0]],
                    [
                        [178.5, 0.5],
                        [179.5, 0.5],
                        [179.5, 1.5],
                        [178.5, 1.5],
                        [178.5, 0.5],
                    ],
                ],
                [[[-180, 0], [-178, 0], [-178, 2], [-180, 2], [-180, 0]]],
            ],
        }
        mask = GeographicMask(geometry)
        self.assertTrue(mask.contains(-179, 1))
        self.assertFalse(mask.contains(179, 1))  # hole
        self.assertFalse(mask.contains(0, 1))
        self.assertFalse(mask.intersects(Bounds(-1, 0, 1, 2)))
        self.assertTrue(mask.intersects(Bounds(178, 0, 178.2, 0.2)))
        fiji = GlobalCountryMask("FJ")
        self.assertLess(fiji.bounds.west, -170)
        self.assertGreater(fiji.bounds.east, 170)
        self.assertTrue(fiji.contains(178.4419, -18.1416))
        self.assertFalse(fiji.contains(0, -18))

    def test_global_selectors_and_irans_old_identity(self):
        config, policy, _, _ = prepare_options("q", country="US", state="CA")
        other, other_policy, _, _ = prepare_options(
            "q", country="آمریکا", province="کالیفرنیا"
        )
        self.assertEqual(
            checkpoint_name(config, policy), checkpoint_name(other, other_policy)
        )
        self.assertFalse(config["iran"])
        old, p1, _, _ = prepare_options("q", province="Tehran")
        new, p2, _, _ = prepare_options("q", country="IR", region="تهران")
        self.assertEqual(old, new)
        self.assertEqual(checkpoint_name(old, p1), checkpoint_name(new, p2))
        for r in list_regions("Iran"):
            prepare_options("q", country="Iran", region=r["code"])

    def test_invalid_combinations_and_bbox_overlap(self):
        for args in (
            {"country": "US", "state": "CA", "region": "CA"},
            {"country": "US", "scope": "world"},
            {"region": "Tehran", "scope": "world"},
            {"country": "US", "scope": "bounds", "bounds": Bounds(-124, 32, -114, 42)},
            {"scope": "country"},
            {"country": "US", "bounds": Bounds(40, 30, 50, 40)},
            {"country": "US", "province": "Ontario"},
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                prepare_options("q", **args)

    def test_world_queue_seeds_every_country_once_and_resumes(self):
        config, _, _, _ = prepare_options("q", country="all", min_depth=0)
        self.assertEqual(config["geography"]["mode"], "world")
        self.assertEqual(len(config["geography"]["seed_bounds"]), 258)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "world.sqlite3"
            store = GoogleStore(path, config, fresh=False)
            self.assertEqual(store.count_tiles("pending"), 258)
            store.skip(store.next_tile()["id"])
            store.close()
            store = GoogleStore(path, config, fresh=False)
            try:
                self.assertEqual(store.count_tiles("pending"), 257)
            finally:
                store.close()

    def test_global_priority_uses_local_cities(self):
        config, _, _, _ = prepare_options("q", country="US", min_depth=4)
        store = GoogleStore(None, config, fresh=False)
        try:
            first = Bounds(**store.next_tile()["bounds"])
            self.assertTrue(
                any(first.contains(*p) for p in config["geography"]["focus_points"])
            )
        finally:
            store.close()


class GlobalCrawlTests(unittest.IsolatedAsyncioTestCase):
    async def test_region_crawl_filters_neighbors_and_alias_resume_is_offline(self):
        config, policy, mask, bounds = prepare_options(
            "q", country="US", state="California", min_depth=0, max_depth=0
        )
        reader = FakeReader(
            [record(1, x=-122.4194, y=37.7749), record(2, x=-119.8138, y=39.5296)],
            end=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp)
            path = state_dir / checkpoint_name(config, policy)
            store = GoogleStore(path, config, fresh=False)
            try:
                r = await collect(
                    store,
                    reader,
                    mask,
                    bounds,
                    ActionBudget(1),
                    ActionBudget(0),
                    enrichment="none",
                )
                self.assertEqual(r["count"], 1)
                self.assertEqual(r["coverage"]["outside_area_results_discarded"], 1)
                self.assertEqual(r["scope"], "region")
                self.assertEqual(r["country"]["code"], "USA")
                self.assertEqual(r["region"]["code"], "US-CA")
            finally:
                store.close()
            with patch(
                "playwright.async_api.async_playwright",
                side_effect=AssertionError("unexpected Chrome"),
            ):
                r = await search_browser(
                    "q",
                    country="USA",
                    region="کالیفرنیا",
                    min_depth=0,
                    max_depth=0,
                    max_requests=0,
                    enrich_requests=0,
                    state_dir=state_dir,
                )
            self.assertEqual(r["count"], 1)
            self.assertEqual(r["checkpoint"], str(path))
            bad, _, _, _ = prepare_options("q", country="Canada", min_depth=0)
            with self.assertRaises(RuntimeError):
                GoogleStore(path, bad, fresh=False)

    async def test_world_crawl_contains_multiple_countries(self):
        config, _, mask, bounds = prepare_options(
            "q", scope="world", min_depth=0, max_depth=0
        )
        store = GoogleStore(None, config, fresh=False)
        try:
            reader = FakeReader(
                [
                    record(1, x=-122.4194, y=37.7749),
                    record(2, x=2.3522, y=48.8566),
                    record(3, x=-140, y=0),
                ],
                end=True,
            )
            result = await collect(
                store,
                reader,
                mask,
                bounds,
                ActionBudget(1),
                ActionBudget(0),
                enrichment="none",
            )
            self.assertEqual(result["count"], 2)
            self.assertEqual(result["coverage"]["country_roots_planned"], 258)
            self.assertEqual(result["scope"], "world")
            self.assertIsNone(result["country"])
        finally:
            store.close()

    async def test_http_catalogs_and_global_search_fields(self):
        calls = []

        async def searcher(**kwargs):
            calls.append(kwargs)
            return {"count": 0, "locations": []}

        client = TestClient(TestServer(create_app(searcher=searcher)))
        await client.start_server()
        try:
            self.assertEqual(
                len((await (await client.get("/countries")).json())["countries"]), 258
            )
            self.assertEqual(
                len(
                    (await (await client.get("/regions?country=US")).json())["regions"]
                ),
                51,
            )
            self.assertEqual(
                len(
                    (await (await client.get("/provinces?country=Canada")).json())[
                        "provinces"
                    ]
                ),
                13,
            )
            self.assertEqual((await client.get("/regions?country=invalid")).status, 400)
            main = await (await client.get("/regions?country=France")).json()
            detailed = await (
                await client.get("/regions?country=France&kind=all")
            ).json()
            self.assertEqual(len(main["regions"]), 18)
            self.assertGreater(len(detailed["regions"]), len(main["regions"]))
            self.assertEqual(
                (await client.get("/regions?country=US&kind=invalid")).status, 400
            )
            r = await client.post(
                "/search", json={"query": "coffee", "country": "US", "state": "CA"}
            )
            self.assertEqual(r.status, 200)
            self.assertEqual(calls[0]["state"], "CA")
            self.assertEqual(
                (
                    await client.post(
                        "/search",
                        json={"query": "coffee", "country": "US", "state": "Ontario"},
                    )
                ).status,
                400,
            )
            self.assertEqual(len(calls), 1)
        finally:
            await client.close()
