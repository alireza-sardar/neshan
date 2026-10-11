"""Regressions from the Isfahan crawl, including real lazy-list DOM behavior."""

import json
import shutil
import time
import unittest
from unittest.mock import patch

from playwright.async_api import async_playwright
from test_google_maps import FakeReader, RichReader, record

from google_maps_api import options
from google_maps_browser import ActionBudget, GoogleMapsBrowser
from google_maps_enrichment import collect_resource
from google_maps_fields import (
    normalize_hours_interval,
    normalize_place,
    query_relevance,
)
from google_maps_search import GoogleStore, collect, prepare_options, snapshot
from neshan_search import Bounds


class HoursAndRelevanceTests(unittest.TestCase):
    def test_midnight_sparse_arrays_preserve_label_and_repair_clocks(self):
        r = record()
        r[203] = [
            [
                [
                    "Monday",
                    1,
                    None,
                    [["5 PM–12 AM", [[17], []]], ["12:30 AM–12 PM", [[], [12]]]],
                ]
            ]
        ]
        intervals = normalize_place(r, full=True)["opening_intervals"][0]["intervals"]
        self.assertEqual(
            (intervals[0]["opens"], intervals[0]["closes"]), ("17:00", "00:00")
        )
        self.assertEqual(intervals[0]["closes_day_offset"], 1)
        self.assertEqual(intervals[1]["opens"], "00:30")
        self.assertEqual(intervals[1]["closes"], "12:00")
        self.assertEqual(intervals[1]["closes_day_offset"], 0)
        self.assertEqual(intervals[0]["label"], "5 PM–12 AM")

    def test_hours_localization_status_and_ambiguous_labels(self):
        for label, opens, closes in (
            ("۴:۳۰ بعد از ظهر–۱۲ قبل از ظهر", "16:30", "00:00"),
            ("٠٩:٣٠ تا ٢٤:٠٠", "09:30", "24:00"),
        ):
            row = normalize_hours_interval({"label": label})
            self.assertEqual((row["opens"], row["closes"]), (opens, closes))
        for label, state in (
            ("Open 24 hours", "open_24_hours"),
            ("شبانه‌روزی", "open_24_hours"),
            ("Closed", "closed"),
        ):
            row = normalize_hours_interval({"label": label})
            self.assertEqual(row["state"], state)
            self.assertIsNone(row.get("opens"))
        for label in ("24:30–08:00", "13 PM–12 AM", "10–12 PM", "Unknown"):
            row = normalize_hours_interval({"label": label})
            self.assertIsNone(row.get("opens"))
            self.assertIsNone(row.get("closes"))

    def test_source_category_is_not_verified_business_relevance(self):
        row = query_relevance(
            "بردگیم", {"title": "گیم‌نت مثال", "categories": ["Boardgame club"]}
        )
        self.assertEqual(row["status"], "mixed_evidence")
        self.assertFalse(row["verified"])
        self.assertTrue(row["needs_review"])
        self.assertIn({"field": "categories", "term": "boardgame"}, row["evidence"])
        row = query_relevance(
            "بردگیم",
            {"title": "Example", "reviews": [{"original_text": "بازی رومیزی داشت"}]},
        )
        self.assertEqual(row["status"], "direct_evidence")
        self.assertEqual(row["evidence"][0]["field"], "reviews")

    def test_api_accepts_targeted_retry_and_validates_operational_options(self):
        self.assertTrue(
            options(
                {"query": "q", "retry_limited": True, "discovery_order": "breadth"}
            )["retry_limited"]
        )
        for invalid in ({"retry_limited": 1}, {"discovery_order": "unknown"}):
            with self.assertRaises(ValueError):
                options({"query": "q", **invalid})


class RetryAndSchedulingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bounds = Bounds(0, 0, 2, 2)
        config, _, _, _ = prepare_options(
            "q", scope="bounds", bounds=self.bounds, min_depth=0, max_depth=2
        )
        self.store = GoogleStore(None, config, fresh=False)

    async def asyncTearDown(self):
        self.store.close()

    async def run_crawl(self, reader, **kwargs):
        return await collect(
            self.store,
            reader,
            None,
            self.bounds,
            ActionBudget(0),
            ActionBudget(30),
            enrichment="full",
            **kwargs,
        )

    async def test_old_empty_reviews_retry_without_reopening_complete_resources(self):
        await collect(
            self.store,
            RichReader([record()], end=True),
            None,
            self.bounds,
            ActionBudget(1),
            ActionBudget(10),
            enrichment="full",
        )
        ident = normalize_place(record())["id"]
        with self.store.transaction():
            self.store._upsert(
                ident,
                {
                    "collections": {
                        "reviews": {
                            "status": "limited",
                            "stop_reason": "no_rendered_items",
                            "count": 0,
                        }
                    }
                },
                {"kind": "reviews"},
            )
        reader = RichReader([])
        result = await self.run_crawl(reader)
        self.assertEqual(reader.calls, ["reviews"])
        self.assertTrue(result["enrichment"]["attempts_finished"])
        reader = RichReader([])
        await self.run_crawl(reader)
        self.assertEqual(reader.calls, [])

    async def test_transient_retries_are_bounded_and_cooldown_applies(self):
        class EmptyReader(RichReader):
            async def resource(self, kind, row, budget, *, save, **kwargs):
                budget.take()
                self.calls.append(kind)
                value = {
                    "collections": {
                        kind: {
                            "status": "limited",
                            "stop_reason": "no_rendered_items",
                            "count": 0,
                        }
                    }
                }
                save(value)
                return value

        await collect(
            self.store,
            RichReader([record()], end=True),
            None,
            self.bounds,
            ActionBudget(1),
            ActionBudget(10),
            enrichment="full",
        )
        ident = normalize_place(record())["id"]
        with self.store.transaction():
            self.store._upsert(
                ident,
                {
                    "collections": {
                        "reviews": {
                            "status": "limited",
                            "stop_reason": "no_rendered_items",
                            "count": 0,
                        }
                    }
                },
                {"kind": "reviews"},
            )
        now = time.time()
        with patch("google_maps_search.time.time", return_value=now):
            reader = EmptyReader([])
            await self.run_crawl(reader)
            self.assertEqual(reader.calls, ["reviews"])
        with patch("google_maps_search.time.time", return_value=now + 1):
            reader = EmptyReader([])
            await self.run_crawl(reader)
            self.assertEqual(reader.calls, [])
        with patch("google_maps_search.time.time", return_value=now + 301):
            reader = EmptyReader([])
            await self.run_crawl(reader)
            self.assertEqual(reader.calls, ["reviews"])
        with patch("google_maps_search.time.time", return_value=now + 602):
            reader = EmptyReader([])
            await self.run_crawl(reader)
            self.assertEqual(reader.calls, [])

    async def test_zero_action_cached_jobs_do_not_stop_queue_drain(self):
        class CachedReader(RichReader):
            async def resource(self, kind, row, budget, *, save, **kwargs):
                self.calls.append(kind)
                value = {
                    "collections": {
                        kind: {
                            "status": "unavailable",
                            "stop_reason": "tab_missing",
                            "count": 0,
                        }
                    }
                }
                save(value)
                return value

        result = await collect(
            self.store,
            CachedReader([record()], end=True),
            None,
            self.bounds,
            ActionBudget(1),
            ActionBudget(10),
            enrichment="full",
        )
        self.assertEqual(result["enrichment"]["pending_jobs"], 0)
        self.assertEqual(result["enrichment"]["actions_this_run"], 1)

    async def test_explicit_retry_preserves_complete_reviews_and_retries_only_limited_photos(
        self,
    ):
        await collect(
            self.store,
            RichReader([record()], end=True),
            None,
            self.bounds,
            ActionBudget(1),
            ActionBudget(10),
            enrichment="full",
        )
        ident = normalize_place(record())["id"]
        with self.store.transaction():
            self.store._upsert(
                ident,
                {
                    "collections": {
                        "reviews": {
                            "status": "complete",
                            "stop_reason": "expected_total",
                            "count": 1,
                        },
                        "photos": {
                            "status": "limited",
                            "stop_reason": "stalled_list",
                            "count": 0,
                        },
                    }
                },
                {"kind": "photos"},
            )
        reader = RichReader([])
        await self.run_crawl(reader, retry_limited=True)
        self.assertEqual(reader.calls, ["photos"])
        self.assertEqual(self.store.locations()[0]["reviews"][0]["review_id"], "live")

    async def test_resource_queue_groups_places_and_reuses_preferred_identity(self):
        for n in (1, 2):
            ident = normalize_place(record(n))["id"]
            for priority, kind in enumerate(("about", "menu", "reviews", "photos"), 1):
                self.store.ensure_job(kind, ident, priority=priority)
        first = normalize_place(record(1))["id"]
        second = normalize_place(record(2))["id"]
        self.assertEqual(
            self.store.next_job(
                ("about", "menu", "reviews", "photos"), preferred_target=second
            )["target"],
            second,
        )
        job = self.store.next_job(("about", "menu", "reviews", "photos"))
        self.assertEqual((job["target"], job["kind"]), (first, "about"))
        self.store.complete_job(job["key"])
        job = self.store.next_job(("about", "menu", "reviews", "photos"))
        self.assertEqual((job["target"], job["kind"]), (first, "menu"))

    async def test_yield_order_records_gain_and_preserves_all_children(self):
        await collect(
            self.store,
            FakeReader([record(1, 0.25, 0.25)]),
            None,
            self.bounds,
            ActionBudget(1),
            ActionBudget(0),
        )
        result = snapshot(self.store)
        self.assertEqual(result["coverage"]["pending_tiles"], 4)
        self.assertEqual(result["coverage"]["yield_by_depth"][0]["new_local_places"], 1)
        hints = [
            r[0]
            for r in self.store.db.execute(
                "SELECT yield_hint FROM tiles WHERE status='pending'"
            )
        ]
        self.assertEqual(hints, [1.0] * 4)
        self.store.db.execute(
            "UPDATE tiles SET yield_hint=9 WHERE id=(SELECT MAX(id) FROM tiles)"
        )
        self.assertEqual(
            self.store.next_tile()["id"],
            self.store.db.execute("SELECT MAX(id) FROM tiles").fetchone()[0],
        )


