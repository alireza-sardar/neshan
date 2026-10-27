"""Refresh current category offers, then normalize; defer while Maps is busy."""

import fcntl
import argparse
import json
import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from travel_crawlers.registry import get_agency
from travel_crawlers.agencies.narvan.scope import tour_url
from travel_crawlers.agencies.eligasht.http import DEFAULT_MAX_REQUESTS, DEFAULT_SECONDS


def narvan_refresh_urls(catalog_path: Path) -> list[str]:
    """Read a bounded, previously reviewed listed cohort; never inventory here."""
    if not catalog_path.is_file():
        raise ValueError('narvan_catalog_seed_missing')
    with sqlite3.connect(catalog_path.resolve().as_uri() + '?mode=ro', uri=True) as db:
        rows = db.execute("SELECT canonical_url FROM products WHERE agency_id='narvan' AND visibility='visible' ORDER BY id").fetchall()
    if not 0 < len(rows) <= 60:
        raise ValueError('narvan_catalog_cohort_out_of_bounds')
    urls = [tour_url(row[0]) for row in rows]
    if any(url is None for url in urls) or len(set(urls)) != len(rows):
        raise ValueError('narvan_catalog_cohort_invalid_url')
    return sorted(urls)


def eligasht_refresh_command(catalog_path: Path, archive: Path | None, *, hour: int) -> list[str]:
    """Return the exact bounded argv passed to the public Eligasht crawler."""
    command = [sys.executable, '-m', 'travel_crawlers.agencies.eligasht.cli', 'crawl',
               '--catalog', str(catalog_path), '--max-requests', str(DEFAULT_MAX_REQUESTS),
               '--seconds', str(DEFAULT_SECONDS), '--delay', '0.9', '--shard', str(hour // 6)]
    if archive:
        command.extend(['--db', str(archive.expanduser().resolve())])
    return command


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog',type=Path,default=Path(os.environ.get('TRAVEL_CATALOG_PATH',ROOT/'var/travel-catalog/catalog.sqlite3')))
    parser.add_argument('--state-dir',type=Path,default=None)
    parser.add_argument('--only-agency', action='append',
                        choices=('tahagasht', 'arand', 'dalahoo', 'alibaba', 'narvan', 'eligasht'))
    parser.add_argument('--eligasht-archive', type=Path)
    parser.add_argument('--copy-only', action='store_true',
                        help='require private Eligasht catalog/archive paths for a rehearsal')
    # Library callers (including the deployment tests) must not inherit the
    # caller's argv; the module entry point passes it explicitly below.
    args=parser.parse_args([] if argv is None else argv)
    catalog_path=args.catalog.expanduser().resolve()
    state = (args.state_dir or catalog_path.parent / "refresh-state").resolve()
    selected = set(args.only_agency or ('tahagasht', 'arand', 'dalahoo', 'alibaba', 'narvan', 'eligasht'))
    if args.copy_only:
        default_catalog = (ROOT / 'var/travel-catalog/catalog.sqlite3').resolve()
        default_archive = (ROOT / 'var/eligasht/archive.sqlite3').resolve()
        archive = args.eligasht_archive.expanduser().resolve() if args.eligasht_archive else None
        if selected != {'eligasht'} or catalog_path == default_catalog or archive in (None, default_archive):
            raise ValueError('copy_only_requires_private_eligasht_catalog_and_archive')
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (state / "refresh.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"status": "deferred", "reason": "refresh_already_running"}))
            return
        path = ROOT / "var/telegram/miniapp.sqlite3"
        if path.exists():
            with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
                busy = db.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('running','queued')").fetchone()[0]
            if busy:
                print(json.dumps({"status": "deferred", "reason": "active_maps_search"}))
                return
        results = {}
        if 'tahagasht' in selected:
            tahagasht = subprocess.run([sys.executable, "-m", "travel_crawlers.agencies.tahagasht.tours",
                                    "--refresh", "--no-follow-items", "--workers", "3", "--delay", "0.8"], cwd=ROOT)
            if tahagasht.returncode == 0:
            # Failed categories lose positive evidence on import; their archives remain.
                imported = subprocess.run([sys.executable, "-m", "travel_crawlers.catalog_cli", "import", "tahagasht", "--catalog", str(catalog_path)], cwd=ROOT)
                results["tahagasht"] = "refreshed" if imported.returncode == 0 else "import_failed"
            else:
                results["tahagasht"] = "source_failed"
        if 'arand' in selected and get_agency("arand").tours_enabled:
            arand = subprocess.run([sys.executable, "-m", "travel_crawlers.agencies.arand.cli", "crawl",
                                    "--catalog", str(catalog_path), "--max-tours", "150",
                                    "--max-requests", "180", "--seconds", "360", "--delay", "0.8"], cwd=ROOT)
            results["arand"] = "refreshed" if arand.returncode == 0 else "source_failed"
        if 'dalahoo' in selected and get_agency("dalahoo").tours_enabled:
            dalahoo = subprocess.run([sys.executable, "-m", "travel_crawlers.agencies.dalahoo.cli", "crawl",
                                      "--catalog", str(catalog_path), "--listed-only", "--max-tours", "180",
                                      "--max-requests", "200", "--seconds", "1200", "--delay", "0.8"], cwd=ROOT)
            results["dalahoo"] = "refreshed" if dalahoo.returncode == 0 else "source_failed"
        if 'alibaba' in selected and get_agency('alibaba').tours_enabled:
            alibaba = subprocess.run([sys.executable,'-m','travel_crawlers.agencies.alibaba.cli','crawl',
                                      '--catalog',str(catalog_path),'--max-requests','300','--seconds','1200',
                                      '--max-total-bytes',str(96*1024*1024),'--delay','0.9'],cwd=ROOT)
            results['alibaba']='refreshed' if alibaba.returncode==0 else 'source_failed'
        if 'narvan' in selected and get_agency("narvan").tours_enabled:
            try:
                urls = narvan_refresh_urls(catalog_path)
                command = [sys.executable, '-m', 'travel_crawlers.agencies.narvan.cli', 'crawl',
                           '--listed-only', '--force-refresh', '--max-tours', '60',
                           '--catalog', str(catalog_path), '--max-requests', '80', '--seconds', '300', '--delay', '0.8']
                for url in urls:
                    command.extend(['--url', url])
                narvan = subprocess.run(command, cwd=ROOT)
                results['narvan'] = 'refreshed' if narvan.returncode == 0 else 'source_failed'
            except (ValueError, sqlite3.Error):
                results['narvan'] = 'source_failed'
        if 'eligasht' in selected and get_agency('eligasht').tours_enabled:
            command = eligasht_refresh_command(catalog_path, args.eligasht_archive,
                                                hour=datetime.now(timezone.utc).hour)
            eligasht = subprocess.run(command, cwd=ROOT)
            results['eligasht'] = 'refreshed' if eligasht.returncode == 0 else 'source_failed'
        # Publish card aggregates and option indexes only after all agency
        # imports finish. During imports the reader uses the correct offer-row
        # fallback; this one bounded rebuild makes the fast snapshot atomic.
        projection = subprocess.run([sys.executable, str(ROOT / 'scripts/rebuild_tour_search.py'),
                                     '--catalog', str(catalog_path)], cwd=ROOT)
        results['projection'] = 'refreshed' if projection.returncode == 0 else 'rebuild_failed'
        complete = all(status == "refreshed" for status in results.values())
        print(json.dumps({"status": "refreshed" if complete else "partial_failure", "agencies": results}), flush=True)
        if not complete:
            raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
