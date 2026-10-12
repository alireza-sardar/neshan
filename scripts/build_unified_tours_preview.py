"""Save bounded, sanitized fixtures from the real read-only v2 query service."""
import argparse
import asyncio
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from travel_crawlers.search_v2 import DetailFilters, SearchFilters, UnifiedTours
from travel_crawlers.agencies.tahagasht.quotes import LiveQuotes

RESULT_KEYS = (
    "result_id", "tour_id", "offer_id", "agency", "title", "image", "trip_kind",
    "route", "date", "dates", "duration", "transport_modes", "hotel", "hotels",
    "meal_plan", "meal_plans", "price", "availability", "match", "freshness",
    "capabilities", "source_url", "matches_filters", "quote_inputs", "offer_ids",
)
DETAIL_KEYS = ("agency", "source_url", "preselected_offer_id", "matching_offer_ids",
               "itinerary_days", "services", "hotels", "catalog_version")


def result_public(row):
    return {key: copy.deepcopy(row[key]) for key in RESULT_KEYS if key in row}


def detail_public(detail):
    result = {key: copy.deepcopy(detail[key]) for key in DETAIL_KEYS if key in detail}
    result["offers"] = [result_public(row) for row in detail["offers"][:12]]
    return result


async def build(catalog, archive):
    service = UnifiedTours(catalog, quotes=LiveQuotes(archive_db=archive, persist=False))
    meta = await service.meta()
    selected = []
    seen = set()

    async def include(filters, cap):
        response = await service.search(filters)
        count = 0
        for row in response["results"]:
            if row["result_id"] not in seen and count < cap:
                selected.append(result_public(row))
                seen.add(row["result_id"])
                count += 1

    await include(SearchFilters(agency_ids=["dalahoo"], limit=30), 25)
    await include(SearchFilters(agency_ids=["tahagasht"], limit=30), 25)
    await include(SearchFilters(agency_ids=["dalahoo"], availability=["limited"], limit=10), 3)
    await include(SearchFilters(agency_ids=["tahagasht"], sort="price_asc", limit=10), 3)
    await include(SearchFilters(agency_ids=["tahagasht"], sort="departure", limit=10), 2)
    selected = selected[:58]
    unknown_dates = await service.search(SearchFilters(agency_ids=["tahagasht"], date_from="2099-01-01",
                                                       include_on_request_dates=False, match_mode="relaxed", limit=10))
    unknown_sample = [result_public(row) for row in unknown_dates["results"]
                      if row["date"]["kind"] == "unknown" and row["result_id"] not in seen][:2]
    if len(unknown_sample) != 2:
        raise RuntimeError("Current catalog has fewer than two sampled unknown-date offers")
    selected[-2:] = unknown_sample
    details = {}
    for row in selected:
        tour_id = row["tour_id"]
        if tour_id not in details:
            detail = await service.detail(tour_id, DetailFilters(offer_id=row["offer_id"]))
            if detail:
                details[tour_id] = detail_public(detail)

    places = (await service.places('', limit=50))["items"]
    search = {"results": selected, "total": len(selected), "next_cursor": None,
              "agency_counts": {a: sum(r["agency"]["id"] == a for r in selected)
                                for a in ("tahagasht", "dalahoo")},
              "facets": meta["facets"], "applied": SearchFilters().model_dump(mode="json"),
              "warnings": [], "catalog_version": meta["catalog_version"]}
    unknown = next(r for r in selected if r["route"]["origin"]["city"] is None)
    known = next(r for r in selected if r["route"]["origin"]["city"] is not None)
    relaxed = copy.deepcopy(unknown)
    relaxed["match"] = {"score": 0.5, "matched": [], "unknown": ["origin_city"], "relaxed": True}
    strict = copy.deepcopy(known)
    strict["match"] = {"score": 1.0, "matched": ["origin_city"], "unknown": [], "relaxed": False}

    def one(row):
        return {**search, "results": [row], "total": 1, "next_cursor": None}

    return {"generated_at": datetime.now(timezone.utc).isoformat(), "meta": meta,
            "places": places, "search": search, "details": details,
            "states": {"empty": {**search, "results": [], "total": 0, "next_cursor": None},
                       "partial_failure": {"agency_id": "dalahoo", "code": "unavailable"},
                       "stale_agency": {"id": "dalahoo", "stale": True},
                       "relaxed_unknown": one(relaxed), "strict": one(strict),
                       "pagination": {**search, "results": selected[:20], "next_cursor": "20"},
                       "catalog_changed": {"status": 409, "code": "catalog_changed", "message": "نتایج به‌روز شد"},
                       "projection_rebuild_needed": {"status": 503, "code": "projection_rebuild_needed", "message": "Projection rebuild needed"},
                       "network_error": {"message": "ارتباط برقرار نشد. دوباره تلاش کنید."}}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    fixture = asyncio.run(build(args.catalog, args.archive))
    args.output.write_text(json.dumps(fixture, ensure_ascii=False, separators=(",", ":")) + "\n")
    print("offers", fixture["search"]["total"], "agencies", fixture["search"]["agency_counts"],
          "bytes", args.output.stat().st_size)


if __name__ == "__main__":
    main()
