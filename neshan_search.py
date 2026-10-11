"""Browser-owned search of Neshan Maps' observed web search endpoint.

The endpoint and envelope are private web-app details. The browser keeps its
own session state; this module never exports cookies or authorization headers.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import ipaddress
import json
import math
import sys
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlsplit

MAP_URL = "https://neshan.org/maps#c35.718-51.538-10z-0p"
SEARCH_PATH = "/maps/pwa-api/neshan-search"
RESULT_CAP = 30  # Observed for both limit=30 and limit=100.


class SearchError(RuntimeError):
    """A bounded error that does not include browser credentials or raw URLs."""

    def __init__(self, message, *, info=None):
        super().__init__(message)
        self.info = info


@dataclass(frozen=True)
class Bounds:
    west: float
    south: float
    east: float
    north: float

    def __post_init__(self) -> None:
        values = (self.west, self.south, self.east, self.north)
        if not all(math.isfinite(value) for value in values):
            raise ValueError("bounds must contain finite coordinates")
        if not (-180 <= self.west < self.east <= 180):
            raise ValueError("bounds must have -180 <= west < east <= 180")
        if not (-90 <= self.south < self.north <= 90):
            raise ValueError("bounds must have -90 <= south < north <= 90")

    @classmethod
    def from_web_boundary(cls, value: Any) -> Bounds:
        try:
            sw = value["south_west"]
            ne = value["north_east"]
            return cls(float(sw["x"]), float(sw["y"]), float(ne["x"]), float(ne["y"]))
        except (KeyError, TypeError, ValueError) as exc:
            raise SearchError(
                "the web search did not provide a valid map boundary"
            ) from exc

    def as_web_boundary(self) -> dict[str, dict[str, float]]:
        return {
            "south_west": {"x": self.west, "y": self.south},
            "south_east": {"x": self.east, "y": self.south},
            "north_east": {"x": self.east, "y": self.north},
            "north_west": {"x": self.west, "y": self.north},
        }

    def contains(self, longitude: float, latitude: float) -> bool:
        return (
            self.west <= longitude <= self.east and self.south <= latitude <= self.north
        )

    def quarters(self) -> tuple[Bounds, Bounds, Bounds, Bounds]:
        mid_x = (self.west + self.east) / 2
        mid_y = (self.south + self.north) / 2
        return (
            Bounds(self.west, self.south, mid_x, mid_y),
            Bounds(mid_x, self.south, self.east, mid_y),
            Bounds(self.west, mid_y, mid_x, self.north),
            Bounds(mid_x, mid_y, self.east, self.north),
        )


class CountryMask:
    """Approximate Iran boundary from Natural Earth's public-domain 1:50m data."""

    def __init__(self, *, geometry=None) -> None:
        if geometry is None:
            data = json.loads(files("neshan_data").joinpath("iran.geojson").read_text())
            geometry = data["geometry"]
        self.polygons = (
            geometry["coordinates"]
            if geometry["type"] == "MultiPolygon"
            else [geometry["coordinates"]]
        )
        coordinates = [
            point for polygon in self.polygons for ring in polygon for point in ring
        ]
        self.bounds = Bounds(
            min(x[0] for x in coordinates),
            min(x[1] for x in coordinates),
            max(x[0] for x in coordinates),
            max(x[1] for x in coordinates),
        )

    @staticmethod
    def _in_ring(x: float, y: float, ring: list[list[float]]) -> bool:
        inside = False
        for a, b in zip(ring, ring[1:]):
            # Include points exactly on an edge.
            cross = (x - a[0]) * (b[1] - a[1]) - (y - a[1]) * (b[0] - a[0])
            if (
                abs(cross) < 1e-10
                and min(a[0], b[0]) <= x <= max(a[0], b[0])
                and min(a[1], b[1]) <= y <= max(a[1], b[1])
            ):
                return True
            if (a[1] > y) != (b[1] > y):
                edge_x = (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]
                if x < edge_x:
                    inside = not inside
        return inside

    def contains(self, longitude: float, latitude: float) -> bool:
        return any(
            self._in_ring(longitude, latitude, polygon[0])
            and not any(
                self._in_ring(longitude, latitude, hole) for hole in polygon[1:]
            )
            for polygon in self.polygons
        )

    def intersects(self, bounds: Bounds) -> bool:
        corners = (
            (bounds.west, bounds.south),
            (bounds.east, bounds.south),
            (bounds.west, bounds.north),
            (bounds.east, bounds.north),
        )
        if any(self.contains(*corner) for corner in corners):
            return True
        for polygon in self.polygons:
            ring = polygon[0]
            for a, b in zip(ring, ring[1:]):
                if bounds.contains(*a):
                    return True
                # Clip the segment to the rectangle (Liang-Barsky).
                dx, dy = b[0] - a[0], b[1] - a[1]
                start, end = 0.0, 1.0
                for p, q in (
                    (-dx, a[0] - bounds.west),
                    (dx, bounds.east - a[0]),
                    (-dy, a[1] - bounds.south),
                    (dy, bounds.north - a[1]),
                ):
                    if p == 0:
                        if q < 0:
                            break
                    elif p < 0:
                        start = max(start, q / p)
                    else:
                        end = min(end, q / p)
                    if start > end:
                        break
                else:
                    return True
        return False


