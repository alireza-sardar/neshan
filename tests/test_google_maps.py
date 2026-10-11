import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from google_maps_api import create_app
from google_maps_browser import ActionBudget
from google_maps_fields import (
    GoogleMapsError,
    decode_payload,
    decode_rpc_payloads,
    merge_review,
    normalize_link,
    normalize_place,
    normalize_review_cards,
    photo_records,
    search_places,
)
from google_maps_search import (
    GoogleStore,
    checkpoint_name,
    collect,
    prepare_options,
    search_browser,
)
from neshan_search import Bounds


def record(number=1, x=1.5, y=1.5):
    r = [None] * 260
    r[9], r[10], r[11] = [None, None, y, x], f"0xabc:0x{number:x}", "داروخانه تست"
    r[78] = f"ChIJtest_place_{number}"
    r[4], r[13], r[76] = [None] * 7 + [4.2, 19], ["Pharmacy"], [["pharmacy", None, 5]]
    r[39], r[178], r[7] = "Address", [["+98 21 1234"]], ["https://example.com"]
    return r


def payload(records):
    p = [None] * 65
    p[64] = [[None, r] for r in records]
    return p


class FieldTests(unittest.TestCase):
    def test_framed_gallery_rpc_and_public_photo_metadata(self):
        photo = [None] * 32
        photo[0] = "public-photo-id"
        photo[6] = ["https://lh3.googleusercontent.com/test=w200", "Photo", [1000, 800]]
        photo[21] = [
            None,
            [10, photo[0]],
            [10, 3],
            None,
            None,
            None,
            [None] * 8 + [[2026, 9, 12, 13]],
        ]
        photo[29] = ["123", "456"]
        frame = json.dumps([["wrb.fr", "hspqX", json.dumps([[photo]])]])
        method, data = decode_rpc_payloads(")]}'\n\n" + str(len(frame)) + "\n" + frame)[
            0
        ]
        self.assertEqual(method, "hspqX")
        row = next(iter(photo_records(data)))
        self.assertEqual(row["photo_date"], "2026-09-12")
        self.assertEqual(row["place_cid"], "456")
        self.assertEqual(row["media_type"], "image")
        with self.assertRaises(GoogleMapsError):
            decode_rpc_payloads("42\ninvalid")

    def test_collapsed_render_keeps_expanded_and_original_comment(self):
        old = {
            "review_id": "one",
            "text": "Expanded full text",
            "text_truncated": False,
            "original_text": "متن اصلی",
        }
        new = {
            "review_id": "one",
            "text": "Expanded...",
            "text_truncated": True,
            "translation_label": None,
        }
        merged = merge_review(old, new)
        self.assertEqual(merged["text"], "Expanded full text")
        self.assertFalse(merged["text_truncated"])
        self.assertEqual(merged["original_text"], "متن اصلی")

    def test_review_share_buttons_do_not_replace_comment(self):
        review = {
            "review_id": "one",
            "text": "Good access",
            "author_name": "Reviewer",
            "rating_label": "5 stars",
        }
        share = {"review_id": "one", "rendered_text": "Share"}
        self.assertEqual(normalize_review_cards([review, share]), [review])
        self.assertEqual(normalize_review_cards([share]), [])

    def test_fresh_cannot_clear_another_provider_checkpoint(self):
        import sqlite3

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "neshan.sqlite3"
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE meta(key TEXT,value TEXT)")
                db.execute(
                    "INSERT INTO meta VALUES('config',?)", (json.dumps({"version": 1}),)
                )
                db.commit()
            with self.assertRaises(RuntimeError):
                GoogleStore(path, {}, fresh=True)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(
                    json.loads(db.execute("SELECT value FROM meta").fetchone()[0]),
                    {"version": 1},
                )

    def test_json_framing_and_shape_drift(self):
        text = ")]}'\n" + json.dumps(payload([record()]))
        for response in (text, json.dumps({"c": 0, "d": text}) + '/*""*/'):
            self.assertEqual(len(search_places(decode_payload(response))), 1)
        for bad in ("invalid", "{}", "x" * 5_000_001):
            with self.assertRaises(GoogleMapsError):
                decode_payload(bad)
        with self.assertRaises(GoogleMapsError):
            search_places(payload([[1, 2, 3]]))

    def test_whitelist_excludes_operator_state(self):
        r = record()
        r[0], r[1], r[25], r[49] = (
            "secret-psi",
            "secret-ei",
            ["Favorites", "operator-list"],
            ["claim-token"],
        )
        row = normalize_place(r, full=True)
        for secret in (
            "secret-psi",
            "secret-ei",
            "Favorites",
            "operator-list",
            "claim-token",
        ):
            self.assertNotIn(secret, json.dumps(row))
        self.assertEqual(row["rating_vote_count"], 19)
        self.assertEqual(row["phone"], "+98 21 1234")

    def test_invalid_coords_public_link_and_nested_recommendations(self):
        with self.assertRaises(GoogleMapsError):
            normalize_place(record(x=float("nan")))
        link = {
            "href": "https://www.google.com/maps/place/test/data=!1s0xabc:0x1!3d35.7!4d51.4!19sChIJtest_place_1?psi=private",
            "label": "Test",
        }
        row = normalize_link(link)
        self.assertEqual(row["latitude"], 35.7)
        self.assertNotIn("private", json.dumps(row))
        self.assertIsNone(
            normalize_link(
                {**link, "href": link["href"].replace("www.google.com", "evil.example")}
            )
        )
        r = record()
        r[99] = [record(2)]
        self.assertEqual(len(search_places(payload([r]))), 1)

    def test_province_namespace_and_validation(self):
        c1, p1, mask, b = prepare_options("داروخانه", province="Tehran")
        c2, p2, _, _ = prepare_options("داروخانه", province="تهران")
        self.assertEqual(checkpoint_name(c1, p1), checkpoint_name(c2, p2))
        self.assertFalse(mask.contains(50.966, 35.832))
        self.assertTrue(b.contains(50.966, 35.832))
        for bad in (
            {"province": "unknown"},
            {"max_requests": True},
            {"delay_seconds": float("nan")},
            {"max_pages": 0},
        ):
            with self.assertRaises(ValueError):
                prepare_options("q", **bad)

    def test_rich_fields_include_negative_attributes_and_pricing(self):
        r = record()
        r[4][2] = "IRR 1–1,000,000"
        r[4].append([[[["E:IRR_1_TO_1000000", "IRR 1–1,000,000", "range"], [15, 1.0]]]])
        positive = [
            "takeout",
            "Takeout",
            [1, [[1, "Takeout"]], [1, "Takeout", "Takeout", "Offers takeout"]],
        ]
        negative = [
            "parking",
            "Parking",
            [1, [[0, "No parking"]], [0, "No parking", "Parking", "No parking"]],
        ]
        r[100] = [
            None,
            [["service", "Service options", [positive]]],
            None,
            None,
            None,
            [["accessibility", "Accessibility", [negative]]],
        ]
        row = normalize_place(r, full=True)
        self.assertTrue(row["attributes"][0]["available"])
        self.assertFalse(row["attributes"][1]["available"])
        self.assertEqual(row["attributes"][1]["description"], "No parking")
        self.assertEqual(row["pricing"]["label"], "IRR 1–1,000,000")

    def test_photo_merge_keeps_metadata_without_hard_storage_caps(self):
        config, _, _, _ = prepare_options(
            "q", scope="bounds", bounds=Bounds(0, 0, 2, 2)
        )
        store = GoogleStore(None, config, fresh=False)
        try:
            store._upsert(
                "one",
                {
                    "id": "one",
                    "photos": [
                        {
                            "photo_id": "p",
                            "url": "https://lh3.googleusercontent.com/a=w200",
                            "author_name": "A",
                        }
                    ],
                    "reviews": [
                        {"review_id": str(i), "text": "Review", "author_name": "A"}
                        for i in range(250)
                    ],
                },
                {"kind": "details"},
            )
            store._upsert(
                "one",
                {
                    "photos": [
                        {
                            "url": "https://lh3.googleusercontent.com/a=w400",
                            "label": "Photo 1",
                        }
                    ]
                },
                {"kind": "photos"},
            )
            store._upsert(
                "one",
                {
                    "photos": [
                        {
                            "photo_id": "p",
                            "url": "https://lh3.googleusercontent.com/new-opaque-url=w400",
                        }
                    ]
                },
                {"kind": "photos"},
            )
            row = store.locations()[0]
            self.assertEqual(len(row["reviews"]), 250)
            self.assertEqual(len(row["photos"]), 1)
            self.assertEqual(row["photos"][0]["author_name"], "A")
            self.assertEqual(row["photos"][0]["photo_id"], "p")
            self.assertGreaterEqual(len(row["photos"][0]["url_variants"]), 2)
        finally:
            store.close()


