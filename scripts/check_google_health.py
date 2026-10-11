"""Bounded live integrity check; uses an isolated checkpoint and owned pages.

Run from the project root: .venv/bin/python scripts/check_google_health.py
This performs public Google Maps UI reads, then verifies a cached HTTP export.
"""

import asyncio
import json
from pathlib import Path

from aiohttp.test_utils import TestClient, TestServer
from playwright.async_api import async_playwright

from google_maps_api import create_app
from google_maps_enrichment import overview_fields, review_snapshot
from google_maps_search import search_browser, write_output
from neshan_search import Bounds

DIRECTORY = Path("var/health/google")
QUERY = "داروخانه شبانه روزی فارابی تهران"
BBOX = [51.37, 35.67, 51.42, 35.72]


async def browser_pages():
    async with async_playwright() as pw:
        browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9339")
        try:
            return [page.url for context in browser.contexts for page in context.pages]
        finally:
            await browser.close()


def validate(result):
    json.dumps(result, allow_nan=False)
    assert result["count"] == len(result["locations"])
    assert result["count"] > 0 and not result.get("error"), result.get("error")
    assert len({p["id"] for p in result["locations"]}) == result["count"]
    for p in result["locations"]:
        assert Bounds(*BBOX).contains(p["longitude"], p["latitude"])
        for kind, key in (("photos", "photo_id"), ("reviews", "review_id")):
            ids = [item[key] for item in p.get(kind, []) if item.get(key)]
            assert len(ids) == len(set(ids)), kind
            if kind in p.get("collections", {}):
                assert p["collections"][kind]["count"] == len(p.get(kind, []))
        assert p["first_seen_at"] <= p["last_seen_at"]
        assert all(
            p["first_seen_at"] <= t <= p["last_seen_at"]
            for t in p["field_observed_at"].values()
        )


async def dom_check():
    async with async_playwright() as pw:
        browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9339")
        page = await browser.contexts[0].new_page()
        try:
            await page.set_content("""<main><button data-item-id="oloc" aria-label="Plus code: P9CX+23 Tehran"></button>
            <a data-item-id="authority" href="https://example.com">Website</a>
            <div data-review-id="fixture"><div class="d4r55">Public reviewer</div>
            <div class="RfnDt">راهنمای محلی · ۲۰ نظر</div><span class="kvMYJc" aria-label="۵ ستاره"></span>
            <span class="wiI7pd" lang="fa">نظر اصلی</span><span class="rsqaWe">یک ماه پیش</span>
            <button>بیشتر</button><div class="CDe7pd">Owner reply</div></div></main>""")
            review = (await review_snapshot(page))[0]
            assert review["rating"] == 5 and review["text_truncated"]
            assert (
                review["original_text"] == "نظر اصلی"
                and review["author_is_local_guide"]
            )
            assert review["owner_response"]["rendered_text"] == "Owner reply"
            overview = await overview_fields(page)
            assert overview["plus_code"] == "P9CX+23"
            assert overview["business_links"][0]["url"] == "https://example.com"
        finally:
            await page.close()
            await browser.close()


async def main():
    before = await browser_pages()
    await dom_check()
    options = {
        "scope": "bounds",
        "bounds": Bounds(*BBOX),
        "min_depth": 0,
        "max_depth": 0,
        "max_pages": 1,
        "enrichment": "full",
        "photo_pages": 5,
        "review_pages": 12,
        "state_dir": DIRECTORY / "checkpoints",
        "retry_wait": 0,
    }
    first = await search_browser(
        QUERY, max_requests=1, enrich_requests=12, fresh=True, **options
    )
    validate(first)
    write_output(
        DIRECTORY / "cutoff.json", json.dumps(first, ensure_ascii=False, indent=2)
    )
    print(
        json.dumps(
            {
                "stage": "cutoff",
                "count": first["count"],
                "status": first["status"],
                "pending_jobs": first["enrichment"]["pending_jobs"],
            }
        ),
        flush=True,
    )
    assert first["enrichment"]["pending_jobs"] > 0
    resumed = await search_browser(
        QUERY, max_requests=0, enrich_requests=100, **options
    )
    validate(resumed)
    write_output(
        DIRECTORY / "resumed.json", json.dumps(resumed, ensure_ascii=False, indent=2)
    )
    assert resumed["coverage"]["discovery_actions_this_run"] == 0
    assert resumed["enrichment"]["pending_jobs"] == 0
    assert resumed["enrichment"]["failed_jobs"] == 0
    ids = {p["id"] for p in first["locations"]}
    assert ids <= {p["id"] for p in resumed["locations"]}
    client = TestClient(TestServer(create_app(state_dir=DIRECTORY / "checkpoints")))
    await client.start_server()
    try:
        health = await client.get("/healthz")
        assert health.status == 200
        response = await client.post(
            "/search",
            json={
                "query": QUERY,
                "scope": "bounds",
                "bbox": BBOX,
                "min_depth": 0,
                "max_depth": 0,
                "max_pages": 1,
                "max_requests": 0,
                "enrich_requests": 0,
            },
        )
        assert response.status == 200
        exported = await response.json()
        validate(exported)
        assert exported["locations"] == resumed["locations"]
    finally:
        await client.close()
    after = await browser_pages()
    assert before == after, "operator pages changed or an owned page leaked"
    summary = {
        "stage": "resumed",
        "count": resumed["count"],
        "status": resumed["status"],
        "enrichment_actions": resumed["enrichment"]["actions_this_run"],
        "operator_pages_preserved": True,
        "dom_fixture": "passed",
        "http_health": 200,
        "http_export": 200,
        "places": [
            {
                "title": p["title"],
                "reviews": len(p.get("reviews", [])),
                "photos": len(p.get("photos", [])),
                "collections": {
                    k: v["status"] for k, v in p.get("collections", {}).items()
                },
            }
            for p in resumed["locations"]
        ],
    }
    write_output(
        DIRECTORY / "live-summary.json",
        json.dumps(summary, ensure_ascii=False, indent=2),
    )
    print(json.dumps(summary, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