def decode_web_envelope(text: str) -> Any:
    """Decode the observed Neshan web response wrapper.

    The web app's current decoder removes 28 characters at both ends, reads
    the rotation offset after the final @, unrotates Base64, then parses JSON.
    This is encoding/obfuscation, not cryptographic encryption.
    """

    if not isinstance(text, str) or len(text) <= 56:
        raise SearchError("Neshan returned a short or invalid search envelope")
    middle = text[28:-28]
    encoded, marker, offset_text = middle.rpartition("@")
    if not marker or not offset_text.isdecimal():
        raise SearchError("Neshan's search envelope format changed")
    offset = int(offset_text)
    if not 0 <= offset <= len(encoded):
        raise SearchError("Neshan's search envelope rotation is invalid")
    try:
        raw = base64.b64decode(encoded[offset:] + encoded[:offset], validate=True)
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise SearchError("Neshan's search response could not be decoded") from exc


def request_payload_from_url(url: str) -> dict[str, Any] | None:
    """Read only the semantic query fields from an observed browser request."""

    parsed = urlsplit(url)
    if parsed.hostname != "neshan.org" or parsed.path != SEARCH_PATH:
        return None
    # The app interpolates Base64 directly into its URL. Raw '+' must survive;
    # form-style parse_qs would incorrectly turn it into a space.
    body = next(
        (
            unquote(part.partition("=")[2])
            for part in parsed.query.split("&")
            if part.partition("=")[0] == "body"
        ),
        None,
    )
    if body is None:
        return None
    try:
        value = json.loads(
            unquote(base64.b64decode(body, validate=True).decode("ascii"))
        )
    except (ValueError, UnicodeDecodeError):
        return None
    return value if isinstance(value, dict) else None


