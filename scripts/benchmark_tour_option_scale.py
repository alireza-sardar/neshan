"""Benchmark materialized tour cards and option pages on a read-only large catalog.

The input catalog must already use the current projection. This command never
rebuilds or writes it, never contacts an agency, and fails when either latency
target or the requested evidence-row scale is not met.
"""
import argparse
import asyncio
import json
import resource
import statistics
import sys
import time
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from travel_crawlers.catalog import DEFAULT_CATALOG
from travel_crawlers.core.serialization import utc
from travel_crawlers.search_projection import VERSION
from travel_crawlers.search_v2 import OptionFilters, SearchFilters, UnifiedTours


def distribution(values):
    ordered = sorted(values)
    return {
        "samples": len(ordered),
        "cold_ms": round(values[0], 3),
        "p50_ms": round(statistics.median(ordered), 3),
        "p95_ms": round(ordered[max(0, int(len(ordered) * .95) - 1)], 3),
        "max_ms": round(ordered[-1], 3),
    }


async def measured(call, samples):
    elapsed = []
    value = None
    for _ in range(samples):
        started = time.perf_counter()
        value = await call()
        elapsed.append((time.perf_counter() - started) * 1000)
    return distribution(elapsed), value


async def run(args):
    started_wall = time.perf_counter()
    started_cpu = time.process_time()
    service = UnifiedTours(args.catalog)
    with closing(service._connect()) as db:
        offer_count = db.execute("SELECT COUNT(*) FROM offer_search").fetchone()[0]
        option_count = db.execute("SELECT COUNT(*) FROM offer_search_options").fetchone()[0]
        card_count = db.execute(
            "SELECT COUNT(*) FROM offer_search_cards WHERE scope_type='all'"
        ).fetchone()[0]
        largest = db.execute("""SELECT agency_id,family_id,COUNT(*) n
            FROM offer_search_options GROUP BY agency_id,family_id
            ORDER BY n DESC LIMIT 1""").fetchone()
        if not largest:
            raise RuntimeError("catalog has no option rows")
        representative = db.execute("""SELECT tour_id,result_id FROM offer_search
            WHERE agency_id=? AND family_id=? ORDER BY result_id LIMIT 1""",
            (largest["agency_id"], largest["family_id"])).fetchone()
        stored_version = db.execute(
            "SELECT value FROM catalog_meta WHERE key='search_projection_version'"
        ).fetchone()[0]

    if stored_version != VERSION:
        raise RuntimeError(f"projection {stored_version!r} does not match reader {VERSION!r}")
    if offer_count < args.min_offers:
        raise RuntimeError(f"catalog has {offer_count} offers; need at least {args.min_offers}")
    if largest["n"] < args.min_family_offers:
        raise RuntimeError(
            f"largest family has {largest['n']} option rows; need at least {args.min_family_offers}"
        )

    search_cases = {
        "default": SearchFilters(limit=20),
        "largest_agency": SearchFilters(agency_ids=[largest["agency_id"]], limit=20),
    }
    if args.destination:
        search_cases["destination"] = SearchFilters(destination_ids=[args.destination], limit=20)
    search_results = {}
    for name, filters in search_cases.items():
        timing, response = await measured(lambda f=filters: service.search(f), args.samples)
        timing.update(total=response["total"], payload_bytes=len(json.dumps(
            response, ensure_ascii=False, separators=(",", ":")).encode()))
        search_results[name] = timing

    common = dict(
        offer_id=representative["result_id"], agency_ids=[largest["agency_id"]], limit=20
    )
    option_results = {}
    option_responses = {}
    for name, filters in {
        "date_first": OptionFilters(direction="date_first", **common),
        "hotel_first": OptionFilters(direction="hotel_first", **common),
    }.items():
        timing, response = await measured(
            lambda f=filters: service.options(representative["tour_id"], f), args.samples
        )
        if response is None:
            raise RuntimeError("largest family did not resolve through the options API")
        timing.update(payload_bytes=response["payload_bytes"], total=response["total"])
        option_results[name] = timing
        option_responses[name] = response

    failed = []
    for name, timing in search_results.items():
        if timing["max_ms"] >= args.search_limit_ms:
            failed.append(f"search:{name} max {timing['max_ms']} ms")
    for name, timing in option_results.items():
        if timing["max_ms"] >= args.option_limit_ms:
            failed.append(f"options:{name} max {timing['max_ms']} ms")
    for name, response in option_responses.items():
        if response["payload_bytes"] > 256 * 1024:
            failed.append(f"options:{name} payload {response['payload_bytes']} bytes")

    peak_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result = {
        "observed_at": utc(),
        "catalog": str(args.catalog),
        "projection": stored_version,
        "catalog_counts": {
            "offer_rows": offer_count,
            "option_rows": option_count,
            "cards": card_count,
            "largest_family_option_rows": largest["n"],
            "largest_family_agency": largest["agency_id"],
        },
        "targets_ms": {"search": args.search_limit_ms, "option_page": args.option_limit_ms},
        "search": search_results,
        "options": option_results,
        "process": {
            "wall_seconds": round(time.perf_counter() - started_wall, 3),
            "cpu_seconds": round(time.process_time() - started_cpu, 3),
            "peak_rss_kib": peak_rss,
        },
        "bounds": {"page_size": 20, "response_bytes": 256 * 1024, "sqlite_cache_kib": 4096},
        "limitations": [
            "Single-process read-only local benchmark; this is not a concurrent load test.",
            "A synthetic catalog can test row volume and query shape but not source coverage.",
        ],
        "passed": not failed,
        "failures": failed,
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False))
    if failed:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--samples", type=int, default=20)
    parser.add_argument("--destination")
    parser.add_argument("--min-offers", type=int, default=100_000)
    parser.add_argument("--min-family-offers", type=int, default=36_000)
    parser.add_argument("--search-limit-ms", type=float, default=1000)
    parser.add_argument("--option-limit-ms", type=float, default=300)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 3 <= args.samples <= 1000:
        parser.error("samples must be 3..1000")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
