"""Refresh current category offers, then normalize; defer while Maps is busy."""

import fcntl
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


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
        subprocess.run([sys.executable, "-m", "travel_crawlers.agencies.tahagasht.tours",
                        "--refresh", "--no-follow-items", "--workers", "3", "--delay", "0.8"], cwd=ROOT, check=True)
        # Failed categories lose positive evidence on import; their archives remain.
        subprocess.run([sys.executable, "-m", "travel_crawlers.catalog_cli", "import", "tahagasht"], cwd=ROOT, check=True)
        print(json.dumps({"status": "refreshed"}))


if __name__ == "__main__":
    main()
