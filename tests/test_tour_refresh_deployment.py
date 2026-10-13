"""Deployment refresh keeps agency failures independent and bounded."""

import contextlib
import importlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import refresh_telegram_tours as refresh
from travel_crawlers.agencies.arand import adapter


class TourRefreshDeploymentTests(unittest.TestCase):
    def test_arand_production_gate_preserves_default_and_preview(self):
        try:
            for values, enabled in [({}, False), ({"ARAND_TOURS_PREVIEW": "1"}, True),
                                    ({"ARAND_TOURS_ENABLED": "1"}, True)]:
                with patch.dict(os.environ, values, clear=True):
                    self.assertEqual(importlib.reload(adapter).AGENCY.tours_enabled, enabled)
        finally:
            importlib.reload(adapter)

    def test_arand_failure_does_not_undo_tahagasht_refresh(self):
        with tempfile.TemporaryDirectory() as directory:
            calls = []

            def run(command, **_kwargs):
                calls.append(command)
                return SimpleNamespace(returncode=1 if "travel_crawlers.agencies.arand.cli" in command else 0)

            output = io.StringIO()
            with patch.object(refresh, "ROOT", Path(directory)), \
                 patch.object(refresh, "get_agency", return_value=SimpleNamespace(tours_enabled=True)), \
                 patch.object(refresh.subprocess, "run", side_effect=run), \
                 contextlib.redirect_stdout(output):
                with self.assertRaises(SystemExit) as stopped:
                    refresh.main()
            self.assertEqual(stopped.exception.code, 1)
            self.assertEqual(len(calls), 3)
            self.assertEqual(json.loads(output.getvalue()), {
                "status": "partial_failure", "agencies": {"tahagasht": "refreshed", "arand": "source_failed"}})
            self.assertEqual(calls[2][-8:], ["--max-tours", "150", "--max-requests", "180",
                                              "--seconds", "360", "--delay", "0.8"])

    def test_disabled_arand_is_not_collected(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(refresh, "ROOT", Path(directory)), \
                 patch.object(refresh, "get_agency", return_value=SimpleNamespace(tours_enabled=False)), \
                 patch.object(refresh.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run, \
                 contextlib.redirect_stdout(io.StringIO()):
                refresh.main()
            self.assertEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
