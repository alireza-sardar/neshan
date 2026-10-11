"""Discovery and bounded enrichment over a durable work queue."""

from __future__ import annotations

import re
import time
from dataclasses import asdict

from neshan_fields import (
    canonical,
    detail_fields,
    resource_fields,
    search_extras,
    vote_count,
)
from neshan_store import MAJOR_CITIES, CheckpointError, CrawlStore

ENRICHMENT_KINDS = (
    "details",
    "breadcrumbs",
    "photos",
    "reviews",
    "branches",
    "similar",
    "related_categories",
)


def infer_category(query, items):
    types = {
        x.get("type")
        for x in items
        if isinstance(x, dict)
        and canonical(str(x.get("typeTitle") or "")) == canonical(query)
    }
    types.discard(None)
    if len(types) == 1:
        value = types.pop()
        if isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,79}", value):
            return value
    return None


def snapshot(
    store,
    bounds,
    *,
    requests_this_run=0,
    tile_requests=0,
    enrichment_requests=0,
    category=None,
    enrichment="none",
    error=None,
    cache_ttl=86400,
    max_pages=2,
):
    locations = store.locations()
    for location in locations:
        extra = search_extras(
            {"type": location.get("type"), "title": location.get("title")}
        )
        for key, value in extra.items():
            location.setdefault(key, value)
        if location.get("rating_vote_count") is None:
            location["rating_vote_count"] = vote_count(location.get("rating_votes"))
        location["title"] = str(location.get("title") or "").strip() or None
    locations.sort(
        key=lambda x: (str(x.get("title") or ""), x["latitude"], x["longitude"])
    )
    category_pending = store.count_jobs(("category",)) if category else 0
    diagnostics = store.db.execute(
        "SELECT COUNT(*),COALESCE(SUM(result_count),0),COALESCE(SUM(inside_tile_count),0),COALESCE(SUM(new_location_count),0) FROM tiles WHERE inside_tile_count IS NOT NULL"
    ).fetchone()
    capped = store.db.execute(
        "SELECT COUNT(*) FROM tiles WHERE result_count>=30"
    ).fetchone()[0]
    baseline_pending = store.db.execute(
        "SELECT COUNT(*) FROM tiles WHERE status='pending' AND depth<=?",
        (store.config["min_depth"],),
    ).fetchone()[0]
    quality = {
        field: sum(
            x.get(field) is not None and x.get(field) != "" and x.get(field) != []
            for x in locations
        )
        for field in (
            "phone",
            "website",
            "rating",
            "image_urls",
            "weekly_hours",
            "today_hours",
        )
    }
    quality["flagged_locations"] = sum(bool(x.get("quality_flags")) for x in locations)
    kinds = (
        ENRICHMENT_KINDS
        if enrichment == "full"
        else ("details",)
        if enrichment == "details"
        else ()
    )
    enrichment_pending = store.count_jobs(kinds, max_pages=max_pages)
    return {
        "query": store.config["query"],
        "scope": "province"
        if store.config.get("region")
        else "iran"
        if store.config["iran"]
        else "bounds",
        "province": store.config.get("region"),
        "bounds": asdict(bounds),
        "count": len(locations),
        "locations": locations,
        "status": "partial_error"
        if error
        else "budget_exhausted"
        if store.count_tiles("pending") or category_pending or enrichment_pending
        else "scan_finished",
        "coverage": {
            "requests": store.get_meta("requests"),
            "requests_this_run": requests_this_run,
            "tile_requests_this_run": tile_requests,
            "category_requests_total": store.count_jobs(("category",), "done"),
            "category": category,
            "pending_category_requests": category_pending,
            "capped_category_list_count": store.db.execute(
                "SELECT COUNT(*) FROM jobs WHERE kind='category' AND result_count>=50"
            ).fetchone()[0],
            "tile_bounds_diagnostics": {
                "measured_tiles": diagnostics[0],
                "returned_items": diagnostics[1],
                "items_inside_requested_tile": diagnostics[2],
                "outside_requested_tile": diagnostics[1] - diagnostics[2],
                "new_locations": diagnostics[3],
            },
            "result_cap_per_request": 30,
            "category_list_observed_limit": 50,
            "min_depth": store.config["min_depth"],
            "max_depth": store.config["max_depth"],
            "capped_tile_count": capped,
            "terminal_capped_tile_count": store.count_tiles("saturated"),
            "saturated_tile_count": store.count_tiles("saturated"),
            "unsearched_tile_count": store.count_tiles("pending"),
            "pending_baseline_tile_count": baseline_pending,
            "saturated_tiles_sample": store.sample_tiles("saturated"),
            "unsearched_tiles_sample": store.sample_tiles("pending"),
            "outside_area_results_discarded": store.get_meta("excluded_results"),
            "outside_iran_tiles_skipped": store.get_meta("skipped_tiles")
            if not store.config.get("region")
            else None,
            "outside_region_tiles_skipped": store.get_meta("skipped_tiles"),
            "scan_finished": store.count_tiles("pending") == 0
            and category_pending == 0,
            "exhaustive": False,
            "reason": "Search and category lists are ranked, capped sources without authoritative totals; bounds are not strict.",
        },
        "enrichment": {
            "mode": enrichment,
            "requests_this_run": enrichment_requests,
            "pending_requests": enrichment_pending,
            "failed_requests": store.count_jobs(kinds, "failed"),
            "failed_jobs": store.count_jobs(kinds, "failed"),
            "failed_jobs_sample": [
                dict(row)
                for row in store.db.execute(
                    "SELECT kind,target,last_error,completed_at FROM jobs WHERE status='failed' ORDER BY completed_at DESC LIMIT 10"
                )
            ],
            "last_warning": store.get_meta("last_enrichment_warning"),
            "cache_ttl_seconds": cache_ttl,
            "max_pages": max_pages,
            "finished": enrichment_pending == 0,
        },
        "quality": quality,
        "error": error,
    }


