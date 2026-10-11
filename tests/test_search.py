import base64
import json
import stat
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote

from neshan_search import (
    Bounds,
    CountryMask,
    SearchError,
    collect_tiles,
    decode_web_envelope,
    request_payload_from_url,
    validate_cdp_url,
)


def envelope(value, rotation):
    encoded = base64.b64encode(json.dumps(value, ensure_ascii=False).encode()).decode()
    rotation %= len(encoded)
    return (
        "P" * 28
        + encoded[-rotation:]
        + encoded[:-rotation]
        + "@"
        + str(rotation)
        + "S" * 28
    )


def item(ident, x=1.5, y=1.5):
    return {"id": ident, "title": "مکان", "location": {"x": x, "y": y}}


class ProtocolTests(unittest.TestCase):
    def test_obfuscated_response_unicode_and_rotation(self):
        data = {"items": [item("poi_1")], "title": "داروخانه"}
        for rotation in (1, 4, 27, 55):
            self.assertEqual(decode_web_envelope(envelope(data, rotation)), data)

    def test_changed_or_invalid_envelope_fails_closed(self):
        for text in (
            "{}",
            "P" * 28 + "xxxx@not-an-offset" + "S" * 28,
            "P" * 28 + "e30=@999" + "S" * 28,
        ):
            with self.assertRaises(SearchError):
                decode_web_envelope(text)

    def test_search_request_and_exact_endpoint(self):
        data = {"term": "کافه & قهوه", "center": {"x": 51.4, "y": 35.7}}
        encoded = base64.b64encode(
            quote(json.dumps(data, ensure_ascii=False), safe="").encode()
        ).decode()
        url = (
            "https://neshan.org/maps/pwa-api/neshan-search?body="
            + encoded
            + "&search-in-bound=false"
        )
        self.assertEqual(request_payload_from_url(url), data)
        self.assertIsNone(
            request_payload_from_url(url.replace("neshan.org", "other.example"))
        )
        self.assertIsNone(
            request_payload_from_url(
                url.replace("neshan-search?", "neshan-search/suggestion-v2?")
            )
        )

    def test_only_loopback_cdp_is_allowed(self):
        self.assertEqual(
            validate_cdp_url("http://127.0.0.1:9339/"), "http://127.0.0.1:9339"
        )
        self.assertEqual(validate_cdp_url("http://[::1]:9339"), "http://[::1]:9339")
        for value in (
            "http://example.com:9339",
            "http://127.0.0.1",
            "http://u:p@127.0.0.1:9339",
            "http://127.0.0.1:9339/x",
        ):
            with self.assertRaises(ValueError):
                validate_cdp_url(value)

    def test_iran_geometry_filter_and_tile_intersection(self):
        country = CountryMask()
        self.assertTrue(country.contains(51.389, 35.689))  # Tehran
        self.assertTrue(country.contains(59.616, 36.288))  # Mashhad
        self.assertFalse(country.contains(44.366, 33.315))  # Baghdad
        self.assertFalse(country.intersects(Bounds(44.1, 25.2, 44.2, 25.3)))
        self.assertTrue(country.intersects(Bounds(51.3, 35.6, 51.5, 35.8)))


class CrawlTests(unittest.IsolatedAsyncioTestCase):
    async def test_sparse_query_searches_baseline_grid(self):
        calls = []

        async def fetch(bounds):
            calls.append(bounds)
            return (
                [item("one", 1.5, 1.5)]
                if bounds.west == 1 and bounds.south == 1
                else []
            )

        result = await collect_tiles(
            "query",
            Bounds(0, 0, 2, 2),
            fetch,
            min_depth=1,
            max_depth=1,
            max_requests=5,
            delay_seconds=0,
        )
        self.assertEqual(len(calls), 4)
        self.assertEqual(result["count"], 1)
        self.assertTrue(result["coverage"]["scan_finished"])
        self.assertFalse(result["coverage"]["exhaustive"])

    async def test_budget_resumes_without_repeating_completed_tiles(self):
        calls = []

        async def fetch(bounds):
            calls.append(bounds)
            return [item("same")] * 29 + [item("outside", 9, 9)]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "query.sqlite3"
            options = dict(max_depth=1, min_depth=0, delay_seconds=0, checkpoint=path)
            first = await collect_tiles(
                "query", Bounds(0, 0, 2, 2), fetch, max_requests=1, **options
            )
            second = await collect_tiles(
                "query", Bounds(0, 0, 2, 2), fetch, max_requests=4, **options
            )
            self.assertEqual(first["coverage"]["unsearched_tile_count"], 4)
            self.assertEqual(second["coverage"]["requests"], 5)
            self.assertEqual(second["count"], 1)
            self.assertEqual(second["coverage"]["saturated_tile_count"], 4)
            self.assertEqual(calls.count(Bounds(0, 0, 2, 2)), 1)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with self.assertRaises(SearchError):
                await collect_tiles(
                    "different", Bounds(0, 0, 2, 2), fetch, max_requests=1, **options
                )

    async def test_read_failure_leaves_tile_pending_and_preserves_results(self):
        calls = 0

        async def fetch(bounds):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise SearchError("HTTP 429")
            return [item("one")]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "query.sqlite3"
            options = dict(min_depth=1, max_depth=1, delay_seconds=0, checkpoint=path)
            result = await collect_tiles(
                "query", Bounds(0, 0, 2, 2), fetch, max_requests=5, **options
            )
            self.assertEqual(result["error"], "HTTP 429")
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["coverage"]["requests"], 1)
            self.assertEqual(result["coverage"]["unsearched_tile_count"], 3)
            result = await collect_tiles(
                "query", Bounds(0, 0, 2, 2), fetch, max_requests=4, **options
            )
            self.assertIsNone(result["error"])
            self.assertTrue(result["coverage"]["scan_finished"])

    async def test_increasing_depth_reopens_saturated_cells(self):
        async def fetch(bounds):
            return [item("one")] * 30

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "query.sqlite3"
            root = Bounds(0, 0, 2, 2)
            await collect_tiles(
                "query",
                root,
                fetch,
                max_requests=1,
                max_depth=0,
                delay_seconds=0,
                checkpoint=path,
            )
            result = await collect_tiles(
                "query",
                root,
                fetch,
                max_requests=5,
                max_depth=1,
                delay_seconds=0,
                checkpoint=path,
            )
            self.assertEqual(result["coverage"]["requests"], 6)
            self.assertEqual(result["coverage"]["saturated_tile_count"], 4)
            self.assertEqual(result["coverage"]["unsearched_tile_count"], 0)