def normalize_location(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict) or not isinstance(item.get("location"), dict):
        return None
    try:
        longitude = float(item["location"]["x"])
        latitude = float(item["location"]["y"])
    except (KeyError, TypeError, ValueError):
        return None
    if (
        not math.isfinite(longitude)
        or not math.isfinite(latitude)
        or not (-180 <= longitude <= 180 and -90 <= latitude <= 90)
    ):
        return None
    rating = item.get("rateStars")
    phone, website = None, None
    for action in item.get("actions") or []:
        if not isinstance(action, dict) or not isinstance(action.get("metaData"), str):
            continue
        try:
            metadata = json.loads(action["metaData"])
        except ValueError:
            continue
        if not isinstance(metadata, dict):
            continue
        if action.get("type") == "CALL" and isinstance(metadata.get("phone"), str):
            phone = metadata["phone"]
        if action.get("type") == "BROWSER" and isinstance(metadata.get("uri"), str):
            uri = metadata["uri"]
            if urlsplit(uri).scheme in {"http", "https"}:
                website = uri
    crowd_id = item.get("crowdId")
    from neshan_fields import search_extras

    return {
        **search_extras(item),
        "id": item.get("id"),
        "crowd_id": crowd_id,
        "title": item.get("title").strip()
        if isinstance(item.get("title"), str)
        else None,
        "address": item.get("subtitle"),
        "category": item.get("category"),
        "type": item.get("type"),
        "type_title": item.get("typeTitle"),
        "latitude": latitude,
        "longitude": longitude,
        "rating": rating.get("rate") if isinstance(rating, dict) else None,
        "rating_votes": rating.get("vote") if isinstance(rating, dict) else None,
        "phone": phone,
        "website": website,
        "map_url": "https://neshan.org/maps/places/" + quote(crowd_id, safe="")
        if isinstance(crowd_id, str) and crowd_id
        else None,
    }


def location_key(location: dict[str, Any]) -> str:
    for field in ("crowd_id", "id"):
        if isinstance(location.get(field), str) and location[field]:
            return f"{field}:{location[field]}"
    return "coordinate:" + json.dumps(
        (
            location["title"],
            round(location["latitude"], 7),
            round(location["longitude"], 7),
        ),
        ensure_ascii=False,
    )


FetchTile = Callable[[Bounds], Awaitable[list[dict[str, Any]]]]


