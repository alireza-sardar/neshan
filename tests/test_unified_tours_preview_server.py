"""The loopback preview session must stay isolated from production auth."""
import asyncio
import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from scripts.serve_unified_tours_preview import create_preview_app


class PreviewServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_disposable_session_and_guardrails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            app = create_preview_app(root / "catalog.sqlite3", root / "archive.sqlite3", root / "state")
            client = TestClient(TestServer(app, host="127.0.0.1"))
            await client.start_server()
            try:
                unauth = await client.get("/api/me")
                self.assertEqual(unauth.status, 401)
                entry = await client.get("/")
                self.assertEqual(entry.status, 200)
                self.assertIn("mini_session", client.session.cookie_jar.filter_cookies(client.make_url("/")))
                me = await client.get("/api/me")
                self.assertEqual(me.status, 200)
                body = await me.json()
                self.assertTrue(body["csrf"])
                self.assertTrue(body["features"]["tours_v2_enabled"])
                denied = await client.post("/api/tours/v2/search", json={})
                self.assertEqual(denied.status, 403)
                map_denied = await client.post("/api/search", json={})
                self.assertEqual(map_denied.status, 403)
            finally:
                await client.close()

    async def test_disabled_preview_reports_flag_off(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            app = create_preview_app(root / "catalog.sqlite3", root / "archive.sqlite3", root / "state", v2_enabled=False)
            client = TestClient(TestServer(app, host="127.0.0.1"))
            await client.start_server()
            try:
                await client.get("/")
                me = await client.get("/api/me")
                self.assertFalse((await me.json())["features"]["tours_v2_enabled"])
            finally:
                await client.close()


if __name__ == "__main__":
    unittest.main()