@unittest.skipUnless(
    shutil.which("google-chrome"), "local Chrome required for DOM regressions"
)
class LazyDOMTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(
            executable_path=shutil.which("google-chrome"),
            headless=True,
            args=["--no-sandbox"],
        )
        self.page = await self.browser.new_page()
        await self.page.route("**/*", lambda route: route.abort())

        async def short_wait(_):
            await self.page.evaluate(
                "() => new Promise(resolve => setTimeout(resolve, 10))"
            )

        self.page.wait_for_timeout = short_wait

    async def asyncTearDown(self):
        await self.browser.close()
        await self.pw.stop()

    def reader(self):
        page = self.page

        class Reader:
            phase = None

            def __init__(self):
                self.photos = {}

            async def details(self, location, budget):
                budget.take()
                return {**location, "rating_vote_count": 2}

            async def act(self, operation, budget):
                budget.take()
                return await operation()

        reader = Reader()
        reader.page = page
        return reader

    async def review_fixture(self):
        await self.page.set_content("""<main role=main>
          <button role=tab aria-label="Reviews for Test">Reviews</button>
          <div id=pane style="height:200px;overflow-y:auto"><div style="height:700px">Topics</div><section id=list></section></div>
          <script>pane.addEventListener('scroll',()=>{
            if(list.children.length)return;
            for(let i=0;i<2;i++)list.insertAdjacentHTML('beforeend',
              '<div data-review-id="review-'+i+'"><span class=d4r55>Reviewer</span><span class=kvMYJc aria-label="5 stars"></span><span class=wiI7pd>Full comment</span></div>');
          });</script></main>""")

    async def test_first_reviews_load_only_after_panel_scroll(self):
        await self.review_fixture()
        budget, saved = ActionBudget(5), []
        result = await collect_resource(
            self.reader(),
            "reviews",
            {"id": "one"},
            budget,
            pages=100,
            limit=0,
            save=lambda row: saved.append(json.loads(json.dumps(row))),
        )
        self.assertEqual(
            result["collections"]["reviews"]["stop_reason"], "expected_total"
        )
        self.assertEqual(len(result["reviews"]), 2)
        self.assertEqual(budget.used, 3)
        self.assertTrue(saved[-1]["collections"]["reviews"]["text_complete"])

    async def test_readiness_budget_cutoff_preserves_partial_reviews_for_resume(self):
        await self.review_fixture()
        budget, saved = ActionBudget(2), []
        result = await collect_resource(
            self.reader(),
            "reviews",
            {"id": "one", "reviews": [{"review_id": "prior", "text": "Already saved"}]},
            budget,
            pages=100,
            limit=0,
            save=saved.append,
        )
        self.assertEqual(result["collections"]["reviews"]["status"], "pending")
        self.assertEqual(
            result["collections"]["reviews"]["stop_reason"], "action_budget"
        )
        self.assertEqual(result["reviews"][0]["review_id"], "prior")
        self.assertEqual(budget.used, 2)

    async def test_first_photos_load_only_after_gallery_panel_scroll(self):
        await self.page.set_content("""<main role=main><button aria-label="See photos">Photos</button>
          <div id=pane style="height:200px;overflow-y:auto"><div style="height:700px">Gallery</div><section id=list></section></div>
          <script>pane.addEventListener('scroll',()=>{if(!list.children.length)list.innerHTML=
            '<div data-photo-index="0"><div style="height:40px;background-image:url(https://lh3.googleusercontent.com/fixture)"></div></div>'});</script></main>""")
        result = await collect_resource(
            self.reader(),
            "photos",
            {"id": "one"},
            ActionBudget(5),
            pages=1,
            limit=1,
            save=lambda row: None,
        )
        self.assertEqual(result["collections"]["photos"]["stop_reason"], "item_limit")
        self.assertEqual(len(result["photos"]), 1)

    async def test_active_view_reuse_rejects_other_place_and_navigation(self):
        reader = GoogleMapsBrowser.__new__(GoogleMapsBrowser)
        reader.page, reader.reused_detail_views = self.page, 0
        row = {"id": "0xabc:0x1", "feature_id": "0xabc:0x1", "cid": "1"}
        reader.active_place = row
        await self.page.unroute("**/*")
        await self.page.route(
            "https://www.google.com/**",
            lambda route: route.fulfill(body='<button role="tab">About</button>'),
        )
        await self.page.goto("https://www.google.com/maps?cid=1")
        calls = []

        async def details(location, budget):
            calls.append(location["cid"])
            budget.take()
            return location

        reader.details = details
        self.assertTrue((await reader.resource_details(row, ActionBudget(1)))[1])
        other = {**row, "feature_id": "0xabc:0x2", "cid": "2"}
        self.assertFalse((await reader.resource_details(other, ActionBudget(1)))[1])
        await self.page.goto("https://www.google.com/maps?cid=2")
        self.assertFalse((await reader.resource_details(row, ActionBudget(1)))[1])
        await self.page.goto(
            "https://www.google.com/maps/place/Test/data=!1s0xabc:0x10"
        )
        self.assertFalse((await reader.resource_details(row, ActionBudget(1)))[1])
        self.assertEqual(calls, ["2", "1", "1"])
