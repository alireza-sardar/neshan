"""Restart the local Mini App only after all current Google searches finish."""

import argparse
import json
import os
import sqlite3
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-wait", type=int, default=2400)
    args = parser.parse_args()
    started = time.monotonic()
    path = ROOT / "var/telegram/miniapp.sqlite3"
    while True:
        connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        try:
            pending = connection.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('running','queued')").fetchone()[0]
        finally:
            connection.close()
        if pending == 0:
            break
        print(json.dumps({"status": "waiting_for_active_search", "active_jobs": pending,
                          "waited_seconds": round(time.monotonic() - started)}), flush=True)
        if time.monotonic() - started >= args.max_wait:
            raise SystemExit("Searches remain active; service was not restarted")
        time.sleep(30)
    subprocess.run(["systemctl", "--user", "restart", "neshan-telegram"], check=True)
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8787/api/meta", timeout=3) as response:
                meta = json.load(response)
            if meta.get("tours_enabled"):
                break
        except (OSError, ValueError):
            pass
        time.sleep(1)
    else:
        raise SystemExit("Service restart did not expose the tours API")
    report = {"deployed": True, "service": "neshan-telegram", "tour_feature_enabled": True,
              "restarted_with_active_jobs": False, "waited_seconds": round(time.monotonic() - started)}
    target = ROOT / "var/health/telegram-tours/deployment.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2))
    os.chmod(target, 0o600)
    print(json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
