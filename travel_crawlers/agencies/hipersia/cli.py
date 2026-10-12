import argparse
import json
import sqlite3
from pathlib import Path

from .config import default_archive
from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(description="Retired Hipersia archive; status and verify remain read-only.")
    sub = parser.add_subparsers(dest="command", required=True)
    crawl = sub.add_parser("crawl", help="Retired: collection is disabled")
    crawl.add_argument("--refresh", action="store_true")
    crawl.add_argument("--seed", action="append", help="Native tour-list URL; defaults to outbound and inbound Iran")
    crawl.add_argument("--max-tours", type=int, default=0)
    crawl.add_argument("--max-seeds", type=int, default=0)
    crawl.add_argument("--workers", type=int, default=2)
    crawl.add_argument("--delay", type=float, default=0.8)
    crawl.add_argument("--max-requests", type=int, default=100, help="All upstream attempts, including robots/retries/redirects")
    crawl.add_argument("--operation-seconds", type=float, default=300, help="Overall collection deadline, including pacing")
    crawl.add_argument("--max-pages", type=int, default=20, help="Admitted pages per native list, at most 20")
    crawl.add_argument("--max-pending-pages", type=int, default=20, help="Pending page frontier per list, at most 20")
    for p in (crawl, sub.add_parser("status", help="Read existing archive status"), sub.add_parser("verify", help="Check archive snapshot checksums")):
        p.add_argument("--db", default=default_archive(), type=Path)
    args = parser.parse_args(argv)
    if args.command == "crawl":
        print(json.dumps({"error": "Hipersia is archived; collection is disabled"}))
        return 2
    try:
        with Store(args.db, readonly=True) as store:
            report = store.status() if args.command == "status" else store.verify()
        code = 0 if report.get("passed", True) else 2
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: Hipersia command failed; check archive path/source scope"}))
        return 2
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return code


def normalize_main(argv=None):
    print(json.dumps({"error": "Hipersia is archived; catalog import is disabled"}))
    return 2
