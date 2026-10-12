"""Agency dispatch, archive isolation and migration compatibility checks."""

import contextlib
import importlib
import io
import json
import os
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from travel_crawlers.cli import main
from travel_crawlers.core.browser import validate_cdp_url
from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.models import AgencySpec, CommandSpec
from travel_crawlers.registry import AGENCIES


class TravelCrawlerTests(unittest.TestCase):
    def test_future_agency_routes_its_own_arguments_without_mutating_sys_argv(self):
        calls = []
        module = types.ModuleType("example_agency")
        module.main = lambda argv: calls.append(argv) or 7
        spec = AgencySpec("example", "Example", "https://example.test", {
            "tours": CommandSpec("Collect tours", "example_agency:main", ("collect",)),
        })
        previous_argv = list(sys.argv)
        with patch.dict(sys.modules, {"example_agency": module}), patch.dict(AGENCIES, {"example": spec}):
            self.assertEqual(main(["example", "tours", "--query", "تور استانبول", "--limit", "10"]), 7)
        self.assertEqual(calls, [["collect", "--query", "تور استانبول", "--limit", "10"]])
        self.assertEqual(sys.argv, previous_argv)

    def test_all_registered_commands_offer_help_without_database_work(self):
        with patch("sqlite3.connect", side_effect=AssertionError("Help opened a database")):
            for name, command in AGENCIES["tahagasht"].commands.items():
                with self.subTest(command=name), contextlib.redirect_stdout(io.StringIO()):
                    module, function = command.entrypoint.split(":")
                    self.assertTrue(callable(getattr(importlib.import_module(module), function)))
                    with self.assertRaises(SystemExit) as exc:
                        main(["tahagasht", name, "--help"])
                    self.assertEqual(exc.exception.code, 0)

    def test_listing_and_bad_agency_error_are_explicit(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["list", "--json"]), 0)
        data = json.loads(output.getvalue())
        self.assertEqual(data[0]["slug"], "tahagasht")
        self.assertIn("tours", data[0]["commands"])
        error = io.StringIO()
        with contextlib.redirect_stderr(error), self.assertRaises(SystemExit) as exc:
            main(["unknown", "tours"])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("available: " + ", ".join(sorted(AGENCIES)), error.getvalue())

    def test_hipersia_is_retired_from_shared_and_direct_write_entrypoints(self):
        from travel_crawlers.agencies.hipersia.cli import main as archive_main, normalize_main
        from travel_crawlers.catalog_cli import main as catalog_main
        from travel_crawlers.registry import create_crawler

        self.assertNotIn("hipersia", AGENCIES)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["list", "--json"]), 0)
        self.assertNotIn("hipersia", [row["slug"] for row in json.loads(output.getvalue())])
        with patch("sqlite3.connect", side_effect=AssertionError("Retired command opened database")), \
             patch("aiohttp.ClientSession", side_effect=AssertionError("Retired command started HTTP")):
            with self.assertRaises(ValueError):
                create_crawler("hipersia")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main(["hipersia", "crawl"])
            self.assertEqual(exc.exception.code, 2)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(catalog_main(["import", "hipersia"]), 2)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(archive_main(["crawl"]), 2)
                self.assertEqual(normalize_main([]), 2)

    def test_agency_archives_are_isolated_and_legacy_default_is_preserved(self):
        root = Path(__file__).resolve().parents[1]
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(agency_data_dir("tahagasht"), root / "var/tahagasht")
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {"TRAVEL_CRAWL_DATA_DIR": temporary}):
            self.assertEqual(agency_data_dir("tahagasht"), Path(temporary) / "tahagasht")
            self.assertEqual(agency_data_dir("other"), Path(temporary) / "other")
            self.assertEqual(list(Path(temporary).iterdir()), [])
            with self.assertRaises(ValueError):
                agency_data_dir("../tahagasht")

    def test_status_keeps_running_frontier_and_uses_requested_archive(self):
        from travel_crawlers.agencies.tahagasht.store import Store

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "agency.sqlite3"
            store = Store(path)
            store.db.execute("INSERT INTO frontier(url,status) VALUES('https://www.tahagasht.com/example','running')")
            store.db.commit()
            store.close()
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                main(["tahagasht", "status", "--db", str(path)])
            self.assertEqual(json.loads(output.getvalue())["counts"]["frontier_statuses"], {"running": 1})
            with contextlib.closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT status FROM frontier").fetchone()[0], "running")

    def test_shared_cdp_validation_keeps_attachment_local(self):
        self.assertEqual(validate_cdp_url("http://127.0.0.1:9339/"), "http://127.0.0.1:9339")
        self.assertEqual(validate_cdp_url("http://[::1]:9339"), "http://[::1]:9339")
        for value in ("https://localhost:9339", "http://example.com:9339", "http://localhost", "http://user:secret@localhost:9339"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_cdp_url(value)


if __name__ == "__main__":
    unittest.main()