async def collect(
    query,
    bounds,
    fetch_tile,
    *,
    max_requests,
    max_depth,
    delay_seconds,
    min_depth=0,
    country_mask=None,
    checkpoint=None,
    fresh=False,
    progress=None,
    fetch_category=None,
    category=None,
    fetch_resource=None,
    enrichment="none",
    enrich_requests=0,
    max_pages=2,
    cache_ttl=86400,
    note=None,
):
    from neshan_search import Bounds, SearchError, location_key, normalize_location

    config = {
        "version": 1,
        "query": query,
        "bounds": asdict(bounds),
        "iran": country_mask is not None,
        "min_depth": min_depth,
        "max_depth": max_depth,
    }
    region = getattr(country_mask, "region", None)
    if region is not None:
        config["region"] = region
    note = note or (lambda message: None)
    try:
        store = CrawlStore(checkpoint, config, fresh=fresh)
    except CheckpointError as exc:
        raise SearchError(str(exc)) from exc
    requests = 0
    tile_requests = 0
    enrichment_requests = 0
    error = None
    error_info = None

    def accepted(items, source_tile=None):
        rows = []
        excluded = 0
        inside = 0
        for item in items:
            location = normalize_location(item)
            if location is None:
                continue
            x, y = location["longitude"], location["latitude"]
            if source_tile is not None and source_tile.contains(x, y):
                inside += 1
            if not bounds.contains(x, y) or (
                country_mask and not country_mask.contains(x, y)
            ):
                excluded += 1
                continue
            rows.append((location_key(location), location))
        return rows, excluded, inside

    def schedule_category(x, y, priority=100):
        if not bounds.contains(x, y) or (
            country_mask is not None and not country_mask.contains(x, y)
        ):
            return
        target = f"{category}:{x:.6f},{y:.6f}"
        store.ensure_job(
            "category",
            target,
            {"category": category, "center": {"x": x, "y": y}},
            priority,
        )

    try:
        if category and fetch_category:
            if store.get_meta("category") not in (None, category):
                raise SearchError("checkpoint category differs from requested category")
            with store.transaction():
                store.set_meta("category", category)
            seeds = (
                MAJOR_CITIES
                if country_mask
                else [
                    ((bounds.west + bounds.east) / 2, (bounds.south + bounds.north) / 2)
                ]
            )
            for i, (x, y) in enumerate(seeds):
                if bounds.contains(x, y) and (
                    not country_mask or country_mask.contains(x, y)
                ):
                    schedule_category(x, y, i)
        turn = store.get_meta("discovery_turn") or 0
        while requests < max_requests:
            entry = store.next_tile()
            job = store.next_job(("category",)) if category and fetch_category else None
            if entry is None and job is None:
                break
            if job and (entry is None or turn % 2 == 0):
                try:
                    items = await fetch_category(job["data"])
                    if not isinstance(items, list):
                        raise SearchError("category response had an unexpected shape")
                except SearchError as exc:
                    error = str(exc)
                    error_info = getattr(exc, "info", None)
                    break
                # A category list must not silently widen an explicit type selection.
                items = [
                    x
                    for x in items
                    if isinstance(x, dict) and x.get("type") == category
                ]
                rows, excluded, _ = accepted(items)
                with store.transaction():
                    store.complete_job(job["key"], rows, result_count=len(items))
                    store.set_meta(
                        "excluded_results",
                        store.get_meta("excluded_results") + excluded,
                    )
                requests += 1
            else:
                tile = Bounds(**entry["bounds"])
                depth = entry["depth"]
                if country_mask and not country_mask.intersects(tile):
                    store.skip(entry["id"])
                    continue
                try:
                    items = await fetch_tile(tile)
                except SearchError as exc:
                    error = str(exc)
                    error_info = getattr(exc, "info", None)
                    break
                rows, excluded, inside = accepted(items, tile)
                capped = len(items) >= 30
                split = depth < min_depth or (capped and depth < max_depth)
                children = (
                    [(asdict(child), depth + 1) for child in tile.quarters()]
                    if split
                    else []
                )
                with store.transaction():
                    store.record(
                        entry["id"],
                        locations=rows,
                        children=children,
                        saturated=capped and not split,
                        result_count=len(items),
                        excluded_count=excluded,
                        inside_tile_count=inside,
                    )
                    if category and fetch_category and depth == min_depth:
                        schedule_category(
                            (tile.west + tile.east) / 2,
                            (tile.south + tile.north) / 2,
                            100 + entry["id"],
                        )
                requests += 1
                tile_requests += 1
            turn += 1
            with store.transaction():
                store.set_meta("discovery_turn", turn)
            if progress:
                progress(
                    requests,
                    store.count_locations(),
                    store.count_tiles("pending") + store.count_jobs(("category",)),
                )
            # Browser transport handles pacing across ALL requests; injectable standalone collectors can pace here.
            if delay_seconds:
                import asyncio

                await asyncio.sleep(delay_seconds)
        if enrichment != "none":
            locations = store.locations()
            # Investigate conflicting classifications first, then distribute remaining places by stable ID.
            locations.sort(
                key=lambda x: (
                    not bool(
                        search_extras({"type": x.get("type"), "title": x.get("title")})[
                            "quality_flags"
                        ]
                    ),
                    str(x.get("crowd_id") or ""),
                )
            )
            kinds = ENRICHMENT_KINDS if enrichment == "full" else ("details",)
            with store.transaction():
                for index, location in enumerate(locations):
                    ident = location.get("crowd_id")
                    if not isinstance(ident, str) or not re.fullmatch(
                        r"[A-Za-z0-9_-]{1,128}", ident
                    ):
                        continue
                    for offset, kind in enumerate(kinds):
                        target = ident + (":0" if kind in ("photos", "reviews") else "")
                        store.ensure_job(
                            kind,
                            target,
                            {
                                "crowd_id": ident,
                                "location_key": location_key(location),
                                "x": location["longitude"],
                                "y": location["latitude"],
                                "page": 0,
                            },
                            index * 10 + offset,
                            ttl=cache_ttl,
                        )
                        previous_page = (location.get("resource_status") or {}).get(
                            kind, {}
                        )
                        if kind in ("photos", "reviews") and previous_page.get(
                            "has_more"
                        ):
                            page = previous_page.get("last_page_read", 0) + 1
                            if page < max_pages:
                                store.ensure_job(
                                    kind,
                                    ident + ":" + str(page),
                                    {
                                        "crowd_id": ident,
                                        "location_key": location_key(location),
                                        "x": location["longitude"],
                                        "y": location["latitude"],
                                        "page": page,
                                    },
                                    index * 10 + offset,
                                    ttl=cache_ttl,
                                )
            while (
                fetch_resource is not None
                and not error
                and enrichment_requests < enrich_requests
            ):
                job = store.next_job(kinds, max_pages=max_pages)
                if job is None:
                    break
                data = job["data"]
                kind = job["kind"]
                ident = data["crowd_id"]
                page = data.get("page", 0)
                try:
                    if kind == "related_categories":
                        current = next(
                            (
                                x
                                for x in store.locations()
                                if x.get("crowd_id") == ident
                            ),
                            {},
                        )
                        city = current.get("city_slug")
                        slug = current.get("category_slug")
                        if not city or not slug:
                            store.fail_job(
                                job["key"],
                                "Related categories unavailable without a city/category breadcrumb",
                            )
                            continue
                        data = {**data, "city_slug": city, "category_slug": slug}
                    response = await fetch_resource(kind, data)
                    patch = (
                        detail_fields(response, ident)
                        if kind == "details"
                        else resource_fields(kind, response)
                    )
                    if kind == "details":
                        patch["details_observed_at"] = time.time()
                    has_more = None
                    if kind == "photos":
                        last = response.get("lastPageNumber")
                        if (
                            type(last) is not int
                            or last < -1
                            or (last == -1 and response["photos"])
                        ):
                            raise ValueError(
                                "photos response has no valid lastPageNumber"
                            )
                        has_more = page < last
                    elif kind == "reviews":
                        has_more = len(response) >= 10
                    patch["resource_status"] = {
                        kind: {
                            "observed_at": time.time(),
                            "last_page_read": page,
                            "has_more": has_more,
                            "truncated": bool(has_more and page + 1 >= max_pages),
                        }
                    }
                    with store.transaction():
                        store.complete_job(
                            job["key"], patch=patch, location_key=data["location_key"]
                        )
                        if has_more and page + 1 < max_pages:
                            store.ensure_job(
                                kind,
                                ident + ":" + str(page + 1),
                                {**data, "page": page + 1},
                                job["priority"],
                                ttl=cache_ttl,
                            )
                except (SearchError, ValueError) as exc:
                    info = getattr(exc, "info", None) or {}
                    if info.get("http_status") in (404, 410):
                        store.fail_job(job["key"], str(exc))
                        enrichment_requests += 1
                        note(
                            f"Skipping unavailable {kind} for {ident}: HTTP {info['http_status']}"
                        )
                        continue
                    error = str(exc)
                    error_info = info
                    break
                enrichment_requests += 1
                note(
                    f"enrichment_requests={enrichment_requests} pending={store.count_jobs(kinds)}"
                )
        result = snapshot(
            store,
            bounds,
            requests_this_run=requests,
            tile_requests=tile_requests,
            enrichment_requests=enrichment_requests,
            category=category
            if fetch_category is not None
            else store.get_meta("category"),
            enrichment=enrichment,
            error=error,
            cache_ttl=cache_ttl,
            max_pages=max_pages,
        )
        if error_info:
            result["error_info"] = error_info
        return result
    finally:
        store.close()
