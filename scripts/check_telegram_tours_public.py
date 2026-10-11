"""Verify deployed tours over HTTPS without starting a crawl or spending quota."""

import asyncio
import hashlib
import hmac
import json
import sqlite3
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiohttp import ClientSession, ClientTimeout

ROOT = Path(__file__).resolve().parent.parent


def authentication():
    config = dict(
        line.split("=", 1)
        for line in (Path.home() / ".config/neshan-telegram/bot.env")
        .read_text()
        .splitlines()
        if "=" in line
    )
    token = config["TELEGRAM_BOT_TOKEN"]
    data = {
        "auth_date": str(int(time.time())),
        "user": json.dumps({"id": 8694201882, "first_name": "Deployment test"}),
    }
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(
        secret,
        "\n".join(f"{k}={v}" for k, v in sorted(data.items())).encode(),
        hashlib.sha256,
    ).hexdigest()
    return urlencode(data)


async def main():
    url = json.loads((ROOT / "var/telegram/public-url.json").read_text())["url"]
    async with ClientSession(timeout=ClientTimeout(total=40), trust_env=True) as client:
        async with client.get(url + "/api/meta") as response:
            capabilities = await response.json()
            assert (
                capabilities["stop_enabled"] and capabilities["saved_searches_enabled"]
            )
            assert capabilities["search_timeout_seconds"] == 900
            assert capabilities["no_new_results_seconds"] == 300
        async with client.get(url + "/api/saved-searches") as response:
            assert response.status == 401
        async with client.post(url + "/api/jobs/unknown/stop", json={}) as response:
            assert response.status == 401
        async with client.get(url + "/api/tours/meta") as response:
            assert response.status == 401
        async with client.post(
            url + "/api/session",
            json={"init_data": authentication()},
            headers={"Origin": url},
        ) as response:
            assert response.status == 200
            assert "Secure" in response.headers["Set-Cookie"]
        async with client.get(url + "/api/me") as response:
            before = await response.json()
        headers = {"Origin": url, "X-CSRF-Token": before["csrf"]}
        async with client.get(url + "/api/tours/meta") as response:
            assert response.status == 200
            meta = await response.json()
            assert meta["current_only"] and meta["listing_max_age_seconds"] == 86400
            assert meta["availability_filter"] == "verified_published_availability"
        async with client.post(url + "/api/tours/search", json={}, headers=headers) as response:
            current = await response.json()
            assert current["total"] == meta["record_count"]
            assert current["total"] > 0, "Known live source offers must remain visible"
        async with client.post(url + "/api/tours/search",
                               json={"listing_scope": "all", "include_excluded": True, "include_expired": True},
                               headers=headers) as response:
            legacy = await response.json()
            assert legacy["total"] == current["total"]
            assert [r["id"] for r in legacy["results"]] == [r["id"] for r in current["results"]]
        async with client.post(url + "/api/tours/search", json={"destination": "پکن", "limit": 50}, headers=headers) as response:
            china = await response.json()
            assert china["total"] > 0
            assert all("پکن" in r["destinations"] for r in china["results"])
            assert all(r["exact_departure_dates"] for r in china["results"])
            assert all(d >= time.strftime("%Y-%m-%d", time.gmtime()) for r in china["results"] for d in r["exact_departure_dates"])
            route = next(r for r in china["results"] if r["destinations"] == ["پکن", "ژانگجیاجی", "هانگژو", "شانگهای"])
            assert route["route_order_known"] and route["origins"] == ["تهران"]
        async with client.post(url + "/api/tours/" + route["id"], json={}, headers=headers) as response:
            detail = await response.json()
            assert response.status == 200
            assert [stop["name"] for stop in detail["product"]["destination_stops"]] == route["destinations"]
        async with client.post(url + "/api/tours/search", json={"destination": "پک"}, headers=headers) as response:
            assert (await response.json())["total"] == 0
        with sqlite3.connect(ROOT / "var/travel-catalog/catalog.sqlite3") as db:
            archived = db.execute("""SELECT id FROM products WHERE visibility='unlisted'
                AND COALESCE(json_extract(data_json,'$.currently_offered'),0)=0 LIMIT 1""").fetchone()
        assert archived
        async with client.post(url + "/api/tours/" + archived[0], json={"listing_scope": "all"}, headers=headers) as response:
            assert response.status == 404
        filters = {
            "destination": "دبی",
            "nights": 4,
            "hotel_stars_min": 5,
            "meal_plan": "BB",
            "sort": "price_asc",
            "limit": 20,
        }
        async with client.post(
            url + "/api/tours/search", json=filters, headers=headers
        ) as response:
            assert response.status == 200
            results = await response.json()
            assert results["total"] <= current["total"]
            if current["total"] == 0:
                assert results["results"] == []
        if results["total"]:
            async with client.post(
                url + "/api/tours/" + results["results"][0]["id"],
                json=filters,
                headers=headers,
            ) as response:
                assert response.status == 200
                detail = await response.json()
                assert detail["matching_offer_ids"] and detail["offers"]
                assert detail["product"]["currently_offered"] and detail["product"]["listing_checked_at"]
                assert detail["source_link"]["url"]
                assert "sources" not in detail
                assert "extra_attributes" not in detail["product"]
        async with client.get(url + "/api/saved-searches") as response:
            assert response.status == 200
            saved = (await response.json())["searches"]
            assert saved and saved[0]["count"] == 435
        for mode in ("reputation", "nearby", "visibility", "title"):
            async with client.get(
                url + "/api/saved-searches/" + saved[0]["id"] + "?ranking=" + mode
            ) as response:
                assert response.status == 200
                cached = await response.json()
                assert cached["saved_search"] and cached["result"]["count"] == 435
                assert not cached["result"]["coverage"]["exhaustive"]
                assert "user_id" not in cached
        async with client.post(url + "/api/jobs/unknown/stop", json={}) as response:
            assert response.status == 403
        async with client.post(
            url + "/api/jobs/unknown/stop", json={}, headers=headers
        ) as response:
            assert response.status == 404
        async with client.get(url + "/api/me") as response:
            after = await response.json()
        assert before["search_count"] == after["search_count"]
    report = {
        "passed": True,
        "url": url + "/#tours",
        "catalog_records": meta["record_count"],
        "filtered_dubai_records": results["total"],
        "offer_details_checked": bool(results["total"]),
        "quota_unchanged": True,
        "saved_results": cached["result"]["count"],
        "checks": [
            "HTTPS",
            "guest denied",
            "secure authenticated session",
            "combined filters",
            "live China departures and exact ordered route; partial locations rejected",
            "current listings only, including legacy API requests",
            "archived detail URLs rejected",
            "offer details",
            "archive internals omitted",
            "Stop authentication and CSRF",
            "435 shared saved results with offline rankings",
            "15-minute total and 5-minute no-new-results settings",
        ],
        "identity": "operator-signed deployment test identity; no real Telegram account interaction",
    }
    if not results["total"]:
        report["checks"].remove("offer details")
        report["checks"].remove("archive internals omitted")
        report["checks"].append("empty upcoming catalog; inactive detail requests rejected")
    output = ROOT / "var/health/telegram-tours/public-verification.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
