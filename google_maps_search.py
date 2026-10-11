"""Resumable Google Maps search through operator Chrome, with bounded UI work."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import sqlite3
import sys
import time
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from urllib.parse import urlsplit

from google_maps_enrichment import (
    PARSER_VERSION,
    READINESS_VERSION,
    RESOURCE_KINDS,
    expanded_policy,
)
from google_maps_fields import (
    GoogleMapsError,
    image_key,
    merge_photos,
    merge_review,
    normalize_hours,
    normalize_review_cards,
    query_relevance,
)
from google_maps_ranking import add_ranking_arguments, rank_result, ranking_options
from google_maps_regions import (
    global_area,
    list_countries,
    list_regions,
    resolve_country,
    resolve_region,
)
from neshan_regions import list_provinces, province_area
from neshan_search import Bounds, CountryMask, validate_cdp_url
from neshan_store import CrawlStore, merge_location
from neshan_transport import BrowserLane, RateController, TransportError


class GoogleStore(CrawlStore):
    def __init__(self, path, config, *, fresh):
        try:
            self._check_provider(path, config, fresh=fresh)
        except (sqlite3.Error, ValueError, TypeError) as exc:
            raise RuntimeError("Google Maps checkpoint is invalid") from exc
        super().__init__(path, config, fresh=fresh)
        columns = {r["name"] for r in self.db.execute("PRAGMA table_info(tiles)")}
        if "yield_hint" not in columns:
            self.db.execute(
                "ALTER TABLE tiles ADD COLUMN yield_hint REAL NOT NULL DEFAULT 0"
            )
        self.db.execute("""CREATE TABLE IF NOT EXISTS google_discovery_events(
            id INTEGER PRIMARY KEY, tile_id INTEGER, depth INTEGER,
            actions INTEGER, returned_count INTEGER, local_count INTEGER,
            new_count INTEGER, new_local_count INTEGER, stop_reason TEXT,
            observed_at REAL)""")
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS pending_google_yield ON tiles(status,depth,yield_hint DESC,priority,id)"
        )
        self.db.execute(
            "CREATE INDEX IF NOT EXISTS pending_google_resource ON jobs(status,target,priority,key)"
        )
        if fresh:
            self.db.execute("DELETE FROM google_discovery_events")
        self.db.commit()

    def next_tile(self):
        order = (
            "depth,priority,id"
            if self.get_meta("google_discovery_order") == "breadth"
            else "depth,yield_hint DESC,priority,id"
        )
        r = self.db.execute(
            "SELECT * FROM tiles WHERE status='pending' ORDER BY " + order + " LIMIT 1"
        ).fetchone()
        return (
            {"id": r["id"], "bounds": json.loads(r["bounds"]), "depth": r["depth"]}
            if r
            else None
        )

    def next_job(self, kinds, max_pages=None, *, preferred_target=None):
        if not kinds:
            return None
        marks = ",".join("?" for _ in kinds)
        # Adjacent resource jobs share a validated place page. A just-opened
        # detail view wins; otherwise process details then group tabs by place.
        queries = []
        if preferred_target:
            queries.append(
                (
                    f"kind IN ({marks}) AND target=?",
                    (*kinds, preferred_target),
                    "priority,key",
                )
            )
        if "details" in kinds:
            queries.append(("kind='details'", (), "priority,key"))
        resources = tuple(k for k in kinds if k != "details")
        if resources:
            queries.append(
                (
                    "kind IN (" + ",".join("?" for _ in resources) + ")",
                    resources,
                    "target,priority,key",
                )
            )
        for condition, parameters, order in queries:
            rows = self.db.execute(
                "SELECT * FROM jobs WHERE status='pending' AND "
                + condition
                + " ORDER BY "
                + order
                + (" LIMIT 1" if max_pages is None else ""),
                parameters,
            )
            for row in rows:
                data = json.loads(row["data"])
                if max_pages is None or data.get("page", 0) < max_pages:
                    return {**dict(row), "data": data}
        return None

    @staticmethod
    def _check_provider(path, config, *, fresh):
        # --fresh is scoped to this provider. Reject another provider's database
        # before CrawlStore can clear tables.
        if path and path.exists() and path.stat().st_size:
            with closing(
                sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            ) as db:
                tables = {
                    r[0]
                    for r in db.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                if "meta" in tables:
                    row = db.execute(
                        "SELECT value FROM meta WHERE key='config'"
                    ).fetchone()
                    previous = json.loads(row[0]) if row else {}
                    if not isinstance(previous, dict):
                        raise ValueError("invalid checkpoint configuration")
                    if not str(previous.get("version", "")).startswith(
                        "google-maps-ui-"
                    ):
                        raise RuntimeError(
                            "Google Maps checkpoint path belongs to another provider"
                        )
                    if not fresh and previous.get("geography") != config.get(
                        "geography"
                    ):
                        raise RuntimeError(
                            "checkpoint belongs to a different country or region"
                        )

    def _priority(self, bounds, depth):
        geography = self.config.get("geography") or {}
        tile = Bounds(**bounds)
        for index, point in enumerate(geography.get("focus_points", [])):
            if tile.contains(*point):
                return index
        return super()._priority(bounds, depth)

    def _schedule_baseline(self):
        geography = self.config.get("geography") or {}
        if geography.get("mode") == "world" and not self.get_meta(
            "google_world_seeded"
        ):
            with self.transaction():
                self.db.execute(
                    "DELETE FROM tiles WHERE status='pending' AND result_count IS NULL"
                )
                for bounds in geography["seed_bounds"]:
                    self.enqueue(bounds, 0)
                self.set_meta("google_world_seeded", True)
        super()._schedule_baseline()

    def _upsert(self, key, value, source):
        observed = time.time()
        r = self.db.execute(
            "SELECT payload FROM locations WHERE key=?", (key,)
        ).fetchone()
        old = json.loads(r[0]) if r else {}
        merged = merge_location(old, value, source, observed)
        # Hours, reviews and busyness are snapshots; combining dated hours from
        # successive visits would describe contradictory schedules.
        for field in (
            "opening_hours",
            "status_text",
            "reviews",
            "popular_times",
            "attributes",
            "pricing",
            "phone_details",
            "address_components",
            "address_forms",
            "opening_intervals",
            "review_topics",
            "related_places",
            "menu_items",
            "photo_categories",
        ):
            if field in value and (
                source["kind"] == "details"
                or old.get("field_sources", {}).get(field) != "details"
            ):
                merged[field] = value[field]
                merged["field_sources"][field] = source["kind"]
                merged["field_observed_at"][field] = observed
        if "reviews" in value:
            reviews = {
                x["review_id"]: x
                for x in normalize_review_cards(old.get("reviews", []))
            }
            for review in value["reviews"]:
                if review.get("review_id"):
                    reviews[review["review_id"]] = merge_review(
                        reviews.get(review["review_id"], {}), review
                    )
            merged["reviews"] = list(reviews.values())
        if "photos" in value:
            merged["photos"] = merge_photos(old.get("photos", []) + value["photos"])
        if "image_urls" in merged:
            merged["image_urls"] = list(
                {image_key(u): u for u in merged["image_urls"]}.values()
            )
        if "collections" in value:
            merged["collections"] = {
                **old.get("collections", {}),
                **value["collections"],
            }
            for kind, info in merged["collections"].items():
                if kind in ("photos", "reviews"):
                    info["count"] = len(merged.get(kind, []))
        self.db.execute(
            "INSERT INTO locations VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload,observed_at=excluded.observed_at",
            (key, json.dumps(merged, ensure_ascii=False), observed),
        )
        return r is None


def tile_zoom(bounds):
    latitude = (bounds.south + bounds.north) / 2
    xzoom = math.log2(600 * 360 / (256 * (bounds.east - bounds.west)))
    yzoom = math.log2(
        600
        * 360
        * max(0.1, math.cos(math.radians(latitude)))
        / (256 * (bounds.north - bounds.south))
    )
    return max(3, min(18, min(xzoom, yzoom)))


def prepare_options(
    query,
    *,
    province=None,
    country=None,
    region=None,
    state=None,
    bounds=None,
    scope="iran",
    min_depth=None,
    max_depth=8,
    max_requests=100,
    enrich_requests=50,
    enrichment="details",
    max_pages=3,
    max_scrolls=30,
    review_pages=20,
    photo_pages=20,
    max_reviews=0,
    max_photos=0,
    language="en",
    delay_seconds=3,
    cache_ttl=86400,
    retry_wait=90,
    fresh=False,
    retry_limited=False,
    discovery_order="yield",
    ranking="reputation",
    rating_smoothing=20,
    rating_prior=None,
    relevance_first=True,
    origin=None,
    distance_scale_km=5,
    nearby_distance_weight=0.4,
):
    ranking_options(
        ranking=ranking,
        rating_smoothing=rating_smoothing,
        rating_prior=rating_prior,
        relevance_first=relevance_first,
        origin=origin,
        distance_scale_km=distance_scale_km,
        nearby_distance_weight=nearby_distance_weight,
    )
    if not isinstance(query, str) or not query.strip() or len(query) > 500:
        raise ValueError("query must contain between 1 and 500 characters")
    if (
        scope not in ("iran", "country", "world", "bounds")
        or scope == "bounds"
        and bounds is None
    ):
        raise ValueError("scope must be iran, country, world, or bounds with a bbox")
    if bounds is not None and not isinstance(bounds, Bounds):
        raise ValueError("bounds must be a Bounds instance")
    selectors = [v for v in (province, region, state) if v is not None]
    if len(selectors) > 1:
        raise ValueError("supply only one of region, province, or state")
    selected_region = selectors[0] if selectors else None
    if (
        country is not None
        and isinstance(country, str)
        and country.strip().casefold() in ("all", "world", "worldwide")
    ):
        if scope == "bounds":
            raise ValueError("country all uses world scope")
        country, scope = None, "world"
    if scope == "bounds" and (country is not None or selected_region is not None):
        raise ValueError(
            "country/region selectors use country scope with an optional bbox"
        )
    if scope == "country" and country is None:
        raise ValueError("country scope requires a country")
    canonical_country = resolve_country(country) if country is not None else None
    geography = None
    if scope == "world" or canonical_country and canonical_country["code"] != "IRN":
        mask, bounds, geography = global_area(
            country, selected_region, bounds, world=scope == "world"
        )
    elif selected_region is not None:
        try:
            mask, bounds = province_area(selected_region, "iran", bounds)
        except ValueError:
            metadata = resolve_region("Iran", selected_region)
            mask, bounds = province_area(
                metadata.get("name_fa") or metadata["name_en"], "iran", bounds
            )
    else:
        mask = CountryMask() if scope in ("iran", "country") else None
        bounds = bounds or mask.bounds
    region = getattr(mask, "region", None)
    if min_depth is None:
        min_depth = 2 if scope == "world" else 3 if region else 4 if mask else 0
    for field, value, low, high in (
        ("min_depth", min_depth, 0, 7),
        ("max_depth", max_depth, min_depth, 12),
        ("max_requests", max_requests, 0, 1000000),
        ("enrich_requests", enrich_requests, 0, 100000),
        ("max_pages", max_pages, 1, 20),
        ("max_scrolls", max_scrolls, 1, 100),
        ("review_pages", review_pages, 1, 1000),
        ("photo_pages", photo_pages, 1, 1000),
        ("max_reviews", max_reviews, 0, 100000),
        ("max_photos", max_photos, 0, 100000),
    ):
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{field} must be an integer between {low} and {high}")
    for field, value, low, high in (
        ("delay", delay_seconds, 1, 60),
        ("cache_ttl", cache_ttl, 60, 2592000),
        ("retry_wait", retry_wait, 0, 3600),
    ):
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not low <= value <= high
        ):
            raise ValueError(f"{field} must be finite and between {low} and {high}")
    if language not in ("en", "fa"):
        raise ValueError("language must be en or fa")
    if enrichment not in ("none", "details", "full"):
        raise ValueError("enrichment must be none, details, or full")
    if type(fresh) is not bool:
        raise ValueError("fresh must be a boolean")
    if type(retry_limited) is not bool:
        raise ValueError("retry_limited must be a boolean")
    if discovery_order not in ("yield", "breadth"):
        raise ValueError("discovery_order must be yield or breadth")
    config = {
        "version": "google-maps-ui-v3" if geography else "google-maps-ui-v2",
        "query": query.strip(),
        "bounds": asdict(bounds),
        "iran": mask is not None and geography is None,
        "region": region,
        "min_depth": min_depth,
        "max_depth": max_depth,
    }
    if geography:
        config["geography"] = geography
    policy = {"language": language, "max_pages": max_pages, "max_scrolls": max_scrolls}
    return config, policy, mask, bounds


def checkpoint_name(config, policy):
    identity = {k: v for k, v in config.items() if k != "max_depth"}
    return (
        hashlib.sha256(
            json.dumps(
                {"config": identity, "policy": policy},
                sort_keys=True,
                ensure_ascii=False,
            ).encode()
        ).hexdigest()[:20]
        + ".sqlite3"
    )


def snapshot(
    store, *, discovery_actions=0, enrichment_actions=0, error=None, transport=None
):
    places = sorted(
        store.locations(), key=lambda x: (str(x.get("title") or ""), x["id"])
    )
    for place in places:
        if "opening_intervals" in place:
            place["opening_intervals"] = normalize_hours(place["opening_intervals"])
        place["query_relevance"] = query_relevance(store.config["query"], place)
        if "photos" in place:
            place["photos"] = merge_photos(place["photos"])
            if "photos" in place.get("collections", {}):
                place["collections"]["photos"]["count"] = len(place["photos"])
    pending = store.count_tiles("pending")
    limited = store.count_tiles("saturated")
    mode = store.get_meta("google_enrichment_mode") or "none"
    kinds = (
        ()
        if mode == "none"
        else ("details",) + (RESOURCE_KINDS if mode == "full" else ())
    )
    pending_enrichment = store.count_jobs(kinds)
    incomplete_full = sum(
        not all(
            k in p.get("collections", {}) and p["collections"][k]["status"] != "pending"
            for k in RESOURCE_KINDS
        )
        for p in places
    )
    stats = store.db.execute(
        "SELECT COUNT(*),COALESCE(SUM(result_count),0),COALESCE(SUM(inside_tile_count),0) FROM tiles WHERE result_count IS NOT NULL"
    ).fetchone()
    collection_statuses = {}
    for p in places:
        for kind, info in p.get("collections", {}).items():
            counts = collection_statuses.setdefault(kind, {})
            label = (
                info.get("status", "unknown") + ":" + info.get("stop_reason", "unknown")
            )
            counts[label] = counts.get(label, 0) + 1
    limited_collections = sum(
        info.get("status") == "limited"
        for p in places
        for info in p.get("collections", {}).values()
    )
    status = (
        "partial_error"
        if error
        else "budget_exhausted"
        if pending or mode != "none" and pending_enrichment
        else "enrichment_incomplete"
        if mode != "none"
        and store.count_jobs(kinds, "failed")
        or mode == "full"
        and incomplete_full
        else "bounded_scan_with_gaps"
        if limited or limited_collections
        else "bounded_scan_finished"
    )
    result = {
        "provider": "google_maps",
        "schema_version": 2,
        "query": store.config["query"],
        "scope": store.config["geography"]["mode"]
        if store.config.get("geography")
        else "province"
        if store.config.get("region")
        else "iran"
        if store.config["iran"]
        else "bounds",
        "province": store.config.get("region"),
        "region": store.config.get("region"),
        "country": store.config["geography"].get("country")
        if store.config.get("geography")
        else resolve_country("Iran")
        if store.config["iran"]
        else None,
        "bounds": store.config["bounds"],
        "count": len(places),
        "locations": places,
        "status": status,
        "coverage": {
            "country_roots_planned": len(
                store.config.get("geography", {}).get("seed_bounds", [])
            ),
            "tiles_searched": stats[0],
            "pending_tiles": pending,
            "terminal_limited_tiles": limited,
            "outside_region_tiles_skipped": store.get_meta("skipped_tiles"),
            "returned_items": stats[1],
            "items_inside_requested_tile": stats[2],
            "outside_requested_tile": stats[1] - stats[2],
            "outside_area_results_discarded": store.get_meta("excluded_results"),
            "ui_stop_reasons": store.get_meta("ui_stop_reasons") or {},
            "discovery_actions_this_run": discovery_actions,
            "discovery_actions_total": store.get_meta("google_discovery_actions") or 0,
            "pending_tiles_sample": store.sample_tiles("pending"),
            "limited_tiles_sample": store.sample_tiles("saturated"),
            "exhaustive": False,
            "reason": "Ranked web search has no authoritative total. Viewport is a geographic bias; list ends do not prove all matching places were found.",
            "discovery_order": store.get_meta("google_discovery_order") or "yield",
            "capture_counts": store.get_meta("google_capture_counts") or {},
            "yield_by_depth": [
                dict(r)
                for r in store.db.execute(
                    "SELECT depth,COUNT(*) AS attempts,SUM(actions) AS actions,SUM(new_count) AS new_places,SUM(new_local_count) AS new_local_places FROM google_discovery_events GROUP BY depth ORDER BY depth"
                )
            ],
            "last_attempts": [
                dict(r)
                for r in store.db.execute(
                    "SELECT depth,actions,returned_count,local_count,new_count,new_local_count,stop_reason FROM google_discovery_events ORDER BY id DESC LIMIT 10"
                )
            ],
        },
        "enrichment": {
            "mode": mode,
            "actions_this_run": enrichment_actions,
            "pending_jobs": pending_enrichment,
            "pending_places": store.db.execute(
                "SELECT COUNT(DISTINCT target) FROM jobs WHERE status='pending' AND kind IN ("
                + ",".join("?" for _ in kinds)
                + ")",
                kinds,
            ).fetchone()[0],
            "failed_places": store.db.execute(
                "SELECT COUNT(DISTINCT target) FROM jobs WHERE status='failed' AND kind IN ("
                + ",".join("?" for _ in kinds)
                + ")",
                kinds,
            ).fetchone()[0],
            "failed_jobs": store.count_jobs(kinds, "failed"),
            "completed_places": store.count_jobs(("details",), "done"),
            "full_incomplete_places": incomplete_full,
            "full_attempted_places": len(places) - incomplete_full
            if mode == "full"
            else 0,
            "limited_collections": sum(
                info.get("status") == "limited"
                for p in places
                for info in p.get("collections", {}).values()
            ),
            "attempts_finished": pending_enrichment == 0
            and store.count_jobs(kinds, "failed") == 0
            and (mode != "full" or incomplete_full == 0),
            "content_complete": False,
            "collection_statuses": collection_statuses,
            "job_metrics": store.get_meta("google_job_metrics") or {},
            "retryable_collections": sum(
                info.get("stop_reason")
                in ("no_rendered_items", "scroll_target_missing")
                for p in places
                for info in p.get("collections", {}).values()
            ),
            "reason": "Finished jobs describe bounded attempts. Unavailable tabs and limited collections do not establish complete source content.",
            "resources": {
                k: {s: store.count_jobs((k,), s) for s in ("pending", "done", "failed")}
                for k in kinds
            },
            "collection_limits": store.get_meta("google_collection_limits") or {},
        },
        "quality": {
            k: sum(bool(x.get(k)) for x in places)
            for k in (
                "phone",
                "website",
                "rating",
                "opening_hours",
                "image_urls",
                "reviews",
                "photos",
                "attributes",
                "popular_times",
                "menu_items",
                "review_topics",
                "plus_code",
            )
        },
        "warnings": store.get_meta("google_warnings") or [],
        "warning_counts": store.get_meta("google_warning_counts") or {},
        "relevance": {
            "verified_places": 0,
            "candidate_places": len(places),
            "statuses": {
                s: sum(p["query_relevance"]["status"] == s for p in places)
                for s in (
                    "direct_evidence",
                    "mixed_evidence",
                    "source_search_match_only",
                )
            },
        },
        "transport": transport or {},
    }
    if error:
        result.update(
            error=str(error),
            error_info={
                "http_status": getattr(error, "status", None),
                "retry_at": getattr(error, "retry_at", None),
            },
        )
    return rank_result(result)


async def collect(
    store,
    reader,
    mask,
    bounds,
    discovery_budget,
    enrichment_budget,
    *,
    enrichment="details",
    cache_ttl=86400,
    max_pages=3,
    max_scrolls=30,
    review_pages=20,
    photo_pages=20,
    max_reviews=0,
    max_photos=0,
    progress=None,
    retry_limited=False,
    discovery_order="yield",
):
    error = None
    previous_discovery_actions = store.get_meta("google_discovery_actions") or 0
    store.set_meta("google_enrichment_mode", enrichment)
    store.set_meta("google_discovery_order", discovery_order)
    requested_kinds = (
        ()
        if enrichment == "none"
        else ("details",) + (RESOURCE_KINDS if enrichment == "full" else ())
    )
    limits = {
        "review_pages": review_pages,
        "photo_pages": photo_pages,
        "max_reviews": max_reviews,
        "max_photos": max_photos,
    }
    store.set_meta("google_collection_limits", limits)
    store.db.commit()

    def identity(place):
        return {
            k: place.get(k) for k in ("id", "cid", "feature_id", "place_id", "title")
        }

    def schedule_resources(place):
        if enrichment != "full":
            return
        for priority, kind in enumerate(("about", "menu", "reviews", "photos"), 1):
            key = store.ensure_job(
                kind, place["id"], identity(place), priority=priority, ttl=cache_ttl
            )
            store.db.execute("UPDATE jobs SET priority=? WHERE key=?", (priority, key))
            marker = "google_resource_limits:" + key
            policy = {"parser": PARSER_VERSION}
            if kind in ("reviews", "photos"):
                policy.update(
                    pages=review_pages if kind == "reviews" else photo_pages,
                    limit=max_reviews if kind == "reviews" else max_photos,
                )
            previous = store.get_meta(marker)
            info = place.get("collections", {}).get(kind, {})
            # Retry an initial empty-rendering failure at most twice per policy
            # revision, never in a loop within this run. Explicit retry_limited
            # also targets stalled/page-limited collections without flushing data.
            retry_marker = "google_readiness_retry:" + key
            retry = store.get_meta(retry_marker) or {}
            if retry.get("version") != READINESS_VERSION:
                retry = {"version": READINESS_VERSION, "attempts": 0, "at": 0}
            transient = info.get("stop_reason") in (
                "no_rendered_items",
                "scroll_target_missing",
            )
            needs_retry = (
                transient and retry["attempts"] < 2 and time.time() - retry["at"] >= 300
            )
            if key not in scheduled_retries and (
                needs_retry or retry_limited and info.get("status") == "limited"
            ):
                changed = store.db.execute(
                    "UPDATE jobs SET status='pending' WHERE key=? AND status='done'",
                    (key,),
                ).rowcount
                scheduled_retries.add(key)
                if changed:
                    retry.update(attempts=retry["attempts"] + 1, at=time.time())
                    store.set_meta(retry_marker, retry)
            if expanded_policy(previous, policy):
                store.db.execute("UPDATE jobs SET status='pending' WHERE key=?", (key,))
                store.set_meta(marker, policy)

    scheduled_retries = set()

    if enrichment != "none":
        with store.transaction():
            for place in store.locations():
                key = store.ensure_job(
                    "details", place["id"], identity(place), ttl=cache_ttl
                )
                # Existing checkpoints gain the expanded detail parser in place.
                if (
                    store.get_meta("google_details_parser:" + place["id"])
                    != PARSER_VERSION
                ):
                    store.db.execute(
                        "UPDATE jobs SET status='pending' WHERE key=? AND status='done'",
                        (key,),
                    )
                if "details" in place.get("sources", []):
                    schedule_resources(place)

    async def enrich_one():
        kinds = requested_kinds
        active = getattr(reader, "active_place", None) or {}
        job = (
            store.next_job(kinds, preferred_target=active.get("id"))
            if enrichment != "none"
            else None
        )
        if not job or not enrichment_budget.remaining:
            return False
        before = enrichment_budget.used
        started = time.monotonic()
        last_reported = before
        try:
            if job["kind"] == "details":
                patch = await reader.details(job["data"], enrichment_budget)
                with store.transaction():
                    store.complete_job(
                        job["key"], patch=patch, location_key=job["target"]
                    )
                    store.set_meta(
                        "google_details_parser:" + job["target"], PARSER_VERSION
                    )
                    schedule_resources(patch)
            else:

                def save(patch):
                    nonlocal last_reported
                    with store.transaction():
                        store._upsert(
                            job["target"],
                            patch,
                            {
                                "kind": "details"
                                if "feature_id" in patch
                                else job["kind"],
                                "resource": job["kind"],
                            },
                        )
                    info = patch.get("collections", {}).get(job["kind"])
                    if (
                        progress
                        and info
                        and enrichment_budget.used - last_reported >= 10
                    ):
                        last_reported = enrichment_budget.used
                        progress(
                            {
                                "phase": "enrichment",
                                "actions": enrichment_budget.used,
                                "locations": store.count_locations(),
                                "pending": store.count_jobs(kinds),
                                "pending_tiles": store.count_tiles("pending"),
                                "pending_enrichment_jobs": store.count_jobs(kinds),
                                "resource": job["kind"],
                                "collected": info.get("count", 0),
                                "stop_reason": info.get("stop_reason"),
                            }
                        )

                place = json.loads(
                    store.db.execute(
                        "SELECT payload FROM locations WHERE key=?", (job["target"],)
                    ).fetchone()[0]
                )
                patch = await reader.resource(
                    job["kind"],
                    place,
                    enrichment_budget,
                    pages=review_pages if job["kind"] == "reviews" else photo_pages,
                    limit=max_reviews if job["kind"] == "reviews" else max_photos,
                    save=save,
                )
                if patch["collections"][job["kind"]]["stop_reason"] != "action_budget":
                    store.complete_job(job["key"])
        except GoogleMapsError as exc:
            if exc.status or exc.retry_at:
                with store.transaction():
                    for _, patch in getattr(reader, "detail_records", {}).values():
                        if patch["feature_id"] == job["data"]["feature_id"]:
                            store._upsert(
                                job["target"],
                                patch,
                                {"kind": "details", "partial_read": True},
                            )
                raise
            store.fail_job(job["key"], str(exc))
        with store.transaction():
            metrics = store.get_meta("google_job_metrics") or {}
            metric = metrics.setdefault(
                job["kind"], {"attempts": 0, "actions": 0, "elapsed_seconds": 0}
            )
            metric["attempts"] += 1
            metric["actions"] += enrichment_budget.used - before
            metric["elapsed_seconds"] = round(
                metric["elapsed_seconds"] + time.monotonic() - started, 3
            )
            store.set_meta("google_job_metrics", metrics)
        if progress:
            progress(
                {
                    "phase": "enrichment",
                    "actions": enrichment_budget.used,
                    "locations": store.count_locations(),
                    "pending": store.count_jobs(kinds),
                    "pending_tiles": store.count_tiles("pending"),
                    "pending_enrichment_jobs": store.count_jobs(kinds),
                }
            )
        # Cached missing tabs can complete a job with no UI action. Continue
        # draining as long as the job advanced; pending cutoff must stop.
        state = store.db.execute(
            "SELECT status FROM jobs WHERE key=?", (job["key"],)
        ).fetchone()[0]
        return state != "pending" or enrichment_budget.used > before

    try:
        while discovery_budget.remaining:
            tile = store.next_tile()
            if not tile:
                break
            tile_bounds = Bounds(**tile["bounds"])
            if mask and not mask.intersects(tile_bounds):
                store.skip(tile["id"])
                continue
            before = discovery_budget.used
            response = await reader.search(
                store.config["query"],
                tile_bounds,
                tile_zoom(tile_bounds),
                discovery_budget,
                max_pages=max_pages,
                max_scrolls=max_scrolls,
            )
            rows, excluded, inside = [], 0, 0
            new_count, new_local_count = 0, 0
            for place in response["locations"]:
                x, y = place["longitude"], place["latitude"]
                inside += int(tile_bounds.contains(x, y))
                if not bounds.contains(x, y) or mask and not mask.contains(x, y):
                    excluded += 1
                    continue
                rows.append((place["id"], place))
                if not store.db.execute(
                    "SELECT 1 FROM locations WHERE key=?", (place["id"],)
                ).fetchone():
                    new_count += 1
                    new_local_count += int(tile_bounds.contains(x, y))
            limited = not response["list_end_observed"]
            interrupted = response["stop_reason"] == "action_budget"
            # Never refine a tile with zero local results. A full batch of local
            # matches merits refinement even when the ranked list reports its end.
            refine = inside >= 20 or (limited and inside > 0)
            children = (
                [(asdict(b), tile["depth"] + 1) for b in tile_bounds.quarters()]
                if refine
                and not interrupted
                and tile["depth"] < store.config["max_depth"]
                else []
            )
            with store.transaction():
                store.record(
                    tile["id"],
                    locations=rows,
                    children=children,
                    saturated=(limited or refine) and not children,
                    result_count=len(response["locations"]),
                    excluded_count=excluded,
                    inside_tile_count=inside,
                )
                actions = discovery_budget.used - before
                store.db.execute(
                    "INSERT INTO google_discovery_events(tile_id,depth,actions,returned_count,local_count,new_count,new_local_count,stop_reason,observed_at) VALUES(?,?,?,?,?,?,?,?,?)",
                    (
                        tile["id"],
                        tile["depth"],
                        actions,
                        len(response["locations"]),
                        inside,
                        new_count,
                        new_local_count,
                        response["stop_reason"],
                        time.time(),
                    ),
                )
                for child, depth in children:
                    store.db.execute(
                        "UPDATE tiles SET yield_hint=? WHERE bounds=? AND depth=? AND status='pending'",
                        (new_local_count / max(1, actions), json.dumps(child), depth),
                    )
                if interrupted:
                    store.db.execute(
                        "UPDATE tiles SET status='pending' WHERE id=?", (tile["id"],)
                    )
                store.set_meta(
                    "google_discovery_actions",
                    (store.get_meta("google_discovery_actions") or 0)
                    + discovery_budget.used
                    - before,
                )
                reasons = store.get_meta("ui_stop_reasons") or {}
                reasons[response["stop_reason"]] = (
                    reasons.get(response["stop_reason"], 0) + 1
                )
                store.set_meta("ui_stop_reasons", reasons)
                warnings = set(store.get_meta("google_warnings") or []) | set(
                    response.get("warnings", [])
                )
                store.set_meta("google_warnings", sorted(warnings))
                counts = store.get_meta("google_capture_counts") or {}
                for source, count in response.get("capture_counts", {}).items():
                    counts[source] = counts.get(source, 0) + count
                store.set_meta("google_capture_counts", counts)
                if enrichment != "none":
                    for ident, place in rows:
                        store.ensure_job(
                            "details", ident, identity(place), ttl=cache_ttl
                        )
            if progress:
                progress(
                    {
                        "phase": "discovery",
                        "actions": discovery_budget.used,
                        "locations": store.count_locations(),
                        "pending": store.count_tiles("pending"),
                        "pending_tiles": store.count_tiles("pending"),
                        "pending_enrichment_jobs": store.count_jobs(requested_kinds),
                        "new_places": new_count,
                        "new_local_places": new_local_count,
                    }
                )
            await enrich_one()
        while enrichment_budget.remaining and await enrich_one():
            pass
    except Exception as exc:  # noqa: BLE001 - preserve durable output on unexpected UI drift
        error = (
            exc
            if isinstance(exc, (GoogleMapsError, TransportError))
            else GoogleMapsError(
                "Google Maps crawl failed (" + type(exc).__name__ + ")"
            )
        )
        # A transient failure can happen after several successful UI batches.
        # Preserve those records; leave the failed tile pending for resume.
        if reader.phase == "search" and reader.records:
            with store.transaction():
                for place in reader.records.values():
                    x, y = place["longitude"], place["latitude"]
                    if bounds.contains(x, y) and (mask is None or mask.contains(x, y)):
                        store._upsert(
                            place["id"], place, {"kind": "search", "partial_read": True}
                        )
    with store.transaction():
        store.set_meta(
            "google_discovery_actions",
            previous_discovery_actions + discovery_budget.used,
        )
        store.set_meta(
            "google_warnings",
            sorted(
                set(store.get_meta("google_warnings") or [])
                | set(getattr(reader, "warnings", []))
            ),
        )
        counts = store.get_meta("google_warning_counts") or {}
        for warning, count in getattr(reader, "warning_counts", {}).items():
            counts[warning] = counts.get(warning, 0) + count
        store.set_meta("google_warning_counts", counts)
    return snapshot(
        store,
        discovery_actions=discovery_budget.used,
        enrichment_actions=enrichment_budget.used,
        error=error,
    )


async def close_owned(*resources, timeout=10):
    """Attempt every cleanup even when an earlier resource has disconnected."""
    warnings = []
    for resource in resources:
        if resource is not None:
            try:
                async with asyncio.timeout(timeout):
                    await resource.close()
            except Exception as exc:  # noqa: BLE001 - don't mask a crawl failure or skip disconnect
                warnings.append(
                    "Google Maps cleanup failed (" + type(exc).__name__ + ")"
                )
    return warnings


async def search_browser(
    query,
    *,
    cdp_url="http://127.0.0.1:9339",
    province=None,
    country=None,
    region=None,
    state=None,
    scope="iran",
    bounds=None,
    max_requests=100,
    enrich_requests=50,
    enrichment="full",
    min_depth=None,
    max_depth=8,
    max_pages=3,
    max_scrolls=30,
    review_pages=20,
    photo_pages=20,
    max_reviews=0,
    max_photos=0,
    language="en",
    delay_seconds=3,
    cache_ttl=86400,
    retry_wait=90,
    fresh=False,
    checkpoint=None,
    state_dir=Path("var/google-crawls"),
    progress=None,
    note=None,
    retry_limited=False,
    discovery_order="yield",
    ranking="reputation",
    rating_smoothing=20,
    rating_prior=None,
    relevance_first=True,
    origin=None,
    distance_scale_km=5,
    nearby_distance_weight=0.4,
):
    from playwright.async_api import async_playwright

    from google_maps_browser import ActionBudget, GoogleMapsBrowser

    cdp_url = validate_cdp_url(cdp_url)
    config, policy, mask, bounds = prepare_options(
        query,
        province=province,
        country=country,
        region=region,
        state=state,
        bounds=bounds,
        scope=scope,
        min_depth=min_depth,
        max_depth=max_depth,
        max_requests=max_requests,
        enrich_requests=enrich_requests,
        enrichment=enrichment,
        max_pages=max_pages,
        max_scrolls=max_scrolls,
        review_pages=review_pages,
        photo_pages=photo_pages,
        max_reviews=max_reviews,
        max_photos=max_photos,
        language=language,
        delay_seconds=delay_seconds,
        cache_ttl=cache_ttl,
        retry_wait=retry_wait,
        fresh=fresh,
        retry_limited=retry_limited,
        discovery_order=discovery_order,
        ranking=ranking,
        rating_smoothing=rating_smoothing,
        rating_prior=rating_prior,
        relevance_first=relevance_first,
        origin=origin,
        distance_scale_km=distance_scale_km,
        nearby_distance_weight=nearby_distance_weight,
    )
    path = (
        Path(checkpoint)
        if checkpoint
        else Path(state_dir) / checkpoint_name(config, policy)
    )
    store = GoogleStore(path, config, fresh=fresh)
    discovery_budget, enrichment_budget = (
        ActionBudget(max_requests),
        ActionBudget(enrich_requests),
    )
    lane = rate = browser = page = reader = None
    result = None
    cleanup_warnings = []
    try:
        previous = store.get_meta("google_policy")
        if previous is not None and previous != policy:
            raise ValueError(
                "checkpoint belongs to a different Google Maps paging or language configuration"
            )
        store.set_meta("google_policy", policy)
        store.db.commit()
        if max_requests == 0 and (enrich_requests == 0 or enrichment == "none"):
            result = snapshot(store)
        else:
            # Share the operator-browser lock with Neshan; provider cooldowns are separate.
            lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", cdp_url)
            digest = hashlib.sha256(
                f"loopback:{urlsplit(cdp_url).port}".encode()
            ).hexdigest()[:16]
            rate = RateController(
                Path.home() / ".local/state/google-maps-cdp" / (digest + ".sqlite3"),
                delay_seconds,
                max_retries=0,
                max_wait=retry_wait,
                note=note,
                provider="Google Maps",
            )
            await rate.ready()
            async with async_playwright() as pw:
                try:
                    browser = await pw.chromium.connect_over_cdp(cdp_url, timeout=15000)
                    if len(browser.contexts) != 1:
                        raise GoogleMapsError(
                            "attached Chrome must expose exactly one browser context"
                        )
                    page = await browser.contexts[0].new_page()
                    reader = GoogleMapsBrowser(page, rate, language)
                    result = await collect(
                        store,
                        reader,
                        mask,
                        bounds,
                        discovery_budget,
                        enrichment_budget,
                        enrichment=enrichment,
                        cache_ttl=cache_ttl,
                        max_pages=max_pages,
                        max_scrolls=max_scrolls,
                        review_pages=review_pages,
                        photo_pages=photo_pages,
                        max_reviews=max_reviews,
                        max_photos=max_photos,
                        progress=progress,
                        retry_limited=retry_limited,
                        discovery_order=discovery_order,
                    )
                    result["transport"] = {
                        **rate.summary(),
                        "observed_data_responses_this_run": reader.network_reads,
                        "reused_detail_views_this_run": reader.reused_detail_views,
                        "budget_unit": "controlled UI action (navigation, scroll, tab, translation toggle, or comment expansion); assets are excluded",
                    }
                finally:
                    cleanup_warnings = await close_owned(reader, page, browser)
    except (GoogleMapsError, TransportError) as exc:
        result = snapshot(
            store,
            error=exc,
            discovery_actions=discovery_budget.used,
            enrichment_actions=enrichment_budget.used,
            transport=rate.summary() if rate else None,
        )
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001 - sanitize Playwright failures in partial output
        result = snapshot(
            store,
            discovery_actions=discovery_budget.used,
            enrichment_actions=enrichment_budget.used,
            error=GoogleMapsError(
                "Google Maps crawl failed (" + type(exc).__name__ + ")"
            ),
            transport=rate.summary() if rate else None,
        )
    finally:
        store.close()
        if rate:
            rate.close()
        if lane:
            lane.close()
    if cleanup_warnings:
        result["warnings"] = sorted(
            set(result.get("warnings", [])) | set(cleanup_warnings)
        )
        result.setdefault("error", cleanup_warnings[0])
        result["status"] = "partial_error"
    result.update(
        checkpoint=str(path), source="Google Maps website via attached Chrome CDP"
    )
    return rank_result(
        result,
        ranking=ranking,
        rating_smoothing=rating_smoothing,
        rating_prior=rating_prior,
        relevance_first=relevance_first,
        origin=origin,
        distance_scale_km=distance_scale_km,
        nearby_distance_weight=nearby_distance_weight,
    )


def build_parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query", nargs="?")
    p.add_argument("--cdp-url", default="http://127.0.0.1:9339")
    p.add_argument("--province")
    p.add_argument("--country", help="country name, ISO code, or all for worldwide")
    p.add_argument(
        "--region",
        "--state",
        dest="region",
        help="region/state/province name or code within the country",
    )
    p.add_argument("--list-countries", action="store_true")
    p.add_argument("--list-regions", action="store_true")
    p.add_argument(
        "--region-kind",
        choices=("main", "all", "admin1", "regional_group"),
        default="main",
        help="which regions to list; defaults to main regions",
    )
    p.add_argument("--list-provinces", action="store_true")
    p.add_argument(
        "--scope", choices=("iran", "country", "world", "bounds"), default="iran"
    )
    p.add_argument(
        "--bbox", nargs=4, type=float, metavar=("WEST", "SOUTH", "EAST", "NORTH")
    )
    p.add_argument(
        "--max-requests",
        type=int,
        default=100,
        help="discovery UI action budget; includes navigation and scrolling",
    )
    p.add_argument(
        "--enrich-requests",
        type=int,
        default=50,
        help="separate enrichment UI action budget",
    )
    p.add_argument("--enrichment", choices=("none", "details", "full"), default="full")
    p.add_argument("--min-depth", type=int)
    p.add_argument("--max-depth", type=int, default=8)
    p.add_argument(
        "--max-pages",
        type=int,
        default=3,
        help="maximum observed search batches per tile",
    )
    p.add_argument(
        "--max-scrolls", type=int, default=30, help="maximum scroll actions per tile"
    )
    p.add_argument(
        "--review-pages",
        type=int,
        default=20,
        help="bounded visible-review snapshots per enriched place",
    )
    p.add_argument(
        "--photo-pages",
        type=int,
        default=20,
        help="maximum gallery snapshots per place",
    )
    p.add_argument(
        "--max-reviews",
        type=int,
        default=0,
        help="review collection target per place; 0 means no item cap",
    )
    p.add_argument(
        "--max-photos",
        type=int,
        default=0,
        help="gallery collection target per place; 0 means no item cap",
    )
    p.add_argument("--language", choices=("en", "fa"), default="en")
    p.add_argument("--delay", type=float, default=3)
    p.add_argument("--retry-wait", type=float, default=90)
    p.add_argument("--cache-ttl", type=float, default=86400)
    p.add_argument("--state-dir", type=Path, default=Path("var/google-crawls"))
    p.add_argument("--checkpoint", type=Path)
    p.add_argument("--fresh", action="store_true")
    p.add_argument(
        "--retry-limited",
        action="store_true",
        help="retry only limited collections once this run, preserving cached data and complete jobs",
    )
    p.add_argument(
        "--discovery-order",
        choices=("yield", "breadth"),
        default="yield",
        help="prioritize promising sibling tiles or retain the original breadth order; neither prunes coverage",
    )
    p.add_argument(
        "--output", type=Path, help="write a protected JSON file; defaults to stdout"
    )
    add_ranking_arguments(p)
    return p


def write_output(output, data):
    """Replace a complete export atomically; keep the previous file on failure."""
    import os
    import tempfile

    output.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(prefix="." + output.name + ".", dir=output.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(data + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, output)
        directory = os.open(output.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    p = build_parser()
    args = p.parse_args()
    if args.list_countries or args.list_regions or args.list_provinces and args.country:
        try:
            catalog = (
                {"countries": list_countries()}
                if args.list_countries
                else {
                    "country": resolve_country(args.country or "Iran"),
                    "regions": list_regions(args.country or "Iran", args.region_kind),
                }
            )
        except ValueError as exc:
            p.error(str(exc))
        print(json.dumps(catalog, ensure_ascii=False, indent=2))
        return 0
    if args.list_provinces:
        print(json.dumps({"provinces": list_provinces()}, ensure_ascii=False, indent=2))
        return 0
    if not args.query:
        p.error("query is required")

    def progress(info):
        print(
            f"{info['phase']}_actions={info['actions']} locations={info['locations']} pending_tiles={info['pending_tiles']} pending_enrichment_jobs={info['pending_enrichment_jobs']}"
            + (
                f" new_places={info['new_places']} new_local_places={info['new_local_places']}"
                if info["phase"] == "discovery"
                else ""
            )
            + (
                f" resource={info['resource']} collected={info['collected']} stop_reason={info['stop_reason']}"
                if "resource" in info
                else ""
            ),
            file=sys.stderr,
        )

    options = vars(args).copy()
    output = options.pop("output")
    options.pop("list_provinces")
    options.pop("list_countries")
    options.pop("list_regions")
    options.pop("region_kind")
    bbox = options.pop("bbox")
    options["delay_seconds"] = options.pop("delay")
    try:
        options["bounds"] = Bounds(*bbox) if bbox else None
        result = asyncio.run(
            search_browser(
                **options, progress=progress, note=lambda x: print(x, file=sys.stderr)
            )
        )
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    try:
        data = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        if output:
            write_output(output, data)
        else:
            print(data)
    except (OSError, ValueError) as exc:
        print(
            "Google Maps output could not be saved (" + type(exc).__name__ + ")",
            file=sys.stderr,
        )
        return 1
    if result.get("error"):
        print("Partial results saved: " + result["error"], file=sys.stderr)
        return 2
    print(
        f"status={result['status']} locations={result['count']} pending_tiles={result['coverage']['pending_tiles']} pending_enrichment_jobs={result['enrichment']['pending_jobs']} limited_collections={result['enrichment']['limited_collections']} exhaustive=false",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
