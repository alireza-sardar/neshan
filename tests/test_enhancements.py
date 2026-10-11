import json
import io
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace
import sqlite3
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

from neshan_crawl import infer_category
from neshan_fields import detail_fields, vote_count
from neshan_search import (
    Bounds,
    CountryMask,
    SearchError,
    collect_tiles,
    normalize_location,
    search_browser,
    main,
)
from neshan_store import CrawlStore, merge_location
from neshan_transport import BrowserLane, RateController, TransportError, retry_after


def place(ident="a", **extra):
    return {
        "id": "poi_" + ident,
        "crowdId": ident,
        "title": "داروخانه تست",
        "type": "pharmacy",
        "typeTitle": "داروخانه",
        "location": {"x": 1.5, "y": 1.5},
        **extra,
    }


def config(min_depth=0):
    return {
        "version": 1,
        "query": "داروخانه",
        "bounds": asdict(Bounds(0, 0, 2, 2)),
        "iran": False,
        "min_depth": min_depth,
        "max_depth": 2,
    }


class FieldsTests(unittest.TestCase):
    def test_category_only_inferred_for_exact_label_not_named_business(self):
        self.assertEqual(infer_category("داروخانه", [place()]), "pharmacy")
        self.assertIsNone(infer_category("داروخانه تست", [place()]))

    def test_richer_search_and_review_flag(self):
        value = normalize_location(
            place(
                title=" بالانس کامپیوتری اسپرت ",
                isAd=False,
                images={"urls": ["https://example.org/photo"]},
                status={"description": "<b>باز است</b>"},
                rateStars={"rate": 4.5, "vote": "۱٬۲۳۴ رای"},
            )
        )
        self.assertEqual(value["rating_vote_count"], 1234)
        self.assertFalse(value["is_ad"])
        self.assertEqual(value["status_text"], "باز است")
        self.assertEqual(value["quality_flags"], ["source_category_title_conflict"])
        self.assertEqual(vote_count("٣ رای"), 3)

    def test_details_preserve_type_and_strip_markup(self):
        raw = {
            "hashId": "a",
            "type": "poi",
            "briefContent": {
                "title": "داروخانه تست",
                "layerTitle": "داروخانه",
                "descriptiveWorkHour": "<font>باز است</font>",
                "exactWorkHour": "۹ تا ۲۱",
                "actions": [{"action": "tel://021123", "handler": "dial"}],
            },
            "expandedContent": {
                "tabs": [
                    {
                        "containers": [
                            {
                                "items": [
                                    {
                                        "type": "work_hour",
                                        "days": [
                                            {
                                                "displayName": "<b>شنبه</b>",
                                                "workHour": "۹ تا ۲۱",
                                            }
                                        ],
                                    }
                                ]
                            }
                        ]
                    }
                ]
            },
            "rateStars": {"rate": 5, "votes": "۳ رای"},
        }
        value = detail_fields(raw, "a")
        self.assertNotIn("type", value)
        self.assertEqual(value["phone"], "021123")
        self.assertEqual(value["weekly_hours"][0]["day"], "شنبه")
        with self.assertRaises(ValueError):
            detail_fields(raw, "different")


