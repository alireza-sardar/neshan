import asyncio
import hashlib
import hmac
import json
import sqlite3
import tempfile
import time
import unittest
from urllib.parse import urlencode

from aiohttp import ClientSession, web
from aiohttp.test_utils import TestClient, TestServer

from google_maps_search import GoogleStore, prepare_options
from telegram_app import (
    APP_STATE,
    Jobs,
    ReadOnlyCheckpoint,
    city_id,
    crawl_options,
    create_app,
    validate_init_data,
)
from telegram_bot import MENU_TEXT, TelegramAPI

TOKEN = "test-token-not-a-real-bot"


class TelegramTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_menu_payload_and_repeated_calls_have_distinct_urls(self):
        received = []

        async def handler(request):
            received.append((request.query["request_id"], await request.json()))
            return web.json_response({"ok": True, "result": True})

        app = web.Application()
        app.router.add_post("/setChatMenuButton", handler)
        server = TestServer(app)
        await server.start_server()
        try:
            async with ClientSession(trust_env=False) as session:
                api = TelegramAPI(session, TOKEN)
                api.base = str(server.make_url("/"))
                body = {
                    "type": "web_app",
                    "text": MENU_TEXT,
                    "web_app": {"url": "https://example.com"},
                }
                for _ in range(2):
                    self.assertTrue(
                        await api.call("setChatMenuButton", menu_button=body)
                    )
            self.assertNotEqual(received[0][0], received[1][0])
            self.assertEqual(received[0][1]["menu_button"], body)
            self.assertEqual(received[0][1]["menu_button"]["text"], "🔎")
        finally:
            await server.close()


def signed(user=1, **extra):
    data = {
        "auth_date": str(int(time.time())),
        "user": json.dumps({"id": user, "first_name": "آزمایش"}),
        **extra,
    }
    secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(
        secret,
        "\n".join(f"{k}={v}" for k, v in sorted(data.items())).encode(),
        hashlib.sha256,
    ).hexdigest()
    return urlencode(data)


def result():
    return {
        "provider": "google_maps",
        "query": "cafe",
        "locations": [
            {
                "id": "test-place",
                "title": "<script>alert(1)</script>",
                "rating": 4.5,
                "vote_count": 42,
                "latitude": 35.7,
                "longitude": 51.4,
                "map_url": "https://www.google.com/maps",
                "phone": "+98 21 1234",
                "website": "javascript:alert(1)",
                "categories": ["Cafe"],
            }
        ],
        "count": 1,
        "coverage": {"exhaustive": False, "pending_tiles": 2},
        "status": "budget_exhausted",
        "checkpoint": "/private/checkpoint.sqlite3",
    }


class TelegramAuthTests(unittest.TestCase):
    def test_valid_signed_identity(self):
        self.assertEqual(validate_init_data(signed(), TOKEN)["id"], 1)

    def test_tampered_duplicate_and_expired(self):
        for raw in (
            signed().replace("hash=", "hash=00"),
            signed() + "&auth_date=1",
            signed(auth_date="1"),
            signed(auth_date=str(int(time.time() + 500))),
            signed(user=-1),
        ):
            with self.assertRaises(ValueError):
                validate_init_data(raw, TOKEN)

    def test_signature_is_signed_too(self):
        self.assertEqual(
            validate_init_data(signed(signature="public-signature"), TOKEN)["id"], 1
        )

    def test_only_allowed_city_options(self):
        for alias, expected in [
            ("Tehran", "tehran"),
            ("تهران", "tehran"),
            ("Dubai", "dubai"),
            ("دبی", "dubai"),
            ("دبي", "dubai"),
            ("استانبول", "istanbul"),
            ("İstanbul", "istanbul"),
        ]:
            self.assertEqual(city_id(alias), expected)
        self.assertIsNone(city_id("Paris"))
        self.assertIsNone(city_id({"id": "tehran"}))
        for city in ("tehran", "dubai", "istanbul"):
            config, _, mask, bounds = prepare_options(**crawl_options(city, "cafe"))
            self.assertIsNotNone(mask)
            self.assertEqual(config["min_depth"], 1)
            self.assertTrue(bounds.west < bounds.east)


