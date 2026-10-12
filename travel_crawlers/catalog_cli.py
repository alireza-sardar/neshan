"""Shared catalog commands for downstream agents; all responses are structured JSON."""

import argparse
import asyncio
import json
import sqlite3
import sys
from pathlib import Path

from pydantic import ValidationError

from travel_crawlers.catalog import DEFAULT_CATALOG, TourCatalog
from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.serialization import write_private
from travel_crawlers.domain import (
    CrawlBudget,
    CrawlScope,
    Party,
    QuoteRequest,
    TourFilters,
    schema_document,
)
from travel_crawlers.registry import create_crawler
from travel_crawlers.service import TourQueryService


def emit(value, stream=sys.stdout):
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    print(json.dumps(value, ensure_ascii=False, allow_nan=False), file=stream, flush=True)


async def _import(agency, args):
    options = {"cdp_url": args.cdp_url}
    if args.archive_db:
        options["archive_db"] = args.archive_db
    crawler = create_crawler(agency, **options)
    scope = CrawlScope(archive_only=not args.refresh)
    budget = CrawlBudget(max_tours=args.max_tours, max_seeds=args.max_seeds, workers=args.workers, delay=args.delay)
    final = None
    try:
        with TourCatalog(args.catalog or DEFAULT_CATALOG) as catalog:
            async for event in crawler.crawl(catalog, scope, budget, force=args.force):
                if event.kind in ("started", "failed", "finished") or event.discovered % 25 == 0:
                    emit(event, sys.stderr)
                if event.kind == "finished":
                    final = event
            if final:
                summary = {"run": final.model_dump(mode="json"), "catalog": catalog.stats()}
                write_private(catalog.path.parent / f"{agency}-import-report.json", summary)
                emit(summary)
    finally:
        close = getattr(crawler, "aclose", None)
        if close:
            await close()
    return 2 if final and final.failed else 0


def import_agency(agency, args):
    return asyncio.run(_import(agency, args))


def add_import_args(parser):
    parser.add_argument("agency")
    parser.add_argument("--archive-db", type=Path)
    parser.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL, type=validate_cdp_url)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--max-tours", type=int, default=0)
    parser.add_argument("--max-seeds", type=int, default=0)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--delay", type=float, default=0.8)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    add_import_args(sub.add_parser("import", help="Normalize/resume an agency archive; --refresh first crawls via CDP"))
    search = sub.add_parser("search", help="Find tours across registered agencies")
    search.add_argument("query", nargs="?")
    search.add_argument("--agency", dest="agency_id")
    search.add_argument("--origin")
    search.add_argument("--destination")
    search.add_argument("--nights", type=int)
    search.add_argument("--start-date")
    search.add_argument("--hotel-stars-min", type=float)
    search.add_argument("--meal-plan")
    search.add_argument("--transport-mode")
    search.add_argument("--include-excluded", action="store_true")
    search.add_argument("--include-expired", action="store_true")
    search.add_argument("--limit", type=int, default=25)
    search.add_argument("--offset", type=int, default=0)
    for name in ("get", "offers", "versions"):
        sub.add_parser(name).add_argument("tour_id")
    evidence = sub.add_parser("evidence")
    evidence.add_argument("entity_id")
    evidence.add_argument("--field", dest="field_path")
    sub.add_parser("source").add_argument("source_id")
    compare = sub.add_parser("compare")
    compare.add_argument("offer_ids", nargs="+")
    compare.add_argument("--party", type=Path, required=True, help="JSON file with exact travelers, ages and room occupancy")
    compare.add_argument("--include-expired", action="store_true")
    quote = sub.add_parser("quote")
    quote.add_argument("agency")
    quote.add_argument("--request", type=Path, required=True)
    export = sub.add_parser("export")
    export.add_argument("--output", type=Path, required=True)
    schema = sub.add_parser("schema")
    schema.add_argument("--output", type=Path)
    sub.add_parser("stats")
    verify = sub.add_parser("verify")
    verify.add_argument("--output", type=Path)
    report = sub.add_parser("report")
    report.add_argument("--output", type=Path)
    serve = sub.add_parser("serve", help="Serve local agent endpoints; defaults to loopback")
    serve.add_argument("--host", choices=("127.0.0.1", "localhost", "::1"), default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8805)
    for child in sub.choices.values():
        if not any(a.dest == "catalog" for a in child._actions):
            child.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    args = parser.parse_args(argv)
    try:
        if args.command == "schema":
            document = schema_document()
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                write_private(args.output, document)
            else:
                emit(document)
            return 0
        if args.command == "import":
            return import_agency(args.agency, args)
        if args.command == "serve":
            from aiohttp import web

            from travel_crawlers.catalog_api import create_app
            web.run_app(create_app(args.catalog), host=args.host, port=args.port)
            return 0
        readonly = args.command != "quote"
        with TourCatalog(args.catalog, readonly=readonly) as catalog:
            service = TourQueryService(catalog)
            if args.command == "search":
                fields = {k: v for k, v in vars(args).items() if k in TourFilters.model_fields}
                emit(service.search_tours(TourFilters.model_validate(fields)))
            elif args.command == "get":
                emit(service.get_tour(args.tour_id))
            elif args.command == "offers":
                emit([o.model_dump(mode="json") for o in service.get_offers(args.tour_id)])
            elif args.command == "versions":
                emit(catalog.versions(args.tour_id))
            elif args.command == "evidence":
                emit(service.get_evidence(args.entity_id, args.field_path))
            elif args.command == "source":
                emit(catalog.get_source(args.source_id))
            elif args.command == "compare":
                emit(service.compare_offers(args.offer_ids, Party.model_validate_json(args.party.read_text()), include_expired=args.include_expired))
            elif args.command == "quote":
                emit(asyncio.run(service.request_quote(args.agency, QuoteRequest.model_validate_json(args.request.read_text()))))
            elif args.command == "export":
                catalog.export(args.output)
                emit({"output": str(args.output), "format": "jsonl", "tour_count": catalog.db.execute("SELECT COUNT(*) FROM products").fetchone()[0]})
            elif args.command == "stats":
                emit(catalog.stats())
            elif args.command in ("verify", "report"):
                from travel_crawlers.catalog_verify import (
                    quality_report,
                    verify_catalog,
                )
                result = verify_catalog(catalog) if args.command == "verify" else quality_report(catalog)
                if args.output:
                    args.output.parent.mkdir(parents=True, exist_ok=True)
                    write_private(args.output, result)
                emit(result)
                if args.command == "verify" and not result["passed"]:
                    return 2
        return 0
    except (ValidationError, ValueError, OSError, sqlite3.Error) as exc:
        emit({"error": type(exc).__name__, "message": str(exc)}, sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
