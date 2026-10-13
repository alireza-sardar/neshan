"""Behavioral vanilla-JS checks for Mini App boot readiness."""
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BootLoadingTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is required for frontend checks")
    def test_boot_state_gate_and_orchestration(self):
        result = subprocess.run(["node", "tests/boot_loading.test.cjs"], cwd=ROOT,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