class StoreTests(unittest.TestCase):
    def test_legacy_migration_retains_results_and_does_not_repeat_parent(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "old.sqlite3"
            db = sqlite3.connect(path)
            db.executescript(
                "CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE tiles(id INTEGER PRIMARY KEY,bounds TEXT,depth INTEGER,status TEXT,result_count INTEGER,observed_at REAL); CREATE TABLE locations(key TEXT PRIMARY KEY,payload TEXT,observed_at REAL);"
            )
            c = config(1)
            for key, value in {
                "config": c,
                "requests": 1,
                "excluded_results": 0,
                "skipped_tiles": 0,
            }.items():
                db.execute("INSERT INTO meta VALUES(?,?)", (key, json.dumps(value)))
            db.execute(
                'INSERT INTO tiles VALUES(1,?,0,"done",30,100)',
                (json.dumps(c["bounds"]),),
            )
            db.execute(
                'INSERT INTO tiles VALUES(2,?,0,"pending",NULL,NULL)',
                (json.dumps(c["bounds"]),),
            )
            db.execute(
                "INSERT INTO locations VALUES(?,?,100)",
                ("crowd_id:a", json.dumps(normalize_location(place()))),
            )
            db.commit()
            db.close()
            store = CrawlStore(path, c, fresh=False)
            self.assertEqual(store.count_locations(), 1)
            self.assertEqual(store.get_meta("requests"), 1)
            self.assertEqual(store.count_tiles("pending"), 4)
            self.assertEqual(store.next_tile()["depth"], 1)
            self.assertTrue(Path(str(path) + ".v1-backup").exists())
            store.close()

    def test_later_fields_merge_without_losing_contact_or_source(self):
        store = CrawlStore(None, config(), fresh=False)
        store.record(
            1,
            locations=[("crowd_id:a", normalize_location(place()))],
            children=[],
            saturated=False,
            result_count=1,
            excluded_count=0,
        )
        job = store.ensure_job("details", "a")
        store.complete_job(
            job,
            patch={"phone": "021123", "today_hours": "۹ تا ۲۱"},
            location_key="crowd_id:a",
        )
        store.record(
            1,
            locations=[
                (
                    "crowd_id:a",
                    {
                        **normalize_location(place()),
                        "image_urls": ["https://example.org/photo"],
                    },
                )
            ],
            children=[],
            saturated=False,
            result_count=1,
            excluded_count=0,
        )
        value = store.locations()[0]
        self.assertEqual(value["phone"], "021123")
        self.assertEqual(value["today_hours"], "۹ تا ۲۱")
        self.assertEqual(value["sources"], ["details", "search"])
        store.close()

    def test_completed_read_and_followup_job_roll_back_together(self):
        store = CrawlStore(None, config(), fresh=False)
        with self.assertRaises(RuntimeError), store.transaction():
            store.record(
                1,
                locations=[("crowd_id:a", normalize_location(place()))],
                children=[],
                saturated=False,
                result_count=1,
                excluded_count=0,
            )
            store.ensure_job("category", "pharmacy:1,1")
            raise RuntimeError("simulated interruption before commit")
        self.assertEqual(store.count_locations(), 0)
        self.assertEqual(store.count_jobs(("category",)), 0)
        self.assertEqual(store.get_meta("requests"), 0)
        self.assertEqual(store.count_tiles("pending"), 1)
        store.close()

    def test_major_cities_are_searched_before_a_geographic_corner(self):
        c = config(4)
        c["iran"] = True
        c["bounds"] = asdict(CountryMask().bounds)
        c["max_depth"] = 8
        store = CrawlStore(None, c, fresh=False)
        first = store.next_tile()
        self.assertEqual(first["depth"], 4)
        self.assertTrue(Bounds(**first["bounds"]).contains(51.389, 35.689))
        store.skip(first["id"])
        second = store.next_tile()
        self.assertTrue(Bounds(**second["bounds"]).contains(59.616, 36.288))
        store.close()

    def test_refresh_clears_stale_hours_and_updates_review_without_duplicate(self):
        old = {
            "status_text": "باز است",
            "today_hours": "۹ تا ۲۱",
            "weekly_hours": [{"day": "شنبه", "hours": "۹ تا ۲۱"}],
            "reviews": [
                {"share_url": "https://neshan.org/share/review/a", "likeCount": 1}
            ],
        }
        newer = merge_location(
            old,
            {"status_text": None, "today_hours": None, "weekly_hours": []},
            {"kind": "details"},
            100,
        )
        self.assertIsNone(newer["status_text"])
        self.assertEqual(newer["weekly_hours"], [])
        newest = merge_location(
            newer,
            {
                "reviews": [
                    {"share_url": "https://neshan.org/share/review/a", "likeCount": 2}
                ]
            },
            {"kind": "reviews"},
            101,
        )
        self.assertEqual(len(newest["reviews"]), 1)
        self.assertEqual(newest["reviews"][0]["likeCount"], 2)

    def test_one_lane_for_multiple_queries(self):
        with tempfile.TemporaryDirectory() as temp:
            lane = BrowserLane(Path(temp), "http://127.0.0.1:9339")
            with self.assertRaises(TransportError):
                BrowserLane(Path(temp), "http://127.0.0.1:9339")
            with self.assertRaises(TransportError):
                BrowserLane(Path(temp), "http://localhost:9339")
            lane.close()
            second = BrowserLane(Path(temp), "http://127.0.0.1:9339")
            second.close()


class RateTests(unittest.IsolatedAsyncioTestCase):
    async def test_retry_after_and_cooldown_survive_restart(self):
        with tempfile.TemporaryDirectory() as temp:
            now = [1000.0]

            async def sleep(seconds):
                now[0] += seconds

            path = Path(temp) / "rate.sqlite3"
            rate = RateController(
                path, 0, max_wait=0, clock=lambda: now[0], sleep=sleep
            )
            calls = []

            async def operation():
                calls.append(1)
                return {"status": 429, "retry_after": "120"}

            with self.assertRaises(TransportError):
                await rate.request(operation)
            self.assertEqual(len(calls), 1)
            self.assertEqual(rate.get("cooldown_until", 0), 1120)
            rate.close()
            other = RateController(
                path, 0, max_wait=0, clock=lambda: now[0], sleep=sleep
            )
            with self.assertRaises(TransportError):
                await other.request(operation)
            self.assertEqual(len(calls), 1)
            other.close()
            self.assertEqual(retry_after("Thu, 01 Jan 1970 00:18:40 GMT", 1000), 120)

    async def test_bounded_backoff_then_success(self):
        with tempfile.TemporaryDirectory() as temp:
            now = [1000.0]

            async def sleep(seconds):
                now[0] += seconds

            rate = RateController(
                Path(temp) / "rate.sqlite3",
                0,
                max_wait=90,
                clock=lambda: now[0],
                sleep=sleep,
            )
            responses = iter(
                [{"status": 429, "retry_after": None}, {"status": 200, "text": "ok"}]
            )

            async def operation():
                return next(responses)

            self.assertEqual((await rate.request(operation))["text"], "ok")
            self.assertEqual(rate.retries, 1)
            self.assertEqual(rate.attempts, 2)
            rate.close()


class EnhancedCrawlTests(unittest.IsolatedAsyncioTestCase):
    async def test_category_budget_resume_filter_and_merge(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "crawl.sqlite3"
            calls = []

            async def category(data):
                calls.append("category")
                return [
                    place(actions=[{"type": "CALL", "metaData": '{"phone":"021123"}'}]),
                    place("b", type="bank"),
                ]

            async def tile(bounds):
                calls.append("tile")
                return [place()]

            options = dict(
                checkpoint=path,
                max_depth=0,
                min_depth=0,
                delay_seconds=0,
                category="pharmacy",
                fetch_category=category,
            )
            first = await collect_tiles(
                "داروخانه", Bounds(0, 0, 2, 2), tile, max_requests=1, **options
            )
            self.assertEqual(first["count"], 1)
            second = await collect_tiles(
                "داروخانه", Bounds(0, 0, 2, 2), tile, max_requests=1, **options
            )
            self.assertEqual(calls, ["category", "tile"])
            self.assertEqual(second["locations"][0]["phone"], "021123")
            self.assertTrue(second["coverage"]["scan_finished"])

    async def test_enrichment_cache_and_separate_budget(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "crawl.sqlite3"
            calls = []

            async def tile(bounds):
                return [place()]

            async def resource(kind, data):
                calls.append(kind)
                return {
                    "hashId": "a",
                    "briefContent": {
                        "title": "داروخانه تست",
                        "exactWorkHour": "شبانه‌روزی",
                    },
                }

            options = dict(
                checkpoint=path,
                max_depth=0,
                min_depth=0,
                delay_seconds=0,
                fetch_resource=resource,
                enrichment="details",
                enrich_requests=1,
            )
            first = await collect_tiles(
                "داروخانه", Bounds(0, 0, 2, 2), tile, max_requests=1, **options
            )
            self.assertEqual(first["locations"][0]["today_hours"], "شبانه‌روزی")
            second = await collect_tiles(
                "داروخانه", Bounds(0, 0, 2, 2), tile, max_requests=0, **options
            )
            self.assertEqual(calls, ["details"])
            self.assertEqual(second["enrichment"]["requests_this_run"], 0)

    async def test_photo_pagination_stays_within_limit_and_budget(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "crawl.sqlite3"
            calls = []

            async def tile(bounds):
                return [place()]

            async def resource(kind, data):
                calls.append((kind, data["page"]))
                if kind == "details":
                    return {"hashId": "a", "briefContent": {}}
                if kind == "breadcrumbs":
                    return {"itemListElement": []}
                if kind == "photos":
                    return {
                        "photos": [
                            {"data": {"url": f"https://example.org/{data['page']}"}}
                        ],
                        "lastPageNumber": 10,
                    }
                if kind == "reviews":
                    return []
                if kind == "branches":
                    return {"branch_list": []}
                return {"items": []}

            result = await collect_tiles(
                "داروخانه",
                Bounds(0, 0, 2, 2),
                tile,
                max_requests=1,
                max_depth=0,
                min_depth=0,
                delay_seconds=0,
                checkpoint=path,
                fetch_resource=resource,
                enrichment="full",
                enrich_requests=7,
                max_pages=2,
            )
            self.assertEqual([page for kind, page in calls if kind == "photos"], [0, 1])
            self.assertEqual(len(result["locations"][0]["photos"]), 2)
            self.assertTrue(
                result["locations"][0]["resource_status"]["photos"]["truncated"]
            )

    async def test_increasing_photo_limit_resumes_without_rereading_cached_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "crawl.sqlite3"
            calls = []

            async def tile(bounds):
                return [place()]

            async def resource(kind, data):
                calls.append((kind, data["page"]))
                if kind == "details":
                    return {"hashId": "a", "briefContent": {}}
                if kind == "breadcrumbs":
                    return {"itemListElement": []}
                if kind == "photos":
                    return {
                        "photos": [
                            {"data": {"url": f"https://example.org/{data['page']}"}}
                        ],
                        "lastPageNumber": 2,
                    }
                if kind == "reviews":
                    return []
                if kind == "branches":
                    return {"branch_list": []}
                return {"items": []}

            options = {
                "checkpoint": path,
                "max_depth": 0,
                "min_depth": 0,
                "delay_seconds": 0,
                "fetch_resource": resource,
                "enrichment": "full",
            }
            await collect_tiles(
                "داروخانه",
                Bounds(0, 0, 2, 2),
                tile,
                max_requests=1,
                enrich_requests=6,
                max_pages=1,
                **options,
            )
            second = await collect_tiles(
                "داروخانه",
                Bounds(0, 0, 2, 2),
                tile,
                max_requests=0,
                enrich_requests=1,
                max_pages=2,
                **options,
            )
            self.assertEqual([page for kind, page in calls if kind == "photos"], [0, 1])
            self.assertEqual(len(second["locations"][0]["photos"]), 2)
            self.assertEqual(second["enrichment"]["requests_this_run"], 1)

    async def test_missing_place_does_not_block_other_enrichment(self):
        with tempfile.TemporaryDirectory() as temp:

            async def tile(bounds):
                return [place("a"), place("b")]

            async def resource(kind, data):
                if data["crowd_id"] == "a":
                    raise SearchError("not found", info={"http_status": 404})
                return {"hashId": "b", "briefContent": {"exactWorkHour": "شبانه‌روزی"}}

            result = await collect_tiles(
                "داروخانه",
                Bounds(0, 0, 2, 2),
                tile,
                max_requests=1,
                max_depth=0,
                delay_seconds=0,
                checkpoint=Path(temp) / "crawl.sqlite3",
                fetch_resource=resource,
                enrichment="details",
                enrich_requests=2,
            )
            self.assertIsNone(result["error"])
            self.assertEqual(result["enrichment"]["failed_requests"], 1)
            self.assertTrue(any(x.get("today_hours") for x in result["locations"]))


class FailureReportingTests(unittest.TestCase):
    def test_cli_reports_partial_failure_and_still_outputs_json(self):
        result = {
            "count": 1,
            "locations": [],
            "error": "Neshan read returned HTTP 429",
            "error_info": {"retry_at": 1000},
        }
        output = io.StringIO()
        errors = io.StringIO()
        with (
            patch("sys.argv", ["neshan-search", "داروخانه"]),
            patch("neshan_search.search_browser", new=AsyncMock(return_value=result)),
            redirect_stdout(output),
            redirect_stderr(errors),
        ):
            status = main()
        self.assertEqual(status, 2)
        self.assertEqual(json.loads(output.getvalue())["count"], 1)
        self.assertIn("Partial results saved", errors.getvalue())
        self.assertIn("Resume after", errors.getvalue())


class PreflightTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_cooldown_preserves_results_without_opening_chrome(self):
        with tempfile.TemporaryDirectory() as temp:
            checkpoint = Path(temp) / "query.sqlite3"

            async def tile(bounds):
                return [place()]

            await collect_tiles(
                "داروخانه",
                Bounds(0, 0, 2, 2),
                tile,
                max_requests=1,
                max_depth=0,
                min_depth=0,
                delay_seconds=0,
                checkpoint=checkpoint,
            )

            class Rate:
                def __init__(self, *args, **kwargs):
                    pass

                async def ready(self):
                    raise TransportError("cooldown", status=429, retry_at=2000)

                def summary(self):
                    return {"attempts_this_run": 0}

                def close(self):
                    pass

            with (
                patch("neshan_transport.RateController", Rate),
                patch(
                    "neshan_transport.BrowserLane",
                    return_value=SimpleNamespace(close=lambda: None),
                ),
                patch("playwright.async_api.async_playwright") as browser,
            ):
                result = await search_browser(
                    "داروخانه",
                    bounds=Bounds(0, 0, 2, 2),
                    scope="bounds",
                    checkpoint=checkpoint,
                    max_depth=0,
                    max_requests=1,
                )
            browser.assert_not_called()
            self.assertEqual(result["count"], 1)
            self.assertEqual(result["error_info"]["http_status"], 429)
            self.assertFalse(result["enrichment"]["finished"])
