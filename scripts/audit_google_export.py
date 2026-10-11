"""Read-only integrity and yield audit of an existing Google Maps JSON export.

Writes aggregate diagnostics and a SQLite backup in a separate output directory.
Never resumes or modifies the input crawl or its export.
"""

import argparse
import hashlib
import json
import math
import sqlite3
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import pairwise
from pathlib import Path

from google_maps_fields import (
    image_key,
    merge_photos,
    normalize_hours,
    public_url,
    query_relevance,
)
from google_maps_ranking import rank_result
from neshan_regions import ProvinceMask
from neshan_search import Bounds


def audit(input_path, directory):
    raw = input_path.read_bytes()
    data = json.loads(
        raw,
        parse_constant=lambda value: (_ for _ in ()).throw(
            ValueError("Nonfinite JSON constant: " + value)
        ),
    )
    places = data["locations"]
    errors = []

    def check(ok, label):
        if not ok:
            errors.append(label)

    check(data["count"] == len(places), "export count mismatch")
    for key in ("id", "feature_id", "cid", "place_id"):
        values = [p[key] for p in places if p.get(key)]
        check(len(values) == len(set(values)), "duplicate place " + key)
    bounds = Bounds(**data["bounds"])
    mask = (
        ProvinceMask(data["province"]["slug"])
        if data.get("scope") == "province" and data.get("province", {}).get("slug")
        else None
    )
    collections = Counter()
    missing_reviews = []
    photos = []
    reviews = []
    review_facts = Counter()
    ambiguous_hours = Counter()
    incomplete_clock_labels = Counter()
    for p in places:
        title = p["title"]
        x, y = p["longitude"], p["latitude"]
        check(
            type(x) in (int, float)
            and type(y) in (int, float)
            and math.isfinite(x)
            and math.isfinite(y)
            and -180 <= x <= 180
            and -90 <= y <= 90,
            "invalid coordinates " + title,
        )
        check(
            bounds.contains(x, y) and (mask is None or mask.contains(x, y)),
            "out of area " + title,
        )
        check(p["id"] == p["feature_id"], "feature identity mismatch " + title)
        check(
            str(int(p["feature_id"].split(":")[1], 16)) == p["cid"],
            "CID mismatch " + title,
        )
        check(
            p["first_seen_at"] <= p["last_seen_at"],
            "reversed observation times " + title,
        )
        check(
            all(
                p["first_seen_at"] <= t <= p["last_seen_at"]
                for t in p.get("field_observed_at", {}).values()
            ),
            "field timestamp outside observation interval " + title,
        )
        check(
            all(public_url(p[k]) for k in ("map_url", "website") if p.get(k)),
            "invalid public place URL " + title,
        )
        for field, identity in (("reviews", "review_id"), ("photos", "photo_id")):
            items = p.get(field, [])
            keys = [v.get(identity) or image_key(v["url"]) for v in items]
            check(len(keys) == len(set(keys)), "duplicate " + field + " " + title)
            info = p.get("collections", {}).get(field, {})
            check(
                info.get("count") == len(items),
                "collection count mismatch " + field + " " + title,
            )
            check(
                info.get("status") != "pending",
                "pending collection " + field + " " + title,
            )
        for v in p.get("photos", []):
            check(public_url(v.get("url")), "invalid photo URL " + title)
            check(
                not v.get("place_cid") or str(v["place_cid"]) == p["cid"],
                "cross-place photo " + title,
            )
        for kind, info in p.get("collections", {}).items():
            collections[(kind, info["status"], info["stop_reason"])] += 1
        rv = p.get("reviews", [])
        ci = p["collections"]["reviews"]
        if p.get("rating_vote_count") and not rv:
            missing_reviews.append(
                {
                    "id": p["id"],
                    "title": title,
                    "expected_total": p["rating_vote_count"],
                    "status": ci["status"],
                    "reason": ci["stop_reason"],
                }
            )
        if ci.get("complete"):
            check(
                len(rv) >= ci.get("expected_total", 0),
                "false complete review IDs " + title,
            )
            check(
                not any(
                    v.get("text_truncated") or v.get("original_text_truncated")
                    for v in rv
                ),
                "false complete review text " + title,
            )
            check(
                not any(
                    v.get("translation_label")
                    and v.get("text")
                    and not v.get("original_text")
                    for v in rv
                ),
                "false complete original text " + title,
            )
        review_facts.update(
            {
                k: sum(bool(v.get(k)) for v in rv)
                for k in (
                    "original_text",
                    "translated_text",
                    "text_truncated",
                    "original_text_truncated",
                    "owner_response",
                    "photo_urls",
                    "detailed_ratings",
                    "author_is_local_guide",
                )
            }
        )
        for day in p.get("opening_intervals", []):
            for interval in day["intervals"]:
                if interval.get("opens") is None or interval.get("closes") is None:
                    ambiguous_hours[interval.get("label")] += 1
                    if interval.get("label") not in ("Closed", "Open 24 hours"):
                        incomplete_clock_labels[interval.get("label")] += 1
        photos.extend(p.get("photos", []))
        reviews.extend(rv)

    checkpoint = Path(data["checkpoint"])
    db = sqlite3.connect(f"file:{checkpoint.resolve()}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    check(
        db.execute("PRAGMA integrity_check").fetchone()[0] == "ok",
        "SQLite integrity failure",
    )
    meta = {
        r["key"]: json.loads(r["value"])
        for r in db.execute("SELECT key,value FROM meta")
    }
    stored = {
        r["key"]: json.loads(r["payload"])
        for r in db.execute("SELECT key,payload FROM locations")
    }
    check(set(stored) == {p["id"] for p in places}, "DB/export identity mismatch")
    for p in places:
        previous = stored[p["id"]]
        previous["photos"] = merge_photos(previous.get("photos", []))
        if "photos" in previous.get("collections", {}):
            previous["collections"]["photos"]["count"] = len(previous["photos"])
        # New exports derive repaired clocks and explain query matches without
        # changing when the source value was observed in a cached checkpoint.
        if "query_relevance" in p:
            previous["query_relevance"] = query_relevance(data["query"], previous)
            if "opening_intervals" in previous:
                previous["opening_intervals"] = normalize_hours(
                    previous["opening_intervals"]
                )
    if "ranking" in data:
        ranked = rank_result(
            {**data, "locations": list(stored.values())}, **data["ranking"]["policy"]
        )
        check(ranked["ranking"] == data["ranking"], "derived ranking metadata mismatch")
        check(
            [p["id"] for p in ranked["locations"]] == [p["id"] for p in places],
            "ranking order mismatch",
        )
        stored = {p["id"]: p for p in ranked["locations"]}
    for p in places:
        check(stored[p["id"]] == p, "DB/export payload mismatch " + p["title"])
    orphan_jobs = db.execute(
        "SELECT count(*) FROM jobs WHERE target NOT IN (SELECT key FROM locations)"
    ).fetchone()[0]
    check(orphan_jobs == 0, "orphan jobs")
    jobs = [
        dict(r)
        for r in db.execute(
            "SELECT kind,status,count(*) count FROM jobs GROUP BY kind,status"
        )
    ]
    tiles = [
        dict(r)
        for r in db.execute(
            "SELECT status,depth,count(*) count,coalesce(sum(new_location_count),0) new_locations,coalesce(sum(inside_tile_count),0) local_sightings FROM tiles GROUP BY status,depth"
        )
    ]
    depth_yield = [
        dict(r)
        for r in db.execute(
            "SELECT depth,count(*) tiles,coalesce(sum(new_location_count),0) new_locations,sum(result_count) returned_sightings FROM tiles WHERE result_count IS NOT NULL GROUP BY depth"
        )
    ]
    searched = [
        dict(r)
        for r in db.execute(
            "SELECT id,depth,observed_at,new_location_count,inside_tile_count,result_count FROM tiles WHERE result_count IS NOT NULL ORDER BY observed_at"
        )
    ]
    last_tile = max(t["observed_at"] for t in searched)
    drain = [
        dict(r)
        for r in db.execute(
            "SELECT kind,target,completed_at FROM jobs WHERE completed_at>? ORDER BY completed_at",
            (last_tile,),
        )
    ]
    gaps = defaultdict(list)
    for before, after in pairwise(drain):
        gaps[after["kind"]].append(after["completed_at"] - before["completed_at"])
    timings = {
        kind: {
            "jobs": sum(j["kind"] == kind for j in drain),
            "sum_completion_gaps_seconds": round(sum(values), 2),
            "median_completion_gap_seconds": round(statistics.median(values), 2),
            "max_completion_gap_seconds": round(max(values), 2),
        }
        for kind, values in gaps.items()
    }
    directory.mkdir(parents=True, exist_ok=True)
    backup = sqlite3.connect(directory / "checkpoint-snapshot.sqlite3")
    db.backup(backup)
    backup.close()
    db.close()
    coverage = data["coverage"]
    expected = sum(p.get("rating_vote_count") or 0 for p in places)
    report = {
        "input": str(input_path),
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "checkpoint": str(checkpoint),
        "integrity_errors": errors,
        "provider": data["provider"],
        "query": data["query"],
        "province": data.get("province"),
        "status": data["status"],
        "places": len(places),
        "coverage": coverage,
        "enrichment": data["enrichment"],
        "quality": data["quality"],
        "warnings": data["warnings"],
        "transport": data["transport"],
        "jobs": jobs,
        "tiles_by_status_depth": tiles,
        "discovery_yield_by_depth": depth_yield,
        "discovery_timeline": searched,
        "collection_outcomes": [
            {"kind": k, "status": s, "stop_reason": r, "places": n}
            for (k, s, r), n in sorted(collections.items())
        ],
        "data_counts": {
            "photos": len(photos),
            "videos": sum(v.get("media_type") == "video" for v in photos),
            "reviews": len(reviews),
            "displayed_ratings_total": expected,
            "review_id_coverage_ratio": len(reviews) / expected if expected else None,
            "review_facts": dict(review_facts),
        },
        "missing_review_places": missing_reviews,
        "categories": dict(Counter(p["category"] for p in places)),
        "incomplete_clock_interval_labels": dict(incomplete_clock_labels),
        "all_unparsed_hour_labels": dict(ambiguous_hours),
        "post_discovery_completion_gaps": timings,
        "post_discovery_gap_caveat": "Completion gaps are estimates, not independently instrumented action timings; the first post-discovery job gap is excluded.",
        "started_at_utc": datetime.fromtimestamp(
            meta["started_at"], timezone.utc
        ).isoformat(),
        "last_checkpoint_update_utc": datetime.fromtimestamp(
            meta["updated_at"], timezone.utc
        ).isoformat(),
        "checkpoint_duration_seconds": round(
            meta["updated_at"] - meta["started_at"], 2
        ),
        "outside_tile_sighting_ratio": coverage["outside_requested_tile"]
        / coverage["returned_items"],
        "outside_area_sighting_ratio": coverage["outside_area_results_discarded"]
        / coverage["returned_items"],
        "field_clock_interval_gap_count": sum(incomplete_clock_labels.values()),
        "notes": [
            "Sightings are repeat observations, not unique locations.",
            "No semantic relevance guarantee is inferred from the source category.",
            "Complete enrichment jobs may contain limited or unavailable collections.",
        ],
    }
    (directory / "audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    )
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "places",
                    "status",
                    "integrity_errors",
                    "data_counts",
                    "field_clock_interval_gap_count",
                    "checkpoint_duration_seconds",
                )
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument(
        "--directory", type=Path, default=Path("var/health/google-export-audit")
    )
    options = parser.parse_args()
    audit(options.input, options.directory)
