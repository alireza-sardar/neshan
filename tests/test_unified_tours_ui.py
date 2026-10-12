"""Contract-shaped public preview fixture and JavaScript behavior checks."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "telegram_web/assets/unified-tours-preview.json"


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
        self.assertTrue(any(r["date"]["kind"] == "on_request" for r in rows))
        self.assertTrue(any(r["availability"]["status"] == "limited" for r in rows))
        self.assertTrue(any(r["hotel"] for r in rows))

    def test_public_contract_keys_and_no_raw_archive(self):
        required = {"result_id", "tour_id", "offer_id", "agency", "title", "image", "trip_kind", "route", "date", "duration", "transport_modes", "hotel", "meal_plan", "price", "availability", "match", "freshness", "capabilities", "source_url"}
        for row in self.data["search"]["results"]:
            self.assertEqual(set(row), required)
            self.assertEqual(set(row["route"]["origin"]), {"city", "meeting_point"})
            self.assertEqual(set(row["price"]), {"kind", "per_person_irr", "original", "basis"})
        text = FIXTURE.read_text()
        for secret in ("raw_payload", "bundle_json", "source_ids", "authorization", "cookie", "token", "/home/sapo/"):
            self.assertNotIn(secret, text.lower())
        self.assertIn("partial_failure", self.data["states"])
        self.assertTrue(self.data["states"]["relaxed_unknown"]["results"][0]["match"]["unknown"])
        self.assertFalse(self.data["states"]["strict"]["results"][0]["match"]["unknown"])
        self.assertEqual(self.data["states"]["pagination"]["next_cursor"], "20")
        self.assertTrue(self.data["states"]["stale_agency"]["stale"])
        self.assertEqual(self.data["states"]["catalog_changed"]["status"], 409)

    @unittest.skipUnless(shutil.which("node"), "Node is needed for vanilla-JS unit checks")
    def test_javascript_formatters_state_and_adapter(self):
        result = subprocess.run(["node", "tests/unified_tours_ui.test.cjs"], cwd=ROOT, text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
