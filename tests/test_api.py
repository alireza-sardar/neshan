import asyncio
import unittest

from aiohttp.test_utils import TestClient, TestServer

from neshan_api import create_app


class APITests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.calls = []
        self.active = 0
        self.maximum_active = 0

        async def searcher(**kwargs):
            self.calls.append(kwargs)
            self.active += 1
            self.maximum_active = max(self.active, self.maximum_active)
            await asyncio.sleep(0.01)
            self.active -= 1
            return {"query": kwargs["query"], "count": 1, "locations": []}

        self.client = TestClient(TestServer(create_app(searcher=searcher)))
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()

    async def test_query_defaults_to_iran_and_browser_work_is_serialized(self):
        responses = await asyncio.gather(
            self.client.post("/search", json={"query": "بانک"}),
            self.client.post("/search", json={"query": "کافه"}),
        )
        self.assertEqual([response.status for response in responses], [200, 200])
        self.assertEqual(self.maximum_active, 1)
        self.assertTrue(
            all(
                call["scope"] == "iran" and call["min_depth"] == 4
                for call in self.calls
            )
        )

    async def test_invalid_input_does_not_touch_chrome(self):
        cases = (
            {"query": ""},
            {"query": "bank", "max_requests": True},
            {"query": "bank", "bbox": [1, 2, 3]},
            {"query": "bank", "scope": "bounds"},
            {"query": "bank", "max_depth": 1},
            {"query": "bank", "checkpoint": "/tmp/override"},
        )
        for body in cases:
            response = await self.client.post("/search", json=body)
            self.assertEqual(response.status, 400)
        response = await self.client.post("/search", data="invalid-json")
        self.assertEqual(response.status, 400)
        self.assertEqual(self.calls, [])

    async def test_new_controls_and_partial_rate_limit_response(self):
        response = await self.client.post(
            "/search",
            json={
                "query": "داروخانه",
                "max_requests": 0,
                "enrichment": "full",
                "enrich_requests": 7,
                "max_pages": 1,
                "category": "pharmacy",
            },
        )
        self.assertEqual(response.status, 200)
        self.assertEqual(self.calls[-1]["enrichment"], "full")
        self.assertEqual(self.calls[-1]["enrich_requests"], 7)
        for body in (
            {"query": "a", "enrich_requests": True},
            {"query": "a", "max_pages": 0},
            {"query": "a", "min_depth": 8},
            {"query": "a", "enrichment": "everything"},
            {"query": "a", "category": ["pharmacy"]},
        ):
            self.assertEqual((await self.client.post("/search", json=body)).status, 400)
        import time

        async def failed(**kwargs):
            return {
                "count": 1,
                "locations": [],
                "error": "HTTP 429",
                "error_info": {"http_status": 429, "retry_at": time.time() + 60},
            }

        client = TestClient(TestServer(create_app(searcher=failed)))
        await client.start_server()
        try:
            response = await client.post("/search", json={"query": "داروخانه"})
            self.assertEqual(response.status, 429)
            self.assertGreater(int(response.headers["Retry-After"]), 0)
            self.assertEqual((await response.json())["count"], 1)
        finally:
            await client.close()
