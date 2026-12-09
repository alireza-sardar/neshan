import asyncio
import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer

from scripts.serve_portfolio_demo import create_demo_app


class PortfolioDemoTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.client = TestClient(TestServer(create_demo_app(Path(workspace.name))))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)

    async def sign_in(self):
        entry = await self.client.get("/")
        self.assertEqual(entry.status, 200)
        page = await entry.text()
        self.assertIn("همهٔ مکان‌ها، تاریخ‌ها و قیمت‌ها فرضی هستند", page)
        self.assertNotIn("telegram.org/js/", page)
        self.assertIn("connect-src 'self'", entry.headers["Content-Security-Policy"])
        me = await self.client.get("/api/me")
        self.assertEqual(me.status, 200)
        return {"X-CSRF-Token": (await me.json())["csrf"]}

    async def test_maps_sample_search_and_rerank(self):
        headers = await self.sign_in()
        submit = await self.client.post("/api/search", headers=headers,
                                        json={"city": "tehran", "query": "کافه"})
        self.assertEqual(submit.status, 202)
        job_id = (await submit.json())["job_id"]
        for _ in range(100):
            status = await self.client.get(f"/api/jobs/{job_id}")
            job = await status.json()
            if job["status"] == "done":
                break
            await asyncio.sleep(0.03)
        self.assertEqual(job["status"], "done")
        self.assertEqual(len(job["result"]["locations"]), 3)
        nearest = await self.client.get(f"/api/jobs/{job_id}?ranking=nearby")
        self.assertEqual(nearest.status, 200)
        ranked = (await nearest.json())["result"]["locations"]
        self.assertEqual(ranked[0]["id"], "portfolio-cafe-2")
        self.assertTrue(ranked[0]["opening_hours"])
        self.assertTrue(ranked[0]["reviews"])

    async def test_tours_catalog_and_offer_relationships(self):
        headers = await self.sign_in()
        api = "/api/tours/v2"
        search = await self.client.post(api + "/search", json={}, headers=headers)
        self.assertEqual(search.status, 200)
        cards = (await search.json())["results"]
        self.assertEqual({card["agency"]["id"] for card in cards}, {"tahagasht", "dalahoo"})
        places = await self.client.get(api + "/places", params={"q": "دبی"})
        self.assertEqual(places.status, 200)
        self.assertIn("دبی", await places.text())
        filtered = await self.client.post(api + "/search", json={"agency_ids": ["tahagasht"]},
                                          headers=headers)
        package_cards = (await filtered.json())["results"]
        self.assertTrue(package_cards)
        card = package_cards[0]
        detail = await self.client.post(api + "/" + card["tour_id"], json={}, headers=headers)
        self.assertEqual(detail.status, 200)
        offers = (await detail.json())["offers"]
        self.assertEqual({offer["hotel"]["name_fa"] for offer in offers},
                         {"هتل نمونهٔ آفتاب", "هتل نمونهٔ دریا"})
        self.assertEqual(len({offer["date"]["start"] for offer in offers}), 2)
        self.assertEqual(len({offer["price"]["original"]["amount"] for offer in offers}), 2)
        selected = await self.client.post(
            api + "/" + card["tour_id"], headers=headers,
            json={"offer_id": offers[1]["offer_id"]},
        )
        self.assertEqual(selected.status, 200)
        self.assertEqual((await selected.json())["preselected_offer_id"], offers[1]["offer_id"])
        guided = await self.client.post(api + "/dalahoo:portfolio", json={}, headers=headers)
        self.assertEqual(guided.status, 200)
        self.assertIn("بازگشت به تهران", await guided.text())

    async def test_demo_boundary(self):
        self.assertEqual((await self.client.get("/api/me")).status, 401)
        self.assertEqual((await self.client.get("/", headers={"Host": "example.invalid"})).status, 403)
        self.assertEqual((await self.client.post("/api/session", json={})).status, 404)
        self.assertEqual((await self.client.post("/api/tours/example/quote", json={})).status, 404)
