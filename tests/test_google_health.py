"""Regression checks for protocol drift, durable recovery and service health."""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from test_google_maps import FakeReader, record

from google_maps_api import create_app
from google_maps_browser import ActionBudget, GoogleMapsBrowser, empty_search
from google_maps_enrichment import clean_link
from google_maps_fields import (
    GoogleMapsError,
    decode_payload,
    merge_photos,
    normalize_link,
    normalize_place,
    public_url,
)
from google_maps_search import (
    GoogleStore,
    close_owned,
    collect,
    prepare_options,
    snapshot,
    write_output,
)
from neshan_search import Bounds
from neshan_transport import BrowserLane, RateController, TransportError


class IntegrityTests(unittest.TestCase):
    def test_business_redirects_still_exclude_google_account_links(self):
        self.assertEqual(
            clean_link("https://www.google.com/url?q=https%3A%2F%2Fexample.com"),
            "https://example.com",
        )
        self.assertIsNone(
            clean_link(
                "https://www.google.com/url?q=https%3A%2F%2Faccounts.google.com%2FLogin"
            )
        )

    def test_observed_empty_search_messages(self):
        for text in (
            "Google Maps can't find unknown",
            "Google Maps couldn’t find unknown",
            "No results found",
            "نتیجه‌ای یافت نشد",
            "Google Maps نمی‌تواند موردی را پیدا کند",
        ):
            self.assertTrue(empty_search(text))
        self.assertFalse(empty_search("20 places found"))

    def test_malformed_wrappers_fail_with_protocol_error(self):
        for body in (None, 5, [], {}):
            with self.subTest(body=body), self.assertRaises(GoogleMapsError):
                decode_payload(json.dumps({"c": 0, "d": body}))

    def test_optional_field_drift_is_sanitized(self):
        for index in (13, 76, 178, 100, 203):
            r = record()
            r[index] = 42 if index != 100 else [None, 42, None, None, None, 42]
            with self.subTest(index=index):
                try:
                    row = normalize_place(r, full=True)
                except GoogleMapsError as exc:
                    self.assertNotIn("42", str(exc))
                else:
                    json.dumps(row, allow_nan=False)

    def test_invalid_urls_and_link_coordinates_are_ignored(self):
        for url in (
            "https://[broken",
            "https://example.com:invalid",
            "https://user:pass@example.com",
            "https://example.com/\nprivate",
        ):
            self.assertIsNone(public_url(url))
            self.assertIsNone(normalize_link({"href": url, "label": "Test"}))
        self.assertIsNone(
            normalize_link(
                {
                    "href": "https://www.google.com/maps/place/x/data=!1s0xabc:0x1!3d1..2!4d2",
                    "label": "Test",
                }
            )
        )

    def test_optional_nonfinite_values_and_invalid_dates(self):
        r = record()
        r[84] = [[[1, [[8, float("nan"), "busy"]]]]]
        r[203] = [
            [["Monday", 1, [2026, 2, 30], [["Invalid time", [[24, 30], [8, 0]]]]]]
        ]
        row = normalize_place(r, full=True)
        json.dumps(row, allow_nan=False)
        self.assertIsNone(row["popular_times"][0]["slots"][0]["relative_busyness"])
        self.assertIsNone(row["opening_hours"][0]["date"])
        self.assertIsNone(row["opening_intervals"][0]["intervals"][0]["opens"])

    def test_photo_alias_bridge_coalesces_without_losing_metadata(self):
        a, b = (
            "https://lh3.googleusercontent.com/a",
            "https://lh3.googleusercontent.com/b",
        )
        rows = merge_photos(
            [
                {"photo_id": "one", "url": a, "author_name": "A"},
                {"url": b, "label": "DOM"},
                {"photo_id": "one", "url": b},
                {"url": a + "=w500"},
            ]
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["author_name"], "A")
        self.assertEqual(rows[0]["label"], "DOM")
        self.assertEqual(len(rows[0]["url_variants"]), 3)
        self.assertEqual(merge_photos(rows), rows)
        self.assertEqual(
            len(
                merge_photos(
                    [{"photo_id": "one", "url": a}, {"photo_id": "two", "url": a}]
                )
            ),
            2,
        )

    def test_atomic_export_keeps_previous_file_on_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.json"
            path.write_text("previous")
            with (
                patch("os.replace", side_effect=OSError("disk failure")),
                self.assertRaises(OSError),
            ):
                write_output(path, '{"count": 1}')
            self.assertEqual(path.read_text(), "previous")
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            write_output(path, '{"count": 1}')
            self.assertEqual(json.loads(path.read_text()), {"count": 1})
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_failed_places_counts_distinct_targets(self):
        config, _, _, _ = prepare_options(
            "q", scope="bounds", bounds=Bounds(0, 0, 2, 2), min_depth=0
        )
        store = GoogleStore(None, config, fresh=False)
        try:
            store.set_meta("google_enrichment_mode", "full")
            for kind in ("about", "menu"):
                store.fail_job(store.ensure_job(kind, "one"), "missing")
            r = snapshot(store)
            self.assertEqual(r["enrichment"]["failed_places"], 1)
            self.assertEqual(r["enrichment"]["failed_jobs"], 2)
        finally:
            store.close()


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_cleanup_attempts_all_resources_after_a_disconnect(self):
        calls = []

        class Resource:
            def __init__(self, name, fail=False):
                self.name, self.fail = name, fail

            async def close(self):
                calls.append(self.name)
                if self.fail:
                    raise RuntimeError("private connection details")

        warnings = await close_owned(
            Resource("reader", True), Resource("page", True), Resource("connection")
        )
        self.assertEqual(calls, ["reader", "page", "connection"])
        self.assertEqual(len(warnings), 2)
        self.assertNotIn("private", json.dumps(warnings))

    async def test_cleanup_timeout_still_attempts_later_resources(self):
        calls = []

        class Resource:
            def __init__(self, hang=False):
                self.hang = hang

            async def close(self):
                calls.append(self.hang)
                if self.hang:
                    await asyncio.Event().wait()

        warnings = await close_owned(Resource(True), Resource(), timeout=0.01)
        self.assertEqual(calls, [True, False])
        self.assertEqual(len(warnings), 1)
        self.assertIn("TimeoutError", warnings[0])

    async def test_consent_challenge_sets_durable_cooldown_without_solving_it(self):
        class Page:
            url = "https://consent.google.com/"

        with tempfile.TemporaryDirectory() as tmp:
            rate = RateController(
                Path(tmp) / "rate.sqlite3", 1, clock=lambda: 100, provider="Google Maps"
            )
            reader = GoogleMapsBrowser.__new__(GoogleMapsBrowser)
            reader.page, reader.rate = Page(), rate
            reader.block_status, reader.block_retry_after = None, None
            try:
                with self.assertRaises(GoogleMapsError) as caught:
                    await reader.check_block()
                self.assertEqual(caught.exception.status, 403)
                self.assertGreaterEqual(caught.exception.retry_at, 400)
                self.assertEqual(
                    rate.get("cooldown_until", 0), caught.exception.retry_at
                )
            finally:
                rate.close()

    async def test_unexpected_ui_error_keeps_records_counters_and_pending_tile(self):
        class BrokenReader(FakeReader):
            async def search(self, *args, **kwargs):
                await super().search(*args, **kwargs)
                raise RuntimeError("private-browser-diagnostic")

        bounds = Bounds(0, 0, 2, 2)
        config, _, _, _ = prepare_options(
            "q", scope="bounds", bounds=bounds, min_depth=0
        )
        store = GoogleStore(None, config, fresh=False)
        try:
            r = await collect(
                store,
                BrokenReader([record()]),
                None,
                bounds,
                ActionBudget(1),
                ActionBudget(0),
            )
            self.assertEqual(r["count"], 1)
            self.assertEqual(r["coverage"]["pending_tiles"], 1)
            self.assertEqual(r["coverage"]["discovery_actions_this_run"], 1)
            self.assertEqual(r["coverage"]["discovery_actions_total"], 1)
            self.assertEqual(r["status"], "partial_error")
            self.assertNotIn("private-browser", json.dumps(r))
        finally:
            store.close()

    async def test_saved_cooldown_consumes_no_action_and_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rate.sqlite3"
            rate = RateController(
                path, 1, max_wait=0, clock=lambda: 100, provider="Google Maps"
            )
            until = rate.failed(429, "120", 0)
            rate.close()
            rate = RateController(
                path, 1, max_wait=0, clock=lambda: 101, provider="Google Maps"
            )
            reader = GoogleMapsBrowser.__new__(GoogleMapsBrowser)
            reader.rate = rate
            budget = ActionBudget(1)
            try:
                with self.assertRaises(TransportError) as caught:
                    await reader.act(lambda: asyncio.sleep(0), budget)
                self.assertEqual(caught.exception.retry_at, until)
                self.assertEqual(budget.used, 0)
                self.assertEqual(rate.attempts, 0)
            finally:
                rate.close()