def checkpoint_identity(
    query: str,
    bounds: Bounds,
    country: bool,
    min_depth: int = 0,
    region: dict | None = None,
) -> str:
    identity = {
        "query": query,
        "bounds": asdict(bounds),
        "iran": country,
        "min_depth": min_depth,
    }
    if region is not None:
        identity["region"] = region
    value = json.dumps(
        identity,
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(value.encode()).hexdigest()[:24]


async def collect_tiles(query, bounds, fetch_tile, **options):
    """Collect ranked results with durable discovery and enrichment queues."""
    from neshan_crawl import collect

    return await collect(query, bounds, fetch_tile, **options)


def validate_cdp_url(value: str) -> str:
    parsed = urlsplit(value)
    try:
        host = parsed.hostname
        port = parsed.port
        loopback = host == "localhost" or (
            host is not None and ipaddress.ip_address(host).is_loopback
        )
    except ValueError:
        loopback = False
        port = None
    if (
        parsed.scheme != "http"
        or not loopback
        or port is None
        or parsed.username
        or parsed.password
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "CDP URL must be a loopback HTTP endpoint with an explicit port"
        )
    return value.rstrip("/")


async def search_browser(
    query: str,
    *,
    cdp_url: str = "http://127.0.0.1:9339",
    map_url: str = MAP_URL,
    bounds: Bounds | None = None,
    scope: str = "iran",
    province: str | None = None,
    max_requests: int = 100,
    max_depth: int = 8,
    min_depth: int | None = None,
    delay_seconds: float = 3.0,
    checkpoint: Path | None = None,
    state_dir: Path | None = None,
    fresh: bool = False,
    progress=None,
    category: str | None = "auto",
    enrichment: str = "details",
    enrich_requests: int = 50,
    max_pages: int = 2,
    cache_ttl: float = 86400,
    max_retries: int = 2,
    retry_wait: float = 90.0,
    note=None,
) -> dict[str, Any]:
    import re

    from playwright.async_api import async_playwright

    from neshan_crawl import infer_category
    from neshan_transport import (
        BrowserLane,
        BrowserTransport,
        RateController,
        TransportError,
    )

    cdp_url = validate_cdp_url(cdp_url)
    if not isinstance(query, str) or not query.strip() or len(query) > 500:
        raise ValueError("query must contain between 1 and 500 characters")
    query = query.strip()
    if scope not in {"iran", "map", "bounds"}:
        raise ValueError("scope must be iran, map, or bounds")
    if scope == "bounds" and bounds is None:
        raise ValueError("bounds scope requires a bounding box")
    if province is not None:
        from neshan_regions import province_area

        country_mask, bounds = province_area(province, scope, bounds)
    else:
        country_mask = CountryMask() if scope == "iran" else None
    if bounds is None and country_mask:
        bounds = country_mask.bounds
    region = getattr(country_mask, "region", None)
    if min_depth is None:
        min_depth = 3 if region else 4 if scope == "iran" else 0
    if (
        type(min_depth) is not int
        or type(max_depth) is not int
        or not 0 <= min_depth <= min(7, max_depth)
        or not max_depth <= 12
    ):
        raise ValueError(
            "depths must satisfy 0 <= min_depth <= min(7, max_depth) and max_depth <= 12"
        )
    if (
        type(max_requests) is not int
        or not 0 <= max_requests <= 1_000_000
        or not math.isfinite(delay_seconds)
        or not 0 <= delay_seconds <= 60
    ):
        raise ValueError("invalid request budget or delay")
    if (
        enrichment not in {"none", "details", "full"}
        or type(enrich_requests) is not int
        or not 0 <= enrich_requests <= 100000
    ):
        raise ValueError("invalid enrichment mode or budget")
    if (
        type(max_pages) is not int
        or not 1 <= max_pages <= 20
        or not math.isfinite(cache_ttl)
        or not 60 <= cache_ttl <= 2592000
    ):
        raise ValueError("invalid page limit or cache lifetime")
    if (
        type(max_retries) is not int
        or not 0 <= max_retries <= 5
        or not math.isfinite(retry_wait)
        or not 0 <= retry_wait <= 3600
    ):
        raise ValueError("invalid retry policy")
    if category is not None and (
        not isinstance(category, str)
        or not re.fullmatch(r"[a-z][a-z0-9_]{0,79}", category)
    ):
        raise ValueError("category must be auto, a category slug, or null to disable")
    parsed_url = urlsplit(map_url)
    if (
        parsed_url.scheme != "https"
        or parsed_url.hostname != "neshan.org"
        or not parsed_url.path.startswith("/maps")
    ):
        raise ValueError("map URL must be an https://neshan.org/maps page")
    note = note or (lambda message: None)
    if checkpoint is None and state_dir is not None and bounds is not None:
        checkpoint = state_dir / (
            checkpoint_identity(
                query, bounds, country_mask is not None, min_depth, region
            )
            + ".sqlite3"
        )
    options = dict(
        max_requests=max_requests,
        max_depth=max_depth,
        delay_seconds=0,
        min_depth=min_depth,
        country_mask=country_mask,
        checkpoint=checkpoint,
        fresh=fresh,
        progress=progress,
        enrichment=enrichment,
        enrich_requests=enrich_requests,
        max_pages=max_pages,
        cache_ttl=cache_ttl,
        note=note,
    )
    previous = None
    if bounds is not None and checkpoint is not None:
        previous = await collect_tiles(
            query,
            bounds,
            None,
            **{
                **options,
                "max_requests": 0,
                "enrich_requests": 0,
                "enrichment": "none",
            },
        )
        options["fresh"] = False
    if (
        max_requests == 0
        and (enrich_requests == 0 or enrichment == "none")
        and previous is not None
    ):
        result = await collect_tiles(
            query,
            bounds,
            None,
            **{**options, "max_requests": 0, "enrich_requests": 0, "fresh": False},
        )
        result.update(
            source="neshan.org/maps browser search via Chrome CDP",
            checkpoint=str(checkpoint),
        )
        return result

    # The lane and rate state are shared across CLI/API invocations and query state directories.
    browser_state = Path.home() / ".local/state/neshan-cdp"
    digest = hashlib.sha256(f"loopback:{urlsplit(cdp_url).port}".encode()).hexdigest()[
        :16
    ]
    lane = None
    rate = None
    browser = None
    page = None
    resolved_category = None
    try:
        lane = BrowserLane(browser_state, cdp_url)
        rate = RateController(
            browser_state / (digest + ".sqlite3"),
            delay_seconds,
            max_retries=max_retries,
            max_wait=retry_wait,
            note=note,
        )
        await (
            rate.ready()
        )  # Respect an earlier 429 before opening a page or submitting the UI search.
        async with async_playwright() as playwright:
            try:
                browser = await playwright.chromium.connect_over_cdp(
                    cdp_url, timeout=15000
                )
                if len(browser.contexts) != 1:
                    raise SearchError(
                        "attached Chrome must expose exactly one browser context"
                    )
                page = await browser.contexts[0].new_page()
                await page.goto(map_url, wait_until="domcontentloaded", timeout=60000)
                search_box = page.locator('input[placeholder="جستجو در نشان"]').first
                await search_box.wait_for(state="visible", timeout=30000)
                await search_box.click()
                captured = {}

                def is_query_response(response):
                    observed = request_payload_from_url(response.url)
                    return observed is not None and observed.get("term") == query

                async def ui_seed():
                    async with page.expect_response(
                        is_query_response, timeout=30000
                    ) as pending:
                        await search_box.fill("")
                        await search_box.fill(query)
                        await search_box.press("Enter")
                    response = await pending.value
                    if response.status == 200:
                        captured["request"] = request_payload_from_url(response.url)
                        captured[
                            "client_version"
                        ] = await response.request.header_value("x-client-version")
                        captured[
                            "identity_header"
                        ] = await response.request.header_value("uuid")
                    return {
                        "status": response.status,
                        "text": await response.text(),
                        "retry_after": await response.header_value("retry-after"),
                    }

                seed_response = await rate.request(ui_seed)
                seed = decode_web_envelope(seed_response["text"])
                if not isinstance(seed, dict) or not isinstance(
                    seed.get("items"), list
                ):
                    raise SearchError(
                        "Neshan UI search response had an unexpected shape"
                    )
                observed = captured.get("request")
                if not isinstance(observed, dict):
                    raise SearchError("could not read the observed UI search request")
                client_version = captured.get("client_version")
                identity = observed.get("uuid")
                if not client_version or not client_version.isdecimal():
                    raise SearchError(
                        "the browser search did not expose a client version"
                    )
                if not isinstance(identity, str) or not identity:
                    raise SearchError(
                        "the UI search did not expose its browser identity"
                    )
                if bounds is None:
                    bounds = Bounds.from_web_boundary(observed.get("boundary"))
                    if checkpoint is None and state_dir is not None:
                        checkpoint = state_dir / (
                            checkpoint_identity(
                                query, bounds, country_mask is not None, min_depth
                            )
                            + ".sqlite3"
                        )
                        options["checkpoint"] = checkpoint
                resolved_category = (
                    infer_category(query, seed["items"])
                    if category == "auto"
                    else category
                )
                if resolved_category:
                    note("Supplementary category discovery: " + resolved_category)
                transport = BrowserTransport(
                    page, rate, client_version, captured.get("identity_header")
                )

                async def read(path, **kwargs):
                    try:
                        response = await transport.get(path, **kwargs)
                        return decode_web_envelope(response.get("text"))
                    except TransportError as exc:
                        raise SearchError(
                            str(exc),
                            info={"http_status": exc.status, "retry_at": exc.retry_at},
                        ) from exc

                async def fetch_tile(tile):
                    request = {
                        "uuid": identity,
                        "term": query,
                        "zoom": max(
                            3, min(18, round(math.log2(360 / (tile.east - tile.west))))
                        ),
                        "limit": 30,
                        "filters": {},
                        "night": False,
                        "location": None,
                        "center": {
                            "x": (tile.west + tile.east) / 2,
                            "y": (tile.south + tile.north) / 2,
                        },
                        "boundary": tile.as_web_boundary(),
                    }
                    decoded = await read(
                        SEARCH_PATH, payload=request, extra_query="search-in-bound=true"
                    )
                    if not isinstance(decoded, dict) or not isinstance(
                        decoded.get("items"), list
                    ):
                        raise SearchError("tile response had an unexpected shape")
                    return decoded["items"]

                async def fetch_category(data):
                    decoded = await read(
                        "/maps/pwa-api/lists/city-layer/v3",
                        payload={
                            "type": data["category"],
                            "size": 50,
                            "center": data["center"],
                        },
                    )
                    if not isinstance(decoded, dict) or not isinstance(
                        decoded.get("items"), list
                    ):
                        raise SearchError("category response had an unexpected shape")
                    return decoded["items"]

                async def fetch_resource(kind, data):
                    ident = quote(data["crowd_id"], safe="")
                    if kind == "details":
                        path = "/maps/pwa-api/info/v2/" + ident
                        extra = f"lat={data['y']}&lng={data['x']}&zoom=17&userLat=null&userLng=null"
                    elif kind in {"photos", "reviews"}:
                        segment = "poi-photo" if kind == "photos" else "poi-review"
                        path = f"/maps/pwa-api/info-photos-reviews/v2/{ident}/{segment}/all"
                        extra = f"size=10&page={data['page']}"
                    elif kind == "related_categories":
                        path = (
                            "/maps/pwa-api/related-layers/"
                            + quote(data["city_slug"], safe="")
                            + "/"
                            + quote(data["category_slug"], safe="")
                        )
                        extra = ""
                    else:
                        prefix = {
                            "breadcrumbs": "breadcrumbs/poi/",
                            "branches": "branches/same-city/",
                            "similar": "similar-places/",
                        }[kind]
                        path = "/maps/pwa-api/" + prefix + ident
                        extra = ""
                    return await read(path, extra_query=extra)

                result = await collect_tiles(
                    query,
                    bounds,
                    fetch_tile,
                    **options,
                    fetch_category=fetch_category,
                    category=resolved_category,
                    fetch_resource=fetch_resource,
                )
                result["transport"] = rate.summary()
            finally:
                for target in (page, browser):
                    if target:
                        try:
                            await asyncio.wait_for(target.close(), timeout=5)
                        except Exception:
                            pass
    except (SearchError, TransportError) as exc:
        if bounds is None:
            raise SearchError(str(exc)) from exc
        result = await collect_tiles(
            query,
            bounds,
            None,
            **{**options, "max_requests": 0, "enrich_requests": 0, "fresh": False},
            category=resolved_category,
        )
        result["error"] = str(exc)
        result["status"] = "partial_error"
        result["error_info"] = getattr(exc, "info", None) or {
            "http_status": getattr(exc, "status", None),
            "retry_at": getattr(exc, "retry_at", None),
        }
        if rate:
            result["transport"] = rate.summary()
    except Exception as exc:
        if bounds is None:
            raise SearchError(
                f"browser search could not finish ({type(exc).__name__})"
            ) from exc
        result = await collect_tiles(
            query,
            bounds,
            None,
            **{**options, "max_requests": 0, "enrich_requests": 0, "fresh": False},
        )
        result["error"] = f"browser search could not finish ({type(exc).__name__})"
        result["status"] = "partial_error"
        if rate:
            result["transport"] = rate.summary()
    finally:
        if rate:
            rate.close()
        if lane:
            lane.close()
    result.update(
        source="neshan.org/maps browser search via Chrome CDP",
        checkpoint=str(checkpoint) if checkpoint else None,
    )
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Search Neshan Maps through attached Chrome"
    )
    parser.add_argument(
        "query",
        nargs="?",
        help="place or business search phrase, including Persian text",
    )
    parser.add_argument("--cdp-url", default="http://127.0.0.1:9339")
    parser.add_argument("--map-url", default=MAP_URL)
    parser.add_argument("--scope", choices=("iran", "map", "bounds"), default="iran")
    parser.add_argument(
        "--province", help="province name in English or Persian, e.g. Tehran or تهران"
    )
    parser.add_argument(
        "--list-provinces",
        action="store_true",
        help="list supported province names without using Chrome",
    )
    parser.add_argument(
        "--bbox",
        nargs=4,
        type=float,
        metavar=("WEST", "SOUTH", "EAST", "NORTH"),
        help="search a specific area; default covers Iran",
    )
    parser.add_argument("--max-requests", type=int, default=100)
    parser.add_argument("--max-depth", type=int, default=8)
    parser.add_argument(
        "--min-depth",
        type=int,
        help="baseline grid depth; default 4 for Iran, 0 for a map or box",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=3.0,
        help="minimum seconds between controlled browser API requests",
    )
    parser.add_argument("--state-dir", type=Path, default=Path("var/crawls"))
    parser.add_argument(
        "--checkpoint", type=Path, help="explicit resumable checkpoint file"
    )
    parser.add_argument(
        "--fresh", action="store_true", help="replace this query's previous crawl state"
    )
    parser.add_argument(
        "--category",
        default="auto",
        help="auto, a category slug, or off to disable category discovery",
    )
    parser.add_argument(
        "--enrichment", choices=("none", "details", "full"), default="details"
    )
    parser.add_argument(
        "--enrich-requests",
        type=int,
        default=50,
        help="separate per-run enrichment request budget",
    )
    parser.add_argument(
        "--max-pages", type=int, default=2, help="maximum photo/review pages per place"
    )
    parser.add_argument(
        "--cache-ttl",
        type=float,
        default=86400,
        help="enrichment cache lifetime in seconds",
    )
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument(
        "--retry-wait",
        type=float,
        default=90,
        help="total cooldown wait budget in seconds",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.list_provinces:
        from neshan_regions import list_provinces

        print(json.dumps({"provinces": list_provinces()}, ensure_ascii=False, indent=2))
        return 0
    if not args.query or not args.query.strip():
        parser.error("query must not be empty")
    if not 0 <= args.max_requests <= 1_000_000:
        parser.error("--max-requests must be between 0 and 1000000")
    if not 0 <= args.max_depth <= 12:
        parser.error("--max-depth must be between 0 and 12")
    if not 0 <= args.delay <= 60:
        parser.error("--delay must be between 0 and 60")
    try:
        bounds = Bounds(*args.bbox) if args.bbox else None
        result = asyncio.run(
            search_browser(
                args.query.strip(),
                cdp_url=args.cdp_url,
                map_url=args.map_url,
                bounds=bounds,
                scope=args.scope,
                province=args.province,
                max_requests=args.max_requests,
                max_depth=args.max_depth,
                min_depth=args.min_depth,
                delay_seconds=args.delay,
                checkpoint=args.checkpoint,
                state_dir=args.state_dir,
                fresh=args.fresh,
                category=None if args.category == "off" else args.category,
                enrichment=args.enrichment,
                enrich_requests=args.enrich_requests,
                max_pages=args.max_pages,
                cache_ttl=args.cache_ttl,
                max_retries=args.max_retries,
                retry_wait=args.retry_wait,
                note=lambda message: print(message, file=sys.stderr),
                progress=lambda requests, count, pending: print(
                    f"discovery_requests={requests} locations={count} pending_discovery={pending}",
                    file=sys.stderr,
                ),
            )
        )
    except (SearchError, ValueError, OSError) as exc:
        print(f"search failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get("error"):
        print("Partial results saved: " + result["error"], file=sys.stderr)
        if result.get("error_info", {}).get("retry_at"):
            from datetime import datetime, timezone

            print(
                "Resume after "
                + datetime.fromtimestamp(
                    result["error_info"]["retry_at"], timezone.utc
                ).isoformat(),
                file=sys.stderr,
            )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
