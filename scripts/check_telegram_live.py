"""Real Chrome checks in three city rectangles using smaller diagnostic budgets."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from google_maps_search import search_browser
from telegram_app import CITIES, crawl_options

ROOT = Path(__file__).resolve().parent.parent


async def main():
    directory = ROOT / "var/health/telegram-live"
    directory.mkdir(parents=True, exist_ok=True)
    reports = []
    for city, query in [
        ("tehran", "برج میلاد"),
        ("dubai", "Dubai Mall"),
        ("istanbul", "Galata Tower"),
    ]:
        opts = crawl_options(city, query)
        opts.update(
            min_depth=0,
            max_depth=0,
            max_requests=8,
            enrich_requests=18,
            max_pages=1,
            max_scrolls=3,
            review_pages=1,
            photo_pages=1,
            max_reviews=3,
            max_photos=3,
        )

        def progress(data, city=city):
            print(city, data.get("phase"), data.get("locations"), flush=True)

        r = await search_browser(
            **opts,
            checkpoint=directory / (city + ".sqlite3"),
            progress=progress,
            note=lambda _: None,
        )
        (directory / (city + ".json")).write_text(
            json.dumps(r, ensure_ascii=False, indent=2)
        )
        west, south, east, north = CITIES[city]["bbox"]
        valid = all(
            west <= p["longitude"] <= east and south <= p["latitude"] <= north
            for p in r["locations"]
        )
        report = {
            "city": city,
            "query": query,
            "count": r["count"],
            "status": r["status"],
            "error": bool(r.get("error")),
            "within_city_rectangle": valid,
            "with_rating": sum(p.get("rating") is not None for p in r["locations"]),
            "with_phone": sum(bool(p.get("phone")) for p in r["locations"]),
            "reviews": sum(len(p.get("reviews", [])) for p in r["locations"]),
            "photos": sum(len(p.get("photos", [])) for p in r["locations"]),
        }
        reports.append(report)
        print(json.dumps(report, ensure_ascii=False), flush=True)
        (directory / "report.json").write_text(
            json.dumps(reports, ensure_ascii=False, indent=2)
        )
    assert all(
        r["count"] > 0 and not r["error"] and r["within_city_rectangle"]
        for r in reports
    ), reports


if __name__ == "__main__":
    asyncio.run(main())
