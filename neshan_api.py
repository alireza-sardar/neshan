"""Loopback HTTP interface for resumable Neshan searches."""

from __future__ import annotations

import argparse
import asyncio
import ipaddress
import json
import math
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from aiohttp import ClientSession, ClientTimeout, web

from neshan_search import MAP_URL, Bounds, SearchError, search_browser, validate_cdp_url

SearchCallable = Callable[..., Awaitable[dict[str, Any]]]


def _options(body: Any) -> dict[str, Any]:
    if not isinstance(body, dict):
        raise ValueError("request must be a JSON object")
    unknown = set(body) - {
        "query",
        "scope",
        "province",
        "bbox",
        "max_requests",
        "max_depth",
        "min_depth",
        "fresh",
        "category",
        "enrichment",
        "enrich_requests",
        "max_pages",
        "cache_ttl",
        "max_retries",
        "retry_wait",
    }
    if unknown:
        raise ValueError("request contains unsupported fields")
    query = body.get("query")
    if not isinstance(query, str) or not query.strip() or len(query) > 500:
        raise ValueError("query must contain between 1 and 500 characters")
    scope = body.get("scope", "iran")
    if scope not in ("iran", "map", "bounds"):
        raise ValueError("scope must be iran, map, or bounds")
    bbox = body.get("bbox")
    bounds = None
    if bbox is not None:
        if (
            not isinstance(bbox, list)
            or len(bbox) != 4
            or any(type(value) not in (int, float) for value in bbox)
        ):
            raise ValueError("bbox must contain [west, south, east, north]")
        bounds = Bounds(*bbox)
    if scope == "bounds" and bounds is None:
        raise ValueError("bounds scope requires bbox")
    province = body.get("province")
    if province is not None:
        from neshan_regions import province_area

        mask, bounds = province_area(province, scope, bounds)
        province = mask.region["slug"]
    options = {
        "query": query.strip(),
        "scope": scope,
        "bounds": bounds,
        "province": province,
    }
    for field, default, low, high in (
        ("max_requests", 100, 0, 2000),
        ("max_depth", 8, 0, 12),
        ("enrich_requests", 50, 0, 2000),
        ("max_pages", 2, 1, 20),
        ("max_retries", 2, 0, 5),
    ):
        value = body.get(field, default)
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{field} must be an integer between {low} and {high}")
        options[field] = value
    min_depth = body.get("min_depth")
    if min_depth is None:
        min_depth = 3 if province else 4 if scope == "iran" else 0
    if type(min_depth) is not int or not 0 <= min_depth <= min(7, options["max_depth"]):
        raise ValueError("min_depth must be between 0 and min(7, max_depth)")
    options["min_depth"] = min_depth
    fresh = body.get("fresh", False)
    if type(fresh) is not bool:
        raise ValueError("fresh must be a boolean")
    options["fresh"] = fresh
    import re

    category = body.get("category", "auto")
    if category == "off":
        category = None
    if category is not None and (
        not isinstance(category, str)
        or not re.fullmatch(r"[a-z][a-z0-9_]{0,79}", category)
    ):
        raise ValueError("category must be auto, a category slug, off, or null")
    options["category"] = category
    enrichment = body.get("enrichment", "details")
    if enrichment not in ("none", "details", "full"):
        raise ValueError("enrichment must be none, details, or full")
    options["enrichment"] = enrichment
    for field, default, low, high in (
        ("cache_ttl", 86400, 60, 2592000),
        ("retry_wait", 90, 0, 3600),
    ):
        value = body.get(field, default)
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not low <= value <= high
        ):
            raise ValueError(
                f"{field} must be a finite number between {low} and {high}"
            )
        options[field] = value
    return options


def _json(value: dict[str, Any], status: int = 200) -> web.Response:
    return web.json_response(
        value, status=status, dumps=lambda x: json.dumps(x, ensure_ascii=False)
    )


def create_app(
    *,
    cdp_url: str = "http://127.0.0.1:9339",
    map_url: str = MAP_URL,
    state_dir: Path = Path("var/crawls"),
    delay_seconds: float = 3.0,
    searcher: SearchCallable = search_browser,
) -> web.Application:
    cdp_url = validate_cdp_url(cdp_url)
    app = web.Application(client_max_size=8192)
    browser_lane = asyncio.Lock()

    async def search(request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except (ValueError, TypeError):
            return _json({"error": "request must contain valid JSON"}, 400)
        try:
            options = _options(body)
        except (ValueError, TypeError) as exc:
            return _json({"error": str(exc)}, 400)
        try:
            async with browser_lane:
                result = await searcher(
                    **options,
                    cdp_url=cdp_url,
                    map_url=map_url,
                    state_dir=state_dir,
                    delay_seconds=delay_seconds,
                )
        except (SearchError, ValueError) as exc:
            return _json({"error": str(exc)}, 502)
        if result.get("error"):
            info = result.get("error_info") or {}
            response = _json(result, 429 if info.get("http_status") == 429 else 502)
            if info.get("retry_at"):
                response.headers["Retry-After"] = str(
                    max(0, math.ceil(info["retry_at"] - time.time()))
                )
            return response
        return _json(result)

    async def health(request: web.Request) -> web.Response:
        try:
            async with ClientSession(
                timeout=ClientTimeout(total=3), trust_env=False
            ) as session:
                async with session.get(cdp_url + "/json/version") as response:
                    reachable = response.status == 200
        except Exception:
            reachable = False
        return _json(
            {
                "chrome_cdp": "reachable" if reachable else "unreachable",
                "browser_busy": browser_lane.locked(),
            },
            200 if reachable else 503,
        )

    async def index(request: web.Request) -> web.Response:
        return _json(
            {
                "service": "Neshan browser search",
                "search": "POST /search",
                "example": {"query": "داروخانه"},
                "default_scope": "iran",
                "resume": "Repeat the same query to continue its checkpoint.",
            }
        )

    async def provinces(request: web.Request) -> web.Response:
        from neshan_regions import list_provinces

        return _json({"provinces": list_provinces()})

    app.router.add_get("/provinces", provinces)
    app.router.add_get("/", index)
    app.router.add_get("/healthz", health)
    app.router.add_post("/search", search)
    return app


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Serve Neshan search on a local HTTP port"
    )
    parser.add_argument("--cdp-url", default="http://127.0.0.1:9339")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--map-url", default=MAP_URL)
    parser.add_argument("--state-dir", type=Path, default=Path("var/crawls"))
    parser.add_argument("--delay", type=float, default=3.0)
    args = parser.parse_args()
    try:
        if not ipaddress.ip_address(args.host).is_loopback:
            parser.error("the HTTP service must bind to a loopback address")
    except ValueError:
        parser.error("host must be a loopback IP address")
    if not 1 <= args.port <= 65535 or not 0 <= args.delay <= 60:
        parser.error("invalid port or request delay")
    app = create_app(
        cdp_url=args.cdp_url,
        map_url=args.map_url,
        state_dir=args.state_dir,
        delay_seconds=args.delay,
    )
    web.run_app(app, host=args.host, port=args.port, access_log=None)


if __name__ == "__main__":
    main()
