import argparse
import asyncio
import json
import sqlite3
from pathlib import Path

from travel_crawlers.domain import CrawlBudget

from .config import default_archive
from .crawl import CollectionLimits, collect
from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(description="Hipersia public tour archive; routine collection uses anonymous HTTP.")
    sub = parser.add_subparsers(dest="command", required=True)
    crawl = sub.add_parser("crawl", help="Resume public native-list tours; --refresh rechecks successful details")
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
    try:
        if args.command == "crawl":
            budget = CrawlBudget(max_tours=args.max_tours, max_seeds=args.max_seeds, workers=args.workers, delay=args.delay)
            limits = CollectionLimits(max_requests=args.max_requests, operation_seconds=args.operation_seconds,
                max_pages=args.max_pages, max_pending_pages=args.max_pending_pages)
            report = asyncio.run(collect(args.db, budget=budget, seeds=args.seed, refresh=args.refresh, limits=limits))
            code = 0 if report["completeness"] == "complete" else 2
        else:
            with Store(args.db, readonly=True) as store:
                report = store.status() if args.command == "status" else store.verify()
            code = 0 if report.get("passed", True) else 2
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as exc:
        print(json.dumps({"error": f"{type(exc).__name__}: Hipersia command failed; check archive path/source scope"}))
        return 2
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return code


def normalize_main(argv=None):
    from travel_crawlers.catalog_cli import main as catalog_main
    return catalog_main(["import", "hipersia", *(argv or [])])
