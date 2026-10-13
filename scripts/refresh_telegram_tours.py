"""Refresh current category offers, then normalize; defer while Maps is busy."""

import fcntl
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from travel_crawlers.registry import get_agency


def main():
    state = ROOT / "var/health/telegram-tours"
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
        tahagasht = subprocess.run([sys.executable, "-m", "travel_crawlers.agencies.tahagasht.tours",
                                    "--refresh", "--no-follow-items", "--workers", "3", "--delay", "0.8"], cwd=ROOT)
        if tahagasht.returncode == 0:
            # Failed categories lose positive evidence on import; their archives remain.
            imported = subprocess.run([sys.executable, "-m", "travel_crawlers.catalog_cli", "import", "tahagasht"], cwd=ROOT)
            results["tahagasht"] = "refreshed" if imported.returncode == 0 else "import_failed"
        else:
            results["tahagasht"] = "source_failed"
        if get_agency("arand").tours_enabled:
            arand = subprocess.run([sys.executable, "-m", "travel_crawlers.agencies.arand.cli", "crawl",
                                    "--max-tours", "150", "--max-requests", "180", "--seconds", "360",
                                    "--delay", "0.8"], cwd=ROOT)
            results["arand"] = "refreshed" if arand.returncode == 0 else "source_failed"
        if get_agency("dalahoo").tours_enabled:
            dalahoo = subprocess.run([sys.executable, "-m", "travel_crawlers.agencies.dalahoo.cli", "crawl",
                                      "--listed-only", "--max-tours", "180", "--max-requests", "200",
                                      "--seconds", "1200", "--delay", "0.8"], cwd=ROOT)
            results["dalahoo"] = "refreshed" if dalahoo.returncode == 0 else "source_failed"
        complete = all(status == "refreshed" for status in results.values())
        print(json.dumps({"status": "refreshed" if complete else "partial_failure", "agencies": results}), flush=True)
        if not complete:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
