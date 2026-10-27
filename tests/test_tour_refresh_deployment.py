"""Deployment refresh keeps agency failures independent and bounded."""

import contextlib
import importlib
import io
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts import refresh_telegram_tours as refresh
from travel_crawlers.agencies.arand import adapter
from travel_crawlers.agencies.eligasht import cli as eligasht_cli
from travel_crawlers.agencies.eligasht.provider import EligashtCrawler


class TourRefreshDeploymentTests(unittest.TestCase):
    def _narvan_seed(self, root, count=2):
        path = Path(root) / 'var/travel-catalog/catalog.sqlite3'
        path.parent.mkdir(parents=True)
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE products(id TEXT,agency_id TEXT,canonical_url TEXT,visibility TEXT)')
            db.executemany('INSERT INTO products VALUES(?,?,?,?)', [
                (str(i), 'narvan', f'https://narvanecotour.com/qualified-tour-{i}/', 'visible')
                for i in range(count)])
        return path

    def test_narvan_refresh_is_bounded_registry_gated_and_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            self._narvan_seed(directory)
            calls=[]
            def run(command, **_kwargs):
                calls.append(command)
                return SimpleNamespace(returncode=1 if 'travel_crawlers.agencies.narvan.cli' in command else 0)
            def agency(slug):
                return SimpleNamespace(tours_enabled=slug=='narvan')
            output=io.StringIO()
            with patch.object(refresh,'ROOT',Path(directory)), \
                 patch.object(refresh,'get_agency',side_effect=agency), \
                 patch.object(refresh.subprocess,'run',side_effect=run), \
                 contextlib.redirect_stdout(output):
                with self.assertRaises(SystemExit):
                    refresh.main()
            self.assertEqual(len(calls),4)  # Tahagasht, import, Narvan, projection
            command=calls[-2]
            self.assertIn('--force-refresh',command)
            self.assertEqual(command.count('--url'),2)
            self.assertEqual(command[command.index('--max-requests')+1],'80')
            self.assertEqual(command[command.index('--seconds')+1],'300')
            self.assertEqual(json.loads(output.getvalue())['agencies'],
                             {'tahagasht':'refreshed','narvan':'source_failed','projection':'refreshed'})

    def test_narvan_missing_or_oversized_cohort_fails_without_partial_collection(self):
        for count in (0,61):
            with self.subTest(count=count),tempfile.TemporaryDirectory() as directory:
                self._narvan_seed(directory,count)
                with self.assertRaisesRegex(ValueError,'narvan_catalog_cohort_out_of_bounds'):
                    refresh.narvan_refresh_urls(Path(directory)/'var/travel-catalog/catalog.sqlite3')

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
                 patch.object(refresh, "get_agency", side_effect=lambda slug: SimpleNamespace(tours_enabled=slug in ('arand','dalahoo'))), \
                 patch.object(refresh.subprocess, "run", side_effect=run), \
                 contextlib.redirect_stdout(output):
                with self.assertRaises(SystemExit) as stopped:
                    refresh.main()
            self.assertEqual(stopped.exception.code, 1)
            self.assertEqual(len(calls), 5)
            self.assertEqual(json.loads(output.getvalue()), {
                "status": "partial_failure", "agencies": {"tahagasht": "refreshed", "arand": "source_failed",
                                                     "dalahoo": "refreshed", "projection": "refreshed"}})
            self.assertEqual(calls[2][-8:], ["--max-tours", "150", "--max-requests", "180",
                                              "--seconds", "360", "--delay", "0.8"])
            self.assertEqual(calls[3][-9:], ["--listed-only", "--max-tours", "180", "--max-requests", "200",
                                              "--seconds", "1200", "--delay", "0.8"])

    def test_disabled_arand_is_not_collected(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(refresh, "ROOT", Path(directory)), \
                 patch.object(refresh, "get_agency", return_value=SimpleNamespace(tours_enabled=False)), \
                 patch.object(refresh.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run, \
                 contextlib.redirect_stdout(io.StringIO()):
                refresh.main()
            self.assertEqual(run.call_count, 3)

    def test_dalahoo_failure_is_independent_and_registry_gated(self):
        with tempfile.TemporaryDirectory() as directory:
            calls = []
            def run(command, **_kwargs):
                calls.append(command)
                return SimpleNamespace(returncode=2 if "travel_crawlers.agencies.dalahoo.cli" in command else 0)
            def agency(slug):
                return SimpleNamespace(tours_enabled=slug == "dalahoo")
            output = io.StringIO()
            with patch.object(refresh, "ROOT", Path(directory)), \
                 patch.object(refresh, "get_agency", side_effect=agency), \
                 patch.object(refresh.subprocess, "run", side_effect=run), \
                 contextlib.redirect_stdout(output):
                with self.assertRaises(SystemExit) as stopped:
                    refresh.main()
            self.assertEqual(stopped.exception.code, 1)
            self.assertEqual(len(calls), 4)
            self.assertEqual(json.loads(output.getvalue()), {
                "status": "partial_failure", "agencies": {"tahagasht": "refreshed", "dalahoo": "source_failed",
                                                              "projection": "refreshed"}})

    def test_alibaba_refresh_is_default_off_and_uses_reviewed_bounds(self):
        with tempfile.TemporaryDirectory() as directory:
            calls=[]
            def agency(slug):
                return SimpleNamespace(tours_enabled=slug=='alibaba')
            with patch.object(refresh,'ROOT',Path(directory)), \
                 patch.object(refresh,'get_agency',side_effect=agency), \
                 patch.object(refresh.subprocess,'run',side_effect=lambda command,**_kwargs:(calls.append(command) or SimpleNamespace(returncode=0))), \
                 contextlib.redirect_stdout(io.StringIO()):
                refresh.main()
            self.assertEqual(len(calls),4)
            command=calls[-2]
            self.assertIn('travel_crawlers.agencies.alibaba.cli',command)
            self.assertEqual(command[command.index('--max-requests')+1],'300')
            self.assertEqual(command[command.index('--seconds')+1],'1200')
            self.assertEqual(command[command.index('--max-total-bytes')+1],str(96*1024*1024))
            self.assertEqual(command[command.index('--delay')+1],'0.9')

    def test_disabled_dalahoo_leaves_tahagasht_and_arand_commands_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            def agency(slug):
                return SimpleNamespace(tours_enabled=slug == "arand")
            with patch.object(refresh, "ROOT", Path(directory)), \
                 patch.object(refresh, "get_agency", side_effect=agency), \
                 patch.object(refresh.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run, \
                 contextlib.redirect_stdout(io.StringIO()):
                refresh.main()
            self.assertEqual(run.call_count, 4)
            self.assertEqual(run.call_args_list[2].args[0][-8:], ["--max-tours", "150", "--max-requests", "180",
                                                               "--seconds", "360", "--delay", "0.8"])

    def test_active_maps_job_defers_all_agencies(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "var/telegram/miniapp.sqlite3"
            path.parent.mkdir(parents=True)
            import sqlite3
            with sqlite3.connect(path) as db:
                db.execute("CREATE TABLE jobs(status TEXT)")
                db.execute("INSERT INTO jobs VALUES('running')")
            output = io.StringIO()
            with patch.object(refresh, "ROOT", Path(directory)), \
                 patch.object(refresh.subprocess, "run") as run, \
                 contextlib.redirect_stdout(output):
                refresh.main()
            run.assert_not_called()
            self.assertEqual(json.loads(output.getvalue()), {"status": "deferred", "reason": "active_maps_search"})

    def test_eligasht_refresh_is_registry_gated_four_shard_and_copy_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            catalog, archive = root / 'release/catalog.sqlite3', root / 'release/eligasht.sqlite3'
            catalog.parent.mkdir(parents=True)
            calls, output = [], io.StringIO()

            class Slot:
                hour = 13

            class Clock:
                @classmethod
                def now(cls, _timezone):
                    return Slot()

            def agency(slug):
                return SimpleNamespace(tours_enabled=slug == 'eligasht')

            def run(command, **_kwargs):
                calls.append(command)
                return SimpleNamespace(returncode=0)

            with patch.object(refresh, 'ROOT', root), \
                 patch.object(refresh, 'get_agency', side_effect=agency), \
                 patch.object(refresh, 'datetime', Clock), \
                 patch.object(refresh.subprocess, 'run', side_effect=run), \
                 contextlib.redirect_stdout(output):
                refresh.main(['--catalog', str(catalog), '--state-dir', str(root / 'state'),
                              '--only-agency', 'eligasht', '--eligasht-archive', str(archive),
                              '--copy-only'])
            self.assertEqual(len(calls), 2)
            command = calls[0]
            self.assertIn('travel_crawlers.agencies.eligasht.cli', command)
            self.assertEqual(command[command.index('--shard') + 1], '2')
            self.assertEqual(command[command.index('--max-requests') + 1], '2400')
            self.assertEqual(command[command.index('--seconds') + 1], '2400')
            self.assertEqual(command[command.index('--db') + 1], str(archive.resolve()))
            self.assertEqual(json.loads(output.getvalue()), {
                'status': 'refreshed', 'agencies': {'eligasht': 'refreshed', 'projection': 'refreshed'}})

    def test_eligasht_exact_scheduler_argv_constructs_cli_and_transport_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            command = refresh.eligasht_refresh_command(root / 'catalog.sqlite3', root / 'archive.sqlite3', hour=17)
            self.assertEqual(command[:4], [refresh.sys.executable, '-m',
                                           'travel_crawlers.agencies.eligasht.cli', 'crawl'])
            args = eligasht_cli.parse_args(command[3:])
            self.assertEqual((args.max_requests, args.seconds, args.shard), (2400, 2400, 2))
            crawler = EligashtCrawler(db=args.db, max_requests=args.max_requests,
                                      seconds=args.seconds, delay=args.delay, shard=args.shard)
            try:
                self.assertEqual((crawler.client.max_requests, crawler.client.seconds), (2400, 2400))
            finally:
                crawler.store and crawler.store.close()

    def test_all_scheduler_commands_keep_their_reviewed_argv_shapes(self):
        """Guard fixed command construction for every independently gated agency."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._narvan_seed(directory)
            calls = []
            def agency(_slug): return SimpleNamespace(tours_enabled=True)
            with patch.object(refresh, 'ROOT', root), \
                 patch.object(refresh, 'get_agency', side_effect=agency), \
                 patch.object(refresh.subprocess, 'run', side_effect=lambda command, **_kwargs: (calls.append(command) or SimpleNamespace(returncode=0))), \
                 contextlib.redirect_stdout(io.StringIO()):
                refresh.main(['--catalog', str(root / 'var/travel-catalog/catalog.sqlite3')])
            modules = {command[2] for command in calls if len(command) > 2 and command[1] == '-m'}
            self.assertTrue({'travel_crawlers.agencies.tahagasht.tours',
                             'travel_crawlers.agencies.arand.cli',
                             'travel_crawlers.agencies.dalahoo.cli',
                             'travel_crawlers.agencies.alibaba.cli',
                             'travel_crawlers.agencies.narvan.cli',
                             'travel_crawlers.agencies.eligasht.cli'}.issubset(modules))
            eligasht = next(command for command in calls if 'travel_crawlers.agencies.eligasht.cli' in command)
            args = eligasht_cli.parse_args(eligasht[3:])
            self.assertEqual((args.max_requests, args.seconds), (2400, 2400))

    def test_eligasht_copy_only_rejects_default_paths_and_disabled_gate_makes_no_request(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(refresh, 'ROOT', root):
                with self.assertRaisesRegex(ValueError, 'copy_only_requires_private'):
                    refresh.main(['--only-agency', 'eligasht', '--copy-only'])

            calls = []
            with patch.object(refresh, 'ROOT', root), \
                 patch.object(refresh, 'get_agency', return_value=SimpleNamespace(tours_enabled=False)), \
                 patch.object(refresh.subprocess, 'run', side_effect=lambda command, **_kwargs: (calls.append(command) or SimpleNamespace(returncode=0))), \
                 contextlib.redirect_stdout(io.StringIO()):
                refresh.main(['--catalog', str(root / 'release/catalog.sqlite3'),
                              '--only-agency', 'eligasht'])
            self.assertEqual(len(calls), 1)  # projection only


if __name__ == "__main__":
    unittest.main()
