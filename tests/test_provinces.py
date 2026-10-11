import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from neshan_api import create_app
from neshan_regions import ProvinceMask, list_provinces, province_area, resolve_province
from neshan_search import (
    Bounds,
    CountryMask,
    SearchError,
    checkpoint_identity,
    collect_tiles,
    main,
    search_browser,
)


class ProvinceTests(unittest.TestCase):
    def test_bilingual_names_prefixes_transliterations_and_all_provinces(self):
        reference = resolve_province("Tehran")
        for name in (
            "tehran",
            "TEHRAN",
            "Tehrān",
            "Teheran",
            "Tehran Province",
            "Province of Tehran",
            "تهران",
            "استان تهران",
        ):
            self.assertEqual(resolve_province(name), reference)
        self.assertEqual(len(list_provinces()), 31)
        self.assertEqual(
            resolve_province("اصفهان")["slug"], resolve_province("Esfahan")["slug"]
        )
        self.assertEqual(
            resolve_province("آذربایجان شرقی")["slug"],
            resolve_province("East Azerbaijan")["slug"],
        )
        for row in list_provinces():
            self.assertEqual(
                resolve_province(row["name_en"]), resolve_province(row["name_fa"])
            )
        for value in ("not a province", "Tehran city", "", 123, []):
            with self.assertRaises(ValueError):
                resolve_province(value)

    def test_polygon_excludes_neighbor_even_inside_rectangle(self):
        mask = ProvinceMask("تهران")
        self.assertTrue(mask.contains(51.389, 35.689))
        self.assertTrue(mask.contains(52.065, 35.715))
        self.assertTrue(mask.bounds.contains(50.966, 35.832))
        self.assertFalse(mask.contains(50.966, 35.832))  # Karaj, Alborz
        self.assertFalse(mask.contains(50.876, 34.64))  # Qom
        with self.assertRaises(ValueError):
            province_area("Tehran", "map", None)
        with self.assertRaises(ValueError):
            province_area("Tehran", "iran", Bounds(59, 36, 60, 37))
        with self.assertRaises(ValueError):
            province_area("Tehran", "iran", Bounds(50.96, 35.82, 50.97, 35.84))

    def test_aliases_share_identity_and_region_has_separate_checkpoint(self):
        en = ProvinceMask("Tehran")
        fa = ProvinceMask("تهران")
        expected = checkpoint_identity("داروخانه", en.bounds, True, 3, en.region)
        self.assertEqual(
            expected, checkpoint_identity("داروخانه", fa.bounds, True, 3, fa.region)
        )
        self.assertNotEqual(
            expected, checkpoint_identity("داروخانه", en.bounds, True, 3)
        )
        # Preserve the original nationwide checkpoint identity.
        self.assertEqual(
            checkpoint_identity("داروخانه", CountryMask().bounds, True, 4),
            "5b719547bd0a539e6bcc7b13",
        )

    def test_province_list_cli_needs_no_query_or_browser(self):
        output = io.StringIO()
        with (
            patch("sys.argv", ["neshan-search", "--list-provinces"]),
            patch("neshan_search.search_browser") as browser,
            redirect_stdout(output),
        ):
            self.assertEqual(main(), 0)
        browser.assert_not_called()
        self.assertEqual(len(json.loads(output.getvalue())["provinces"]), 31)


class ProvinceCrawlTests(unittest.IsolatedAsyncioTestCase):
    async def test_generic_and_category_results_are_filtered_to_province(self):
        mask = ProvinceMask("تهران")

        def place(ident, x, y):
            return {
                "id": ident,
                "crowdId": ident,
                "title": "داروخانه",
                "type": "pharmacy",
                "location": {"x": x, "y": y},
            }

        items = [
            place("tehran", 51.389, 35.689),
            place("damavand", 52.065, 35.715),
            place("karaj", 50.966, 35.832),
        ]

        async def tile(bounds):
            return items

        async def category(data):
            return items

        with tempfile.TemporaryDirectory() as temp:
            result = await collect_tiles(
                "داروخانه",
                mask.bounds,
                tile,
                max_requests=2,
                max_depth=0,
                min_depth=0,
                delay_seconds=0,
                country_mask=mask,
                checkpoint=Path(temp) / "province.sqlite3",
                category="pharmacy",
                fetch_category=category,
            )
            self.assertEqual(
                {x["crowd_id"] for x in result["locations"]}, {"tehran", "damavand"}
            )
            self.assertEqual(result["scope"], "province")
            self.assertEqual(result["province"]["slug"], "tehran")
            self.assertEqual(result["coverage"]["outside_area_results_discarded"], 2)
            with self.assertRaises(SearchError):
                await collect_tiles(
                    "داروخانه",
                    mask.bounds,
                    tile,
                    max_requests=0,
                    max_depth=0,
                    min_depth=0,
                    delay_seconds=0,
                    checkpoint=Path(temp) / "province.sqlite3",
                    country_mask=CountryMask(),
                )

    async def test_named_province_export_and_alias_resume_without_chrome(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch("playwright.async_api.async_playwright") as browser:
                en = await search_browser(
                    "داروخانه",
                    province="Tehran",
                    state_dir=Path(temp),
                    max_requests=0,
                    enrich_requests=0,
                )
                fa = await search_browser(
                    "داروخانه",
                    province="تهران",
                    state_dir=Path(temp),
                    max_requests=0,
                    enrich_requests=0,
                )
            browser.assert_not_called()
            self.assertEqual(en["checkpoint"], fa["checkpoint"])
            self.assertEqual(en["coverage"]["min_depth"], 3)
            self.assertEqual(en["scope"], "province")


class ProvinceAPITests(unittest.IsolatedAsyncioTestCase):
    async def test_province_validation_listing_and_bilingual_requests(self):
        calls = []

        async def searcher(**kwargs):
            calls.append(kwargs)
            return {"count": 0, "locations": []}

        client = TestClient(TestServer(create_app(searcher=searcher)))
        await client.start_server()
        try:
            response = await client.get("/provinces")
            self.assertEqual(response.status, 200)
            self.assertEqual(len((await response.json())["provinces"]), 31)
            for name in ("Tehran", "تهران"):
                response = await client.post(
                    "/search", json={"query": "داروخانه", "province": name}
                )
                self.assertEqual(response.status, 200)
                self.assertEqual(calls[-1]["province"], "tehran")
                self.assertEqual(calls[-1]["min_depth"], 3)
            self.assertEqual(calls[0]["bounds"], calls[1]["bounds"])
            count = len(calls)
            for body in (
                {"province": "Tehran city"},
                {"province": ["Tehran"]},
                {"province": "Tehran", "scope": "map"},
                {"province": "Tehran", "bbox": [59, 36, 60, 37]},
            ):
                response = await client.post(
                    "/search", json={"query": "داروخانه", **body}
                )
                self.assertEqual(response.status, 400)
            self.assertEqual(len(calls), count)
        finally:
            await client.close()