class HealthAPITests(unittest.IsolatedAsyncioTestCase):
    async def test_unreachable_cdp_reports_service_unavailable(self):
        closed = TestServer(web.Application())
        await closed.start_server()
        url = str(closed.make_url("/")).rstrip("/")
        await closed.close()
        client = TestClient(TestServer(create_app(cdp_url=url)))
        await client.start_server()
        try:
            response = await client.get("/healthz")
            self.assertEqual(response.status, 503)
            self.assertEqual((await response.json())["chrome_cdp"], "unreachable")
        finally:
            await client.close()

    async def test_health_requires_valid_chrome_metadata_and_detects_shared_lane(self):
        metadata = {}

        async def version(request):
            return web.json_response(metadata)

        fake = web.Application()
        fake.router.add_get("/json/version", version)
        chrome = TestServer(fake)
        await chrome.start_server()
        cdp = str(chrome.make_url("/")).rstrip("/")
        client = TestClient(TestServer(create_app(cdp_url=cdp)))
        await client.start_server()
        lane = None
        try:
            r = await client.get("/healthz")
            self.assertEqual(r.status, 503)
            metadata.update(
                {
                    "Browser": "Chrome/152",
                    "Protocol-Version": "1.3",
                    "webSocketDebuggerUrl": "ws://127.0.0.1/devtools/browser/test",
                }
            )
            r = await client.get("/healthz")
            self.assertEqual(r.status, 200)
            lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", cdp)
            self.assertTrue(
                (await (await client.get("/healthz")).json())["browser_busy"]
            )
        finally:
            if lane:
                lane.close()
            await client.close()
            await chrome.close()

    async def test_invalid_json_and_serialized_requests(self):
        active, peak = 0, 0

        async def searcher(**kwargs):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            await asyncio.sleep(0.02)
            active -= 1
            return {"count": 0}

        client = TestClient(TestServer(create_app(searcher=searcher)))
        await client.start_server()
        try:
            self.assertEqual(
                (
                    await client.post(
                        "/search",
                        data="invalid",
                        headers={"Content-Type": "application/json"},
                    )
                ).status,
                400,
            )
            responses = await asyncio.gather(
                *[client.post("/search", json={"query": "q"}) for _ in range(3)]
            )
            self.assertEqual([r.status for r in responses], [200] * 3)
            self.assertEqual(peak, 1)
        finally:
            await client.close()
