"""Explainable product rankings from public Maps facts; no private Google scores."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from google_maps_fields import query_relevance

MODES = ("reputation", "visibility", "nearby", "title")
RELEVANCE_ORDER = ("direct_evidence", "mixed_evidence", "source_search_match_only")


def ranking_options(
    *,
    ranking="reputation",
    rating_smoothing=20,
    rating_prior=None,
    relevance_first=True,
    origin=None,
    distance_scale_km=5,
    nearby_distance_weight=0.4,
):
    if not isinstance(ranking, str) or ranking not in MODES:
        raise ValueError("ranking must be reputation, visibility, nearby, or title")
    if type(relevance_first) is not bool:
        raise ValueError("relevance_first must be a boolean")
    for name, value, low, high in (
        ("rating_smoothing", rating_smoothing, 0.01, 1000000),
        ("distance_scale_km", distance_scale_km, 0.01, 20000),
        ("nearby_distance_weight", nearby_distance_weight, 0, 1),
    ):
        if (
            type(value) not in (int, float)
            or not low <= value <= high
            or not math.isfinite(value)
        ):
            raise ValueError(f"{name} must be finite and between {low} and {high}")
    if rating_prior is not None and (
        type(rating_prior) not in (int, float)
        or not 1 <= rating_prior <= 5
        or not math.isfinite(rating_prior)
    ):
        raise ValueError("rating_prior must be null or a finite rating between 1 and 5")
    if origin is not None:
        if (
            not isinstance(origin, (list, tuple))
            or len(origin) != 2
            or any(type(v) not in (int, float) for v in origin)
            or not -90 <= origin[0] <= 90
            or not -180 <= origin[1] <= 180
            or any(not math.isfinite(v) for v in origin)
        ):
            raise ValueError(
                "origin must contain [latitude, longitude] in valid ranges"
            )
        origin = list(origin)
    if ranking == "nearby" and origin is None:
        raise ValueError("nearby ranking requires origin [latitude, longitude]")
    return {
        "ranking": ranking,
        "rating_smoothing": rating_smoothing,
        "rating_prior": rating_prior,
        "relevance_first": relevance_first,
        "origin": origin,
        "distance_scale_km": distance_scale_km,
        "nearby_distance_weight": nearby_distance_weight,
    }


def usable_count(place):
    count = place.get("rating_vote_count")
    if type(count) is not int or count <= 0:
        return False
    try:
        return math.isfinite(float(count))
    except OverflowError:
        return False


def usable_rating(place):
    rating, count = place.get("rating"), place.get("rating_vote_count")
    valid = (
        type(rating) in (int, float)
        and 1 <= rating <= 5
        and math.isfinite(rating)
        and usable_count(place)
    )
    if not valid:
        return False
    try:
        return math.isfinite(rating * count)
    except OverflowError:
        return False


def distance_km(origin, latitude, longitude):
    if origin is None or (
        type(latitude) not in (int, float)
        or type(longitude) not in (int, float)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
        or not math.isfinite(latitude)
        or not math.isfinite(longitude)
    ):
        return None
    lat1, lng1, lat2, lng2 = map(math.radians, (*origin, latitude, longitude))
    a = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 6371.0088 * 2 * math.asin(math.sqrt(max(0, min(1, a))))


def rank_result(result, **options):
    """Return a derived export; preserve source fields, provenance and every ID."""
    policy = ranking_options(**options)
    if (
        not isinstance(result, dict)
        or result.get("provider") != "google_maps"
        or not isinstance(result.get("locations"), list)
        or not isinstance(result.get("query"), str)
    ):
        raise ValueError("input must be a Google Maps export with query and locations")
    places = [dict(p) for p in result["locations"] if isinstance(p, dict)]
    if len(places) != len(result["locations"]) or any(
        not isinstance(p.get("id"), str) or not p["id"] for p in places
    ):
        raise ValueError("every place must have a nonempty string id")
    if (
        len({p["id"] for p in places}) != len(places)
        or type(result.get("count", len(places))) is not int
        or result.get("count", len(places)) != len(places)
    ):
        raise ValueError("input count or unique place identities are inconsistent")
    rated = [p for p in places if usable_rating(p)]
    count = sum(p["rating_vote_count"] for p in rated)
    try:
        prior = policy["rating_prior"]
        if prior is None and count:
            prior = (
                math.fsum(p["rating"] * p["rating_vote_count"] for p in rated) / count
            )
    except (OverflowError, ValueError) as exc:
        raise ValueError("rating counts exceeded the supported numeric range") from exc
    mode, m = policy["ranking"], policy["rating_smoothing"]
    for p in places:
        p["query_relevance"] = query_relevance(result["query"], p)
        n, r = p.get("rating_vote_count"), p.get("rating")
        valid = usable_rating(p)
        count_known = usable_count(p)
        weight = n / (n + m) if valid else None
        adjusted = weight * r + (1 - weight) * prior if valid else None
        distance = distance_km(policy["origin"], p.get("latitude"), p.get("longitude"))
        proximity = (
            math.exp(-distance / policy["distance_scale_km"])
            if distance is not None
            else None
        )
        group = "rated" if valid or mode == "visibility" and count_known else "unrated"
        score = (
            adjusted
            if mode == "reputation"
            else n
            if mode == "visibility" and count_known
            else None
        )
        if mode == "nearby":
            if valid and distance is None:
                group = "missing_coordinates"
            w = policy["nearby_distance_weight"]
            score = (
                100 * ((1 - w) * adjusted / 5 + w * proximity)
                if valid and proximity is not None
                else None
            )
        p["ranking"] = {
            "position": None,
            "rank": None,
            "group": group,
            "score": score,
            "score_scale": "0–5"
            if mode == "reputation"
            else "rating_count"
            if mode == "visibility"
            else "0–100"
            if mode == "nearby"
            else None,
            "adjusted_rating": adjusted,
            "rating_available": valid,
            "rating_weight": weight,
            "rating_count": n if type(n) is int and n >= 0 else None,
            "evidence_volume": "high"
            if count_known and n >= 100
            else "moderate"
            if count_known and n >= 20
            else "low"
            if count_known
            else "unavailable",
            "distance_km": distance,
            "proximity_score": proximity,
            "relevance_status": p["query_relevance"]["status"],
            "relevance_score": p["query_relevance"]["score"],
            "reason": "Derived from public rating/count."
            if valid
            else "No usable rating and positive rating count; quality score is unknown.",
        }
        if group == "missing_coordinates":
            p["ranking"]["reason"] = (
                "Rating is available but valid coordinates are missing; nearby score is unknown."
            )
        if mode == "visibility" and count_known and not valid:
            p["ranking"]["reason"] = (
                "Derived from public rating count; aggregate quality is unavailable."
            )

    def ordering(p):
        title = (str(p.get("title") or "").casefold(), p["id"])
        if mode == "title":
            return title
        info = p["ranking"]
        group = {"rated": 0, "missing_coordinates": 1, "unrated": 2}[info["group"]]
        relevance = (
            RELEVANCE_ORDER.index(info["relevance_status"])
            if policy["relevance_first"]
            else 0
        )
        return (
            group,
            relevance,
            -(info["score"] or 0),
            -(info["adjusted_rating"] or 0),
            -(info["rating_count"] or 0),
            info["distance_km"]
            if mode == "nearby" and info["distance_km"] is not None
            else math.inf,
            *title,
        )

    places.sort(key=ordering)
    rank = 0
    for position, p in enumerate(places, 1):
        p["ranking"]["position"] = position
        if mode != "title" and p["ranking"]["score"] is not None:
            rank += 1
            p["ranking"]["rank"] = rank
    return {
        **result,
        "count": len(places),
        "locations": places,
        "ranking": {
            "version": 1,
            "mode": mode,
            "score_source": "product_derived_from_public_maps_data",
            "is_google_ranking_score": False,
            "policy": policy,
            "prior_rating_used": prior,
            "prior_source": "configured"
            if policy["rating_prior"] is not None
            else "rating_count_weighted_mean_of_rated_candidates"
            if rated
            else "unavailable",
            "comparison_places": len(rated),
            "comparison_rating_count": count,
            "evidence_volume_thresholds": {"moderate": 20, "high": 100},
            "groups": {
                g: sum(p["ranking"]["group"] == g for p in places)
                for g in ("rated", "missing_coordinates", "unrated")
            },
            "relevance_order": list(RELEVANCE_ORDER)
            if policy["relevance_first"] and mode != "title"
            else [],
            "unrated_separate": mode != "title",
            "formula": "(n * R + m * C) / (n + m)"
            if mode == "reputation"
            else "rating_vote_count"
            if mode == "visibility"
            else "100 * ((1 - w) * adjusted_rating / 5 + w * exp(-distance_km / distance_scale_km))"
            if mode == "nearby"
            else "title, id",
            "limitations": [
                "Scores are product heuristics, not Google's private ranking or analytics.",
                "Relevance groups are unverified; review counts measure review visibility, not visitors or sales.",
                "Rating weight and evidence volume describe sample size, not statistical certainty or review authenticity.",
                "The automatic prior depends on this candidate set and can change as discovery grows.",
                "Popular Times, captured media counts and missing fields do not determine quality scores.",
                "Nearby distance is straight-line great-circle distance, not travel distance or time.",
            ],
        },
    }


def add_ranking_arguments(parser):
    parser.add_argument("--ranking", choices=MODES, default="reputation")
    parser.add_argument(
        "--rating-smoothing",
        type=float,
        default=20,
        help="prior weight m; larger values shrink sparse ratings more",
    )
    parser.add_argument(
        "--rating-prior",
        type=float,
        help="fixed prior C (1–5); default is the candidate set's weighted mean",
    )
    parser.add_argument(
        "--no-relevance-first",
        dest="relevance_first",
        action="store_false",
        help="sort by score across all relevance groups",
    )
    parser.add_argument(
        "--origin",
        type=float,
        nargs=2,
        metavar=("LAT", "LON"),
        help="ranking reference [latitude, longitude]; required for nearby",
    )
    parser.add_argument(
        "--distance-scale-km",
        type=float,
        default=5,
        help="nearby proximity decay scale",
    )
    parser.add_argument(
        "--nearby-distance-weight",
        type=float,
        default=0.4,
        help="nearby distance weight 0–1; the remainder weights adjusted rating",
    )


def main():
    parser = argparse.ArgumentParser(
        description="Rank a saved Google Maps export without browser or network access"
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    add_ranking_arguments(parser)
    args = vars(parser.parse_args())
    source, output = args.pop("input"), args.pop("output")
    if output and output.resolve() == source.resolve():
        parser.error("choose a separate output path to preserve the source export")
    try:
        data = json.loads(
            source.read_text(),
            parse_constant=lambda _: (_ for _ in ()).throw(
                ValueError("nonfinite JSON input")
            ),
        )
        ranked = rank_result(data, **args)
        rendered = json.dumps(ranked, ensure_ascii=False, indent=2, allow_nan=False)
        if output:
            from google_maps_search import write_output

            write_output(output, rendered)
        else:
            print(rendered)
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        print("Ranking failed: " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
