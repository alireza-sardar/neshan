"""The tunnel health endpoint must remain cheap and unauthenticated."""

import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from telegram_app import create_app


class HealthzTests(unittest.IsolatedAsyncioTestCase):
    async def test_healthz_is_public_and_has_only_a_constant_payload(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = create_app(
                token="test-token",
                state_dir=root / "state",
                catalog_db=root / "catalog.sqlite3",
                secure_cookies=False,
            )
            async with TestClient(TestServer(app)) as client:
                response = await client.get("/healthz")
                self.assertEqual(response.status, 200)
                self.assertEqual(await response.json(), {"ok": True})


if __name__ == "__main__":
    unittest.main()