class FakeReader:
    def __init__(self, records, *, end=False, reason="page_limit", fail=False):
        self.rows = [normalize_place(r) for r in records]
        self.records, self.calls, self.phase = {}, [], None
        self.end, self.reason, self.fail = end, reason, fail

    async def search(self, query, bounds, zoom, budget, **kwargs):
        budget.take()
        self.calls.append("search")
        self.phase = "search"
        self.records = {r["id"]: r for r in self.rows}
        if self.fail:
            raise GoogleMapsError("blocked", status=429, retry_at=9999999999)
        return {
            "locations": self.rows,
            "list_end_observed": self.end,
            "stop_reason": self.reason,
            "warnings": [],
        }

    async def details(self, row, budget, **kwargs):
        budget.take()
        self.calls.append("details")
        self.phase = "details"
        return {**row, "phone": "new phone", "opening_hours": []}


class RichReader(FakeReader):
    async def resource(self, kind, row, budget, *, save, **kwargs):
        budget.take()
        self.calls.append(kind)
        self.phase = kind
        patch = {
            "collections": {
                kind: {
                    "status": "collected",
                    "stop_reason": "page_limit",
                    "complete": False,
                }
            }
        }
        if kind == "reviews":
            patch["reviews"] = [
                {
                    "review_id": "live",
                    "text": "Saved before failure",
                    "author_name": "A",
                }
            ]
        save(patch)
        if self.fail:
            raise GoogleMapsError("blocked", status=429, retry_at=9999999999)
        return patch


class CrawlTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.bounds = Bounds(0, 0, 2, 2)
        self.config, _, _, _ = prepare_options(
            "q", scope="bounds", bounds=self.bounds, min_depth=0, max_depth=2
        )
        self.store = GoogleStore(None, self.config, fresh=False)

    def tearDown(self):
        self.store.close()

    async def run_crawl(self, reader, discovery=1, enrich=0, **options):
        return await collect(
            self.store,
            reader,
            None,
            self.bounds,
            ActionBudget(discovery),
            ActionBudget(enrich),
            **options,
        )

    async def test_outside_fill_does_not_refine(self):
        r = await self.run_crawl(
            FakeReader([record(i, x=20, y=20) for i in range(1, 31)])
        )
        self.assertEqual(r["coverage"]["pending_tiles"], 0)
        self.assertEqual(r["coverage"]["items_inside_requested_tile"], 0)
        self.assertEqual(r["count"], 0)

    async def test_dense_local_refinement_and_interleaved_enrichment(self):
        reader = FakeReader([record(i) for i in range(1, 21)])
        r = await self.run_crawl(reader, discovery=2, enrich=2)
        self.assertEqual(reader.calls[:4], ["search", "details", "search", "details"])
        self.assertEqual(r["count"], 20)
        self.assertGreater(r["coverage"]["pending_tiles"], 0)
        self.assertEqual(r["enrichment"]["completed_places"], 2)
        self.assertFalse(r["coverage"]["exhaustive"])

    async def test_cutoff_resume_and_preserved_partial_batches(self):
        r = await self.run_crawl(FakeReader([record()], reason="action_budget"))
        self.assertEqual(r["coverage"]["pending_tiles"], 1)
        r = await self.run_crawl(FakeReader([record(2)], fail=True))
        self.assertEqual(r["count"], 2)
        self.assertEqual(r["status"], "partial_error")
        self.assertEqual(r["error_info"]["http_status"], 429)
        r = await self.run_crawl(FakeReader([record(3)], end=True, reason="list_end"))
        self.assertEqual(r["coverage"]["pending_tiles"], 0)
        self.assertEqual(r["count"], 3)

    async def test_details_only_resume(self):
        await self.run_crawl(FakeReader([record()], end=True), enrichment="none")
        reader = FakeReader([])
        r = await self.run_crawl(reader, discovery=0, enrich=1)
        self.assertEqual(reader.calls, ["details"])
        self.assertEqual(r["locations"][0]["phone"], "new phone")
        self.assertEqual(r["locations"][0]["opening_hours"], [])

    async def test_full_resources_resume_and_larger_limits_reopen_only_collections(
        self,
    ):
        reader = RichReader([record()], end=True)
        r = await self.run_crawl(reader, enrich=2, enrichment="full")
        self.assertEqual(reader.calls, ["search", "details", "about"])
        self.assertEqual(r["enrichment"]["resources"]["about"]["done"], 1)
        reader = RichReader([])
        r = await self.run_crawl(reader, discovery=0, enrich=10, enrichment="full")
        self.assertEqual(reader.calls, ["menu", "reviews", "photos"])
        self.assertEqual(r["enrichment"]["full_incomplete_places"], 0)
        reader = RichReader([])
        await self.run_crawl(
            reader,
            discovery=0,
            enrich=10,
            enrichment="full",
            review_pages=30,
            photo_pages=30,
        )
        self.assertEqual(reader.calls, ["reviews", "photos"])
        reader = RichReader([])
        await self.run_crawl(
            reader,
            discovery=0,
            enrich=10,
            enrichment="full",
            review_pages=10,
            photo_pages=10,
        )
        self.assertEqual(reader.calls, [])

    async def test_resource_partial_data_committed_before_block(self):
        await self.run_crawl(
            RichReader([record()], end=True), enrich=3, enrichment="full"
        )
        reader = RichReader([], fail=True)
        r = await self.run_crawl(reader, discovery=0, enrich=1, enrichment="full")
        self.assertEqual(r["status"], "partial_error")
        self.assertEqual(
            r["locations"][0]["reviews"][0]["text"], "Saved before failure"
        )
        self.assertEqual(r["enrichment"]["resources"]["reviews"]["pending"], 1)

    async def test_region_filter_and_offline_export(self):
        config, _, mask, bounds = prepare_options(
            "q", province="Tehran", min_depth=0, max_depth=0
        )
        self.store.close()
        self.store = GoogleStore(None, config, fresh=False)
        reader = FakeReader(
            [record(1, 51.389, 35.689), record(2, 50.966, 35.832)], end=True
        )
        r = await collect(
            self.store,
            reader,
            mask,
            bounds,
            ActionBudget(1),
            ActionBudget(0),
            enrichment="none",
        )
        self.assertEqual(r["count"], 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "google.sqlite3"
            with patch(
                "playwright.async_api.async_playwright",
                side_effect=AssertionError("unexpected Chrome"),
            ):
                r = await search_browser(
                    "q",
                    scope="bounds",
                    bounds=self.bounds,
                    min_depth=0,
                    max_requests=0,
                    enrich_requests=0,
                    checkpoint=path,
                )
            self.assertEqual(r["count"], 0)
            with self.assertRaises(RuntimeError):
                await search_browser(
                    "different",
                    scope="bounds",
                    bounds=self.bounds,
                    min_depth=0,
                    max_requests=0,
                    enrich_requests=0,
                    checkpoint=path,
                )


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_api_validation_and_partial_error(self):
        calls = []

        async def searcher(**kwargs):
            calls.append(kwargs)
            return {
                "error": "blocked",
                "locations": [{"id": "one"}],
                "error_info": {"http_status": 429, "retry_at": 9999999999},
            }

        client = TestClient(TestServer(create_app(searcher=searcher)))
        await client.start_server()
        try:
            r = await client.post(
                "/search",
                json={
                    "query": "داروخانه",
                    "province": "تهران",
                    "enrichment": "full",
                    "photo_pages": 30,
                    "review_pages": 30,
                    "max_reviews": 0,
                    "max_photos": 0,
                },
            )
            self.assertEqual(r.status, 429)
            self.assertIn("Retry-After", r.headers)
            self.assertEqual(len((await r.json())["locations"]), 1)
            self.assertEqual(calls[0]["photo_pages"], 30)
            r = await client.get("/provinces")
            self.assertEqual(len((await r.json())["provinces"]), 31)
            r = await client.post("/search", json={"query": "q", "max_requests": True})
            self.assertEqual(r.status, 400)
            self.assertEqual(len(calls), 1)
        finally:
            await client.close()


if __name__ == "__main__":
    unittest.main()