class JobPersistenceTests(unittest.IsolatedAsyncioTestCase):
    async def test_five_lifetime_searches_survive_restart_and_job_removal(self):
        with tempfile.TemporaryDirectory() as temp:
            now = [1000]
            store = Jobs(temp, None, "http://127.0.0.1:9339", clock=lambda: now[0])
            for turn in range(5):
                data, status = store.submit(1, "tehran", "park")
                self.assertEqual(status, 202)
                self.assertEqual(data["remaining_searches"], 4 - turn)
                self.assertEqual(store.submit(1, "dubai", "museum")[1], 409)
                store.update(data["job_id"], status="done")
                now[0] += 601
            data, status = store.submit(1, "istanbul", "station")
            self.assertEqual(status, 403)
            self.assertEqual(data["error"], "search_limit")
            self.assertEqual(data["search_count"], 5)
            store.db.execute("DELETE FROM jobs")
            store.db.commit()
            store.db.close()
            store = Jobs(temp, None, "http://127.0.0.1:9339", clock=lambda: now[0])
            self.assertEqual(store.submit(1, "tehran", "park")[1], 403)
            self.assertEqual(store.submit(2, "tehran", "park")[1], 202)
            self.assertEqual(store.quota(1)["search_count"], 5)
            store.db.close()

    async def test_existing_users_migrated_once_from_saved_history(self):
        from pathlib import Path

        with tempfile.TemporaryDirectory() as temp:
            # Start with the production schema before the lifetime limit existed.
            store = Jobs(temp, None, "http://127.0.0.1:9339")
            store.db.execute("ALTER TABLE users DROP COLUMN search_count")
            store.db.execute("INSERT INTO users VALUES(1,0)")
            for i in range(6):
                store.db.execute(
                    "INSERT INTO jobs VALUES(?,1,'tehran','park','done',0,0,'{}','')",
                    (str(i),),
                )
            store.db.commit()
            store.db.close()
            store = Jobs(temp, None, "http://127.0.0.1:9339")
            self.assertEqual(store.quota(1)["search_count"], 6)
            self.assertEqual(store.submit(1, "tehran", "park")[1], 403)
            store.db.execute("DELETE FROM jobs")
            store.db.commit()
            store.db.close()
            self.assertTrue((Path(temp) / "miniapp.sqlite3").exists())
            store = Jobs(temp, None, "http://127.0.0.1:9339")
            self.assertEqual(store.quota(1)["search_count"], 6)
            store.db.close()

    async def test_stream_can_read_while_crawler_holds_writer_lock(self):
        with tempfile.TemporaryDirectory() as temp:
            jobs = Jobs(temp, None, "http://127.0.0.1:9339")
            submission, _ = jobs.submit(1, "tehran", "cafe")
            ident = submission["job_id"]
            jobs.update(ident, status="running")
            config, *_ = prepare_options(**crawl_options("tehran", "cafe"))
            writer = GoogleStore(jobs.checkpoint(ident), config, fresh=False)
            try:
                writer._upsert(
                    "test-place", result()["locations"][0], {"kind": "search"}
                )
                writer.db.commit()
                view = jobs.view(ident, 1)
                self.assertEqual(view["status"], "running")
                self.assertEqual(view["result"]["count"], 1)
                reader = ReadOnlyCheckpoint(jobs.checkpoint(ident))
                try:
                    with self.assertRaises(sqlite3.OperationalError):
                        reader.db.execute("DELETE FROM locations")
                finally:
                    reader.close()
                self.assertEqual(writer.count_locations(), 1)
            finally:
                writer.close()
                jobs.db.close()

    async def test_atomic_quota_restart_and_expiry(self):
        with tempfile.TemporaryDirectory() as temp:
            now = [1000]
            store = Jobs(temp, None, "http://127.0.0.1:9339", clock=lambda: now[0])
            submitted, status = store.submit(1, "tehran", "cafe")
            self.assertEqual(status, 202)
            ident = submitted["job_id"]
            self.assertEqual(store.submit(1, "tehran", "other")[1], 409)
            store.update(ident, status="done")
            self.assertEqual(store.submit(1, "tehran", "other")[1], 429)
            store.db.close()
            store = Jobs(temp, None, "http://127.0.0.1:9339", clock=lambda: now[0])
            self.assertEqual(store.submit(1, "tehran", "other")[1], 429)
            now[0] = 1601
            self.assertEqual(store.submit(1, "tehran", "other")[1], 202)
            store.db.close()

    async def test_queue_bounded_and_other_users_are_independent(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Jobs(temp, None, "http://127.0.0.1:9339")
            for i in range(1, 5):
                self.assertEqual(store.submit(i, "tehran", "cafe")[1], 202)
            self.assertEqual(store.submit(5, "tehran", "cafe")[1], 503)
            self.assertEqual(store.next_at(5), 0)
            self.assertEqual(store.quota(5)["search_count"], 0)
            store.db.close()

    async def test_timeout_preserves_terminal_partial(self):
        async def hang(**kwargs):
            await asyncio.Event().wait()

        with tempfile.TemporaryDirectory() as temp:
            store = Jobs(temp, hang, "http://127.0.0.1:9339", timeout=0.02)
            data, _ = store.submit(1, "tehran", "cafe")
            await store.run_job(store.get(data["job_id"]))
            self.assertEqual(store.get(data["job_id"])["status"], "partial")
            store.db.close()


class MiniAppHTTPTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.release = asyncio.Event()
        self.entered = asyncio.Event()
        self.calls = []

        async def crawler(**kwargs):
            self.calls.append(kwargs)
            kwargs["progress"](
                {"phase": "discovery", "actions": 3, "locations": 1, "pending_tiles": 2}
            )
            self.entered.set()
            await self.release.wait()
            return result()

        self.app = create_app(
            token=TOKEN, state_dir=self.tmp.name, searcher=crawler, secure_cookies=False
        )
        self.client = TestClient(TestServer(self.app))
        await self.client.start_server()

    async def asyncTearDown(self):
        self.release.set()
        await self.client.close()
        self.tmp.cleanup()

    async def login(self, user=1):
        r = await self.client.post("/api/session", json={"init_data": signed(user)})
        self.assertEqual(r.status, 200)
        self.assertIn("HttpOnly", r.headers["Set-Cookie"])
        r = await self.client.get("/api/me")
        return (await r.json())["csrf"]

    async def submit(self, csrf, **body):
        return await self.client.post(
            "/api/search",
            headers={"X-CSRF-Token": csrf},
            json={"city": "tehran", "query": "cafe", **body},
        )

    async def test_guests_cannot_crawl_or_read_jobs(self):
        r = await self.client.post(
            "/api/search", json={"city": "tehran", "query": "cafe"}
        )
        self.assertEqual(r.status, 401)
        r = await self.client.get("/api/jobs/nonexistent")
        self.assertEqual(r.status, 401)
        r = await self.client.post("/api/session", json={"init_data": signed() + "x"})
        self.assertEqual(r.status, 401)
        self.assertFalse(self.calls)

    async def test_csrf_and_under_construction_do_not_use_quota(self):
        csrf = await self.login()
        self.assertEqual((await self.submit("wrong")).status, 403)
        r = await self.submit(csrf, city="Paris")
        self.assertEqual(r.status, 501)
        self.assertEqual((await r.json())["error"], "under_construction")
        r = await self.submit(csrf, max_requests=100000)
        self.assertEqual(r.status, 400)
        self.assertEqual(self.app[APP_STATE]["jobs"].next_at(1), 0)
        self.assertEqual(self.app[APP_STATE]["jobs"].quota(1)["search_count"], 0)
        self.assertFalse(self.calls)

    async def test_stream_ownership_ranking_demo_download_and_cooldown(self):
        csrf = await self.login()
        r = await self.submit(csrf)
        self.assertEqual(r.status, 202)
        ident = (await r.json())["job_id"]
        await asyncio.wait_for(self.entered.wait(), 2)
        ws = await self.client.ws_connect(f"/api/jobs/{ident}/stream")
        live = await ws.receive_json(timeout=3)
        self.assertEqual(live["progress"]["locations"], 1)
        self.assertEqual((await self.submit(csrf)).status, 409)
        self.release.set()
        final = await ws.receive_json(timeout=5)
        self.assertEqual(final["status"], "done")
        self.assertNotIn("checkpoint", final["result"])
        await ws.close()
        for mode in ("reputation", "visibility", "nearby", "title"):
            r = await self.client.get(f"/api/jobs/{ident}?ranking={mode}")
            self.assertEqual(r.status, 200)
            self.assertEqual((await r.json())["result"]["count"], 1)
        self.assertEqual(
            (await self.client.get(f"/api/jobs/{ident}?ranking=bad")).status, 400
        )
        r = await self.client.get(f"/api/jobs/{ident}/download")
        self.assertEqual(r.status, 403)
        self.assertNotIn("Content-Disposition", r.headers)
        self.assertEqual((await r.json())["error"], "demo_download_disabled")
        r = await self.submit(csrf)
        self.assertEqual(r.status, 429)
        self.assertTrue(0 < int(r.headers["Retry-After"]) <= 600)
        self.assertEqual(len(self.calls), 1)
        await self.login(user=2)
        self.assertEqual((await self.client.get(f"/api/jobs/{ident}")).status, 404)
        self.assertEqual(
            (await self.client.get(f"/api/jobs/{ident}/download")).status, 404
        )
        self.assertEqual(
            (
                await self.submit(
                    (await (await self.client.get("/api/me")).json())["csrf"],
                    city="Dubai",
                )
            ).status,
            202,
        )

    async def test_cross_origin_rejected(self):
        r = await self.client.post(
            "/api/session",
            headers={"Origin": "https://evil.example"},
            json={"init_data": signed()},
        )
        self.assertEqual(r.status, 403)

    async def test_parallel_posts_only_reserve_one_search(self):
        csrf = await self.login()
        responses = await asyncio.gather(*(self.submit(csrf) for _ in range(6)))
        statuses = [r.status for r in responses]
        self.assertEqual(statuses.count(202), 1)
        self.assertEqual(statuses.count(409), 5)
        self.assertEqual(self.app[APP_STATE]["jobs"].quota(1)["search_count"], 1)

    async def test_last_turn_parallel_limit_and_existing_results_remain_readable(self):
        csrf = await self.login()
        jobs = self.app[APP_STATE]["jobs"]
        jobs.db.execute("INSERT INTO users(id,next_at,search_count) VALUES(1,0,4)")
        jobs.db.commit()
        responses = await asyncio.gather(*(self.submit(csrf) for _ in range(6)))
        accepted = [r for r in responses if r.status == 202]
        self.assertEqual(len(accepted), 1)
        data = await accepted[0].json()
        self.assertEqual(data["remaining_searches"], 0)
        ident = data["job_id"]
        self.release.set()
        await asyncio.wait_for(self.entered.wait(), 2)
        for _ in range(100):
            if jobs.get(ident)["status"] == "done":
                break
            await asyncio.sleep(0.01)
        self.assertEqual(jobs.get(ident)["status"], "done")
        denied = await self.submit(csrf)
        self.assertEqual(denied.status, 403)
        self.assertEqual((await denied.json())["error"], "search_limit")
        self.assertNotIn("Retry-After", denied.headers)
        me = await (await self.client.get("/api/me")).json()
        self.assertEqual(me["search_count"], 5)
        self.assertEqual(me["remaining_searches"], 0)
        self.assertEqual((await self.client.get(f"/api/jobs/{ident}")).status, 200)
        self.assertEqual(
            (await self.client.get(f"/api/jobs/{ident}/download")).status, 403
        )

    async def test_private_cache_security_headers_and_static_page(self):
        r = await self.client.get("/")
        text = await r.text()
        self.assertIn("تهران", text)
        self.assertIn("دبی", text)
        self.assertIn("استانبول", text)
        self.assertNotIn(TOKEN, text)
        self.assertIn("script-src", r.headers["Content-Security-Policy"])
        await self.login()
        r = await self.client.get("/api/me")
        self.assertEqual(r.headers["Cache-Control"], "no-store")


if __name__ == "__main__":
    unittest.main()
