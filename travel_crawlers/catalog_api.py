"""Local JSON API exposing the common tour query service to downstream agents."""

import json
import sqlite3

from aiohttp import web
from pydantic import ValidationError

from travel_crawlers.catalog import DEFAULT_CATALOG, TourCatalog
from travel_crawlers.domain import (
    CompareRequest,
    QuoteRequest,
    TourFilters,
    schema_document,
)
from travel_crawlers.service import TourQueryService


def response(value, status=200):
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    return web.Response(text=json.dumps(value, ensure_ascii=False, allow_nan=False), content_type="application/json", status=status)


def create_app(path=DEFAULT_CATALOG):
    app = web.Application(client_max_size=1_000_000)

    async def invoke(request):
        operation = request.match_info.get("operation")
        try:
            if operation == "schema":
                return response(schema_document())
            if operation == "tools":
                return response({"schema_version": "1.0", "operations": {
                    "search": {"method": "POST", "path": "/v1/search", "parameters": TourFilters.model_json_schema()},
                    "compare": {"method": "POST", "path": "/v1/compare", "parameters": CompareRequest.model_json_schema()},
                    "quote": {"method": "POST", "path": "/v1/quote", "parameters": QuoteRequest.model_json_schema()},
                    "get_tour": {"method": "GET", "path": "/v1/tours/{tour_id}"},
                    "get_offers": {"method": "GET", "path": "/v1/tours/{tour_id}/offers"},
                    "get_evidence": {"method": "GET", "path": "/v1/evidence/{entity_id}"},
                    "get_source": {"method": "GET", "path": "/v1/sources/{source_id}"}}})
            body = await request.json() if request.method == "POST" else {}
            with TourCatalog(path, readonly=operation != "quote") as catalog:
                service = TourQueryService(catalog)
                if operation in ("health", "stats"):
                    return response(catalog.stats())
                if operation == "search":
                    return response(service.search_tours(TourFilters.model_validate(body)))
                if operation == "compare":
                    comparison = CompareRequest.model_validate(body)
                    return response(service.compare_offers(comparison.offer_ids, comparison.party, include_expired=comparison.include_expired))
                if operation == "quote":
                    quote = QuoteRequest.model_validate(body)
                    return response(await service.request_quote(quote.agency_id, quote))
        except (ValidationError, ValueError, KeyError, json.JSONDecodeError) as exc:
            return response({"error": type(exc).__name__, "message": str(exc)}, 400)
        except (OSError, sqlite3.Error) as exc:
            return response({"error": type(exc).__name__, "message": str(exc)}, 503)
        return response({"error": "not_found"}, 404)

    async def entity(request):
        try:
            with TourCatalog(path, readonly=True) as catalog:
                entity_id = request.match_info["id"]
                kind = request.match_info["kind"]
                if kind == "tours":
                    value = catalog.get_tour(entity_id)
                    if request.path.endswith("/offers"):
                        value = [o.model_dump(mode="json") for o in value.offers] if value else None
                elif kind == "sources":
                    value = catalog.get_source(entity_id)
                else:
                    value = catalog.get_evidence(entity_id, request.query.get("field"))
                return response(value, 404 if value is None else 200)
        except (OSError, sqlite3.Error) as exc:
            return response({"error": type(exc).__name__, "message": str(exc)}, 503)

    app.router.add_get("/v1/{operation:health|stats|schema|tools}", invoke)
    app.router.add_post("/v1/{operation:search|compare|quote}", invoke)
    app.router.add_get("/v1/{kind:tours|evidence|sources}/{id}", entity)
    app.router.add_get("/v1/{kind:tours}/{id}/offers", entity)
    return app
