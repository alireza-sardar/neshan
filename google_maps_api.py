"""Loopback HTTP service for the Google Maps CDP connector."""

from __future__ import annotations

import argparse
import asyncio
import ipaddress
import math
import time
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientSession, ClientTimeout, web

from google_maps_regions import list_countries, list_regions, resolve_country
from google_maps_search import prepare_options, search_browser
from neshan_api import _json
from neshan_regions import list_provinces
from neshan_search import Bounds, validate_cdp_url
from neshan_transport import BrowserLane, TransportError


def options(body):
    if not isinstance(body, dict):
        raise TypeError("request must be a JSON object")
    supported = {
        "query",
        "province",
        "country",
        "region",
        "state",
        "scope",
        "bbox",
        "min_depth",
        "max_depth",
        "max_requests",
        "enrich_requests",
        "enrichment",
        "max_pages",
        "max_scrolls",
        "review_pages",
        "photo_pages",
        "max_reviews",
        "max_photos",
        "language",
        "cache_ttl",
        "retry_wait",
        "fresh",
        "retry_limited",
        "discovery_order",
        "ranking",
        "rating_smoothing",
        "rating_prior",
        "relevance_first",
        "origin",
        "distance_scale_km",
        "nearby_distance_weight",
    }
    if set(body) - supported:
        raise ValueError("request contains unsupported fields")
    result = dict(body)
    bbox = result.pop("bbox", None)
    if bbox is not None:
        if (
            not isinstance(bbox, list)
            or len(bbox) != 4
            or any(type(x) not in (int, float) for x in bbox)
        ):
            raise ValueError("bbox must contain [west, south, east, north]")
        result["bounds"] = Bounds(*bbox)
    if "query" not in result:
        raise ValueError("query is required")
    prepare_options(**result)
    for key, default in (("max_requests", 100), ("enrich_requests", 50)):
        if result.get(key, default) > 2000:
            raise ValueError(key + " is limited to 2000 per HTTP request")
    return result


def create_app(
    *,
    cdp_url="http://127.0.0.1:9339",
    state_dir=Path("var/google-crawls"),
    delay_seconds=3,
    searcher=search_browser,
):
    cdp_url = validate_cdp_url(cdp_url)
    app = web.Application(client_max_size=8192)
    lock = asyncio.Lock()

    async def search(request):
        try:
            args = options(await request.json())
        except (ValueError, TypeError):
            return _json(
                {
                    "error": "invalid request; supply a query and valid Google Maps crawl options"
                },
                400,
            )
        try:
            async with lock:
                result = await searcher(
                    **args,
                    cdp_url=cdp_url,
                    state_dir=state_dir,
                    delay_seconds=delay_seconds,
                )
        except (ValueError, RuntimeError) as exc:
            return _json({"error": str(exc)}, 502)
        error = result.get("error_info") or {}
        status = (
            (
                429
                if error.get("http_status") == 429
                else 403
                if error.get("http_status") == 403
                else 502
            )
            if result.get("error")
            else 200
        )
        response = _json(result, status)
        if error.get("retry_at"):
            response.headers["Retry-After"] = str(
                max(0, math.ceil(error["retry_at"] - time.time()))
            )
        return response

    async def index(request):
        return _json(
            {
                "service": "Google Maps browser search",
                "search": "POST /search",
                "example": {"query": "داروخانه", "province": "Tehran"},
                "budget_unit": "controlled UI actions",
                "exhaustive": False,
                "ranking_modes": ["reputation", "visibility", "nearby", "title"],
                "ranking_default": "reputation",
                "nearby_origin_order": ["latitude", "longitude"],
                "ranking_scores_are_google_scores": False,
            }
        )

    async def provinces(request):
        if "country" in request.query:
            try:
                return _json(
                    {
                        "country": resolve_country(request.query["country"]),
                        "provinces": list_regions(
                            request.query["country"], request.query.get("kind", "main")
                        ),
                    }
                )
            except ValueError as exc:
                return _json({"error": str(exc)}, 400)
        return _json({"provinces": list_provinces()})

    async def countries(request):
        return _json({"countries": list_countries()})

    async def regions(request):
        try:
            country = request.query.get("country", "Iran")
            return _json(
                {
                    "country": resolve_country(country),
                    "regions": list_regions(country, request.query.get("kind", "main")),
                }
            )
        except ValueError as exc:
            return _json({"error": str(exc)}, 400)

    async def health(request):
        try:
            async with (
                ClientSession(
                    timeout=ClientTimeout(total=3), trust_env=False
                ) as session,
                session.get(cdp_url + "/json/version") as response,
            ):
                metadata = await response.json() if response.status == 200 else {}
                websocket = urlsplit(metadata.get("webSocketDebuggerUrl", ""))
                reachable = bool(
                    isinstance(metadata.get("Browser"), str)
                    and metadata["Browser"].startswith(("Chrome/", "HeadlessChrome/"))
                    and metadata.get("Protocol-Version")
                    and websocket.scheme in ("ws", "wss")
                    and websocket.path.startswith("/devtools/browser/")
                )
        except (
            ClientError,
            OSError,
            ValueError,
            TypeError,
            AttributeError,
            asyncio.TimeoutError,
        ):
            reachable = False
        busy = lock.locked()
        if not busy:
            try:
                lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", cdp_url)
            except TransportError:
                busy = True
            else:
                lane.close()
        return _json(
            {
                "chrome_cdp": "reachable" if reachable else "unreachable",
                "browser_busy": busy,
                "checks": "Chrome CDP metadata and shared browser lane; Google Maps access is tested by a crawl",
            },
            200 if reachable else 503,
        )

    app.router.add_get("/", index)
    app.router.add_get("/provinces", provinces)
    app.router.add_get("/countries", countries)
    app.router.add_get("/regions", regions)
    app.router.add_get("/healthz", health)
    app.router.add_post("/search", search)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cdp-url", default="http://127.0.0.1:9339")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8791)
    parser.add_argument("--state-dir", type=Path, default=Path("var/google-crawls"))
    parser.add_argument("--delay", type=float, default=3)
    args = parser.parse_args()
    try:
        if not ipaddress.ip_address(args.host).is_loopback:
            parser.error("the service must bind to a loopback IP address")
        validate_cdp_url(args.cdp_url)
        if not 1 <= args.delay <= 60:
            parser.error("delay must be between 1 and 60 seconds")
    except ValueError as exc:
        parser.error(str(exc))
    web.run_app(
        create_app(
            cdp_url=args.cdp_url, state_dir=args.state_dir, delay_seconds=args.delay
        ),
        host=args.host,
        port=args.port,
    )


if __name__ == "__main__":
    main()
