"""Contract-shaped public preview fixture and JavaScript behavior checks."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from travel_crawlers.registry import AGENCIES

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "telegram_web/assets/unified-tours-preview.json"
PLACE_COUNTRIES = ROOT / "telegram_web/assets/unified-tours-place-countries.json"


class UnifiedToursPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(FIXTURE.read_text())

    def test_bounded_current_offer_fixture(self):
        rows = self.data["search"]["results"]
        self.assertGreaterEqual(len(rows), 50)
        self.assertLessEqual(len(rows), 60)
        self.assertEqual({r["agency"]["id"] for r in rows}, {"tahagasht", "dalahoo"})
        self.assertEqual(len({r["result_id"] for r in rows}), len(rows))
        self.assertTrue(all(r["freshness"]["listing_checked_at"] for r in rows))
        self.assertTrue(any(r["route"]["origin"]["city"] is None for r in rows if r["agency"]["id"] == "dalahoo"))
        self.assertTrue(any(r["date"]["kind"] == "unknown" for r in rows))
        self.assertTrue(all(r["date"]["kind"] in {"fixed", "window", "on_request", "unknown"} for r in rows))
        self.assertTrue(any(r["availability"]["status"] == "limited" for r in rows))
        self.assertTrue(any(r["hotel"] for r in rows))

    def test_public_contract_keys_and_no_raw_archive(self):
        required = {"result_id", "tour_id", "offer_id", "agency", "title", "image", "trip_kind", "route", "date", "dates", "duration", "transport_modes", "hotel", "hotels", "meal_plan", "meal_plans", "price", "availability", "match", "freshness", "capabilities", "source_url"}
        for row in self.data["search"]["results"]:
            self.assertEqual(set(row), required)
            self.assertTrue({"city", "meeting_point"} <= set(row["route"]["origin"]))
            self.assertTrue({"kind", "per_person_irr", "original", "basis"} <= set(row["price"]))
            self.assertIsInstance(row["price"]["per_person_irr"], (str, type(None)))
        text = FIXTURE.read_text()
        for secret in ("raw_payload", "bundle_json", "source_ids", "authorization", "cookie", "token", "/home/sapo/"):
            self.assertNotIn(secret, text.lower())
        self.assertIn("partial_failure", self.data["states"])
        self.assertTrue(self.data["states"]["relaxed_unknown"]["results"][0]["match"]["unknown"])
        self.assertFalse(self.data["states"]["strict"]["results"][0]["match"]["unknown"])
        self.assertEqual(self.data["states"]["pagination"]["next_cursor"], "20")
        self.assertTrue(all(set(d) <= {"agency", "source_url", "preselected_offer_id", "matching_offer_ids", "itinerary_days", "services", "hotels", "catalog_version", "offers"} for d in self.data["details"].values()))
        self.assertTrue(self.data["states"]["stale_agency"]["stale"])
        self.assertEqual(self.data["states"]["catalog_changed"]["status"], 409)
        self.assertEqual(self.data["states"]["projection_rebuild_needed"]["status"], 503)

    def test_place_country_index_matches_reviewed_gazetteer(self):
        places = json.loads((ROOT / "travel_crawlers/core/search_places.json").read_text())
        expected = {p["id"]: p["country_code"] for p in places if p.get("country_code")}
        self.assertEqual(json.loads(PLACE_COUNTRIES.read_text()), expected)
        self.assertTrue(all(p["id"] in expected for p in places if p.get("country_code")))

    def test_runtime_assets_contain_no_agency_slugs_or_names(self):
        assets = ROOT / "telegram_web/assets"
        scripts = sorted(assets.glob("unified-tours*.js")) + [assets / "tours-gate.js"]
        self.assertTrue(all(path.is_file() for path in scripts))
        forbidden = {name.casefold() for agency in AGENCIES.values()
                     for name in (agency.slug, agency.name_fa) if name}
        for path in scripts:
            source = path.read_text().casefold()
            for name in forbidden:
                with self.subTest(path=path.name, agency=name):
                    self.assertNotIn(name, source)

    def test_miniapp_tour_interactions_are_cached_only(self):
        assets = ROOT / "telegram_web/assets"
        controllers = [assets / "tours.js", assets / "unified-tours.js"]
        adapter = assets / "unified-tours-adapter.js"
        for path in controllers + [adapter]:
            source = path.read_text()
            with self.subTest(path=path.name):
                self.assertNotIn("/quote", source)
                self.assertNotIn("liveQuoteForm", source)
                self.assertNotIn("renderQuoteForm", source)
                self.assertNotIn("requestLegacy", source)
        self.assertNotIn("async quote(", adapter.read_text())
        for path in controllers:
            source = path.read_text()
            with self.subTest(cached_confirmation=path.name):
                self.assertIn("این اطلاعات از آخرین به‌روزرسانی ذخیره شده است", source)
                self.assertIn("سایت آژانس", source)

    @unittest.skipUnless(shutil.which("node"), "Node is needed for vanilla-JS unit checks")
    def test_javascript_formatters_state_and_adapter(self):
        result = subprocess.run(["node", "tests/unified_tours_ui.test.cjs"], cwd=ROOT, text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
