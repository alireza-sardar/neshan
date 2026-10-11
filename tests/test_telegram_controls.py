"""Cancellation cleanup, bounded runtime, and explicitly shared saved searches."""

import asyncio
import json
import tempfile
import unittest

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from google_maps_search import GoogleStore, prepare_options
from telegram_app import APP_STATE, Jobs, crawl_options, create_app
from tests.test_telegram_app import TOKEN, result, signed


class SearchControlTests(unittest.IsolatedAsyncioTestCase):
    async def test_queued_stop_releases_cooldown_preserves_lifetime_turns(self):
        with tempfile.TemporaryDirectory() as temp:
            jobs = Jobs(temp, None, "unused")
            submission, _ = jobs.submit(1, "tehran", "first")
            ident = submission["job_id"]
            with self.assertRaises(web.HTTPNotFound):
                jobs.stop(ident, 2)
            view = jobs.stop(ident, 1)
            self.assertEqual(view["status"], "stopped")
            self.assertEqual(view["search_count"], 1)
            self.assertEqual(jobs.submit(1, "tehran", "second")[1], 202)
            # Repeated Stop on an older terminal job must not erase a new cooldown.
            next_at = jobs.next_at(1)
            jobs.stop(ident, 1)
            self.assertEqual(jobs.next_at(1), next_at)
            jobs.db.close()

    async def test_running_stop_flushes_checkpoint_before_next_job_and_worker_survives(
        self,
    ):
        entered, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()
        calls = []

        async def crawler(**options):
            calls.append(options["query"])
            if options["query"] == "second":
                return result()
            config, *_ = prepare_options(**crawl_options("tehran", options["query"]))
            writer = GoogleStore(options["checkpoint"], config, fresh=False)
            writer._upsert("test-place", result()["locations"][0], {"kind": "search"})
            writer.db.commit()
            options["progress"]({"phase": "discovery", "locations": 1, "actions": 1})
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaning.set()
                await release.wait()
                writer.close()

        with tempfile.TemporaryDirectory() as temp:
            jobs = Jobs(temp, crawler, "unused")
            await jobs.start()
            try:
                ident = jobs.submit(1, "tehran", "first")[0]["job_id"]
                await asyncio.wait_for(entered.wait(), 2)
                self.assertTrue(jobs.stop(ident, 1)["progress"]["stop_requested"])
                await asyncio.wait_for(cleaning.wait(), 2)
                self.assertEqual(jobs.submit(1, "tehran", "second")[1], 409)
                release.set()
                for _ in range(100):
                    if jobs.get(ident)["status"] == "stopped":
                        break
                    await asyncio.sleep(0.01)
                view = jobs.view(ident, 1)
                self.assertEqual(view["status"], "stopped")
                self.assertEqual(view["result"]["count"], 1)
                self.assertEqual(view["result"]["demo_stop_reason"], "user")
                self.assertFalse(view["result"]["coverage"]["exhaustive"])
                self.assertTrue(jobs.result_path(ident).exists())
                submission, status = jobs.submit(1, "tehran", "second")
                self.assertEqual(status, 202)
                for _ in range(100):
                    if jobs.get(submission["job_id"])["status"] == "done":
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual(calls, ["first", "second"])
                self.assertEqual(jobs.quota(1)["search_count"], 2)
                self.assertFalse(jobs.task.done())
            finally:
                release.set()
                await jobs.close()

    async def test_enrichment_heartbeat_does_not_reset_no_new_location_deadline(self):
        cleaned = asyncio.Event()

        async def crawler(**options):
            try:
                while True:
                    options["progress"](
                        {"phase": "enrichment", "locations": 1, "actions": 10}
                    )
                    await asyncio.sleep(0.005)
            finally:
                cleaned.set()

        with tempfile.TemporaryDirectory() as temp:
            jobs = Jobs(temp, crawler, "unused", timeout=1, idle_timeout=0.04)
            ident = jobs.submit(1, "tehran", "test")[0]["job_id"]
            await asyncio.wait_for(jobs.run_job(jobs.get(ident)), 0.5)
            self.assertTrue(cleaned.is_set())
            self.assertEqual(
                json.loads(jobs.get(ident)["progress"])["stop_reason"], "no_new_results"
            )
            self.assertEqual(jobs.submit(1, "tehran", "next")[1], 202)
            jobs.db.close()

    async def test_new_locations_reset_idle_but_not_total_runtime_limit(self):
        async def crawler(**options):
            for i in range(3):
                options["progress"]({"locations": i + 1})
                await asyncio.sleep(0.03)
            return result()

        with tempfile.TemporaryDirectory() as temp:
            jobs = Jobs(temp, crawler, "unused", timeout=1, idle_timeout=0.06)
            ident = jobs.submit(1, "tehran", "test")[0]["job_id"]
            await jobs.run_job(jobs.get(ident))
            self.assertEqual(jobs.get(ident)["status"], "done")
            jobs.db.close()

        async def growing(**options):
            i = 0
            while True:
                i += 1
                options["progress"]({"locations": i})
                await asyncio.sleep(0.005)

        with tempfile.TemporaryDirectory() as temp:
            jobs = Jobs(temp, growing, "unused", timeout=0.04, idle_timeout=0.03)
            ident = jobs.submit(1, "tehran", "test")[0]["job_id"]
            await asyncio.wait_for(jobs.run_job(jobs.get(ident)), 0.5)
            self.assertEqual(
                json.loads(jobs.get(ident)["progress"])["stop_reason"], "time_limit"
            )
            jobs.db.close()

    async def test_saved_search_survives_original_job_removal_and_spends_no_quota(self):
        with tempfile.TemporaryDirectory() as temp:
            jobs = Jobs(temp, None, "unused")
            ident = jobs.submit(1, "tehran", "آژانس مسافرتی")[0]["job_id"]
            jobs.save_result(ident, result())
            jobs.update(ident, status="done")
            jobs.publish_travel_agencies(jobs.get(ident))
            # Arbitrary customer queries must remain private.
            private = jobs.submit(2, "tehran", "personal query")[0]["job_id"]
            jobs.save_result(private, result())
            jobs.update(private, status="done")
            jobs.publish_travel_agencies(jobs.get(private))
            self.assertEqual(len(jobs.saved_searches()), 1)
            jobs.db.execute("DELETE FROM jobs")
            jobs.db.commit()
            jobs.result_path(ident).unlink()
            jobs.db.close()
            jobs = Jobs(temp, None, "unused")
            view = jobs.saved_view("travel-agency-tehran", 3)
            self.assertTrue(view["saved_search"])
            self.assertEqual(view["result"]["count"], 1)
            self.assertEqual(jobs.quota(3)["search_count"], 0)
            encoded = json.dumps(view)
            self.assertNotIn(ident, encoded)
            self.assertNotIn("user_id", encoded)
            self.assertNotIn("/private/", encoded)
            jobs.db.close()


class SearchControlHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def test_stop_auth_ownership_csrf_stream_and_offline_cache(self):
        entered = asyncio.Event()

        async def crawler(**options):
            entered.set()
            await asyncio.Event().wait()

        with tempfile.TemporaryDirectory() as temp:
            app = create_app(
                token=TOKEN, state_dir=temp, searcher=crawler, secure_cookies=False
            )
            client = TestClient(TestServer(app))
            await client.start_server()
            try:
                self.assertEqual((await client.get("/api/saved-searches")).status, 401)
                self.assertEqual(
                    (await client.post("/api/jobs/unknown/stop", json={})).status, 401
                )
                await client.post("/api/session", json={"init_data": signed(1)})
                me = await (await client.get("/api/me")).json()
                headers = {"X-CSRF-Token": me["csrf"]}
                response = await client.post(
                    "/api/search",
                    headers=headers,
                    json={"city": "tehran", "query": "test"},
                )
                ident = (await response.json())["job_id"]
                await asyncio.wait_for(entered.wait(), 2)
                ws = await client.ws_connect(f"/api/jobs/{ident}/stream")
                await ws.receive_json(timeout=2)
                self.assertEqual(
                    (await client.post(f"/api/jobs/{ident}/stop", json={})).status, 403
                )
                await client.post("/api/session", json={"init_data": signed(2)})
                other = await (await client.get("/api/me")).json()
                self.assertEqual(
                    (
                        await client.post(
                            f"/api/jobs/{ident}/stop",
                            headers={"X-CSRF-Token": other["csrf"]},
                            json={},
                        )
                    ).status,
                    404,
                )
                await client.post("/api/session", json={"init_data": signed(1)})
                me = await (await client.get("/api/me")).json()
                response = await client.post(
                    f"/api/jobs/{ident}/stop",
                    headers={"X-CSRF-Token": me["csrf"]},
                    json={},
                )
                self.assertEqual(response.status, 202)
                for _ in range(10):
                    view = await ws.receive_json(timeout=3)
                    if view["status"] == "stopped":
                        break
                self.assertEqual(view["status"], "stopped")
                await ws.close()
                jobs = app[APP_STATE]["jobs"]
                saved_id = jobs.submit(2, "tehran", "آژانس مسافرتی")[0]["job_id"]
                jobs.save_result(saved_id, result())
                jobs.update(saved_id, status="done")
                jobs.publish_travel_agencies(jobs.get(saved_id))
                before = jobs.quota(1)
                for mode in ("reputation", "nearby", "visibility", "title"):
                    response = await client.get(
                        f"/api/saved-searches/travel-agency-tehran?ranking={mode}"
                    )
                    self.assertEqual(response.status, 200)
                    self.assertEqual((await response.json())["result"]["count"], 1)
                self.assertEqual(jobs.quota(1), before)
                self.assertEqual(
                    (await client.get("/api/saved-searches/unknown")).status, 404
                )
                self.assertEqual(
                    (
                        await client.get(
                            "/api/saved-searches/travel-agency-tehran?ranking=bad"
                        )
                    ).status,
                    400,
                )
            finally:
                await client.close()
