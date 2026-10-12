"""Tahagasht implementation of the shared contract, backed by its CDP archive."""

import argparse
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

from travel_crawlers.base import BaseTravelCrawler
from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.domain import (
    AgencyIdentity,
    CrawlerCapabilities,
    RawTourObservation,
    QuoteResult,
    TourReference,
)
from travel_crawlers.normalization import stable_id, text_key

from .config import DEFAULT_DB, ORIGIN, SLUG
from .normalize import normalize_observation


class TahagashtCrawler(BaseTravelCrawler):
    normalizer_version = "tahagasht-1.12"

    def __init__(self, archive_db=DEFAULT_DB, cdp_url=DEFAULT_CDP_URL):
        self.archive_db = Path(archive_db).expanduser().resolve()
        self.cdp_url = validate_cdp_url(cdp_url)

    @property
    def agency(self):
        return AgencyIdentity(id=SLUG, slug=SLUG, name="طاهاگشت", website_url=ORIGIN,
                              names_by_language={"fa": "طاهاگشت", "en": "Tahagasht"})

    @property
    def capabilities(self):
        from .search_facts import FILTERS
        return CrawlerCapabilities(fixed_departures=True, date_windows=True, hotel_options=True,
                                   room_rates=True, traveler_rates=True, transport_details=True,
                                   cancellation_rules=True, refresh_supported=True, dynamic_quotes=True, availability=True,
                                   search_filters=FILTERS)

    async def quote(self, request):
        from .quotes import LiveQuotes
        engine = LiveQuotes(self.archive_db)
        try:
            result = await engine.quote(request)
            return QuoteResult.model_validate(result['quote'])
        finally:
            await engine.close()

    def _open(self):
        connection = sqlite3.connect(self.archive_db.as_uri() + "?mode=ro", uri=True, timeout=30)
        connection.row_factory = sqlite3.Row
        return connection

    async def refresh(self, scope, budget):
        if scope.archive_only:
            return
        from . import entities, tours
        args = SimpleNamespace(db=self.archive_db, cdp_url=self.cdp_url, workers=budget.workers,
                               delay=budget.delay, max_seeds=budget.max_seeds, max_more=1000,
                               refresh=True, retry_failed=True, no_follow_items=False)
        await tours.crawl(args)
        await entities.run(args)

    async def discover_tours(self, scope):
        connection = self._open()
        try:
            for (url,) in connection.execute("SELECT page_url FROM tour_details ORDER BY page_url"):
                if scope.urls and url not in scope.urls:
                    continue
                memberships = connection.execute("SELECT i.excluded_by_page FROM tour_category_items i JOIN tour_listing_catalog c ON c.item_key=i.item_key WHERE c.item_url=?", (url,)).fetchall()
                if not scope.include_unlisted and not memberships:
                    continue
                if not scope.include_excluded and memberships and all(row[0] for row in memberships):
                    continue
                yield TourReference(id=stable_id(SLUG, "tour", url), agency_id=SLUG, source_url=url,
                                    source_kind="detail_page", source_key=url)
            for row in connection.execute("SELECT * FROM tour_listing_catalog c WHERE NOT EXISTS(SELECT 1 FROM tour_details d WHERE d.page_url=c.item_url) ORDER BY item_key"):
                members = connection.execute("SELECT seed_url,excluded_by_page FROM tour_category_items WHERE item_key=?", (row["item_key"],)).fetchall()
                if scope.urls and row["item_url"] not in scope.urls and not any(m[0] in scope.urls for m in members):
                    continue
                if not scope.include_excluded and members and all(m[1] for m in members):
                    continue
                yield TourReference(id=stable_id(SLUG, "tour", row["item_key"]), agency_id=SLUG,
                                    source_url=row["item_url"] or (members[0][0] if members else ORIGIN + "/tours"),
                                    source_kind="listing_card" if row["kind"] == "detail_page" else row["kind"],
                                    source_key=row["item_key"])
        finally:
            connection.close()

    async def collect_tour(self, reference):
        connection = self._open()
        try:
            payload = {"archive_path": str(self.archive_db), "listing_records": [], "memberships": [], "location_aliases": []}
            if reference.source_kind == "detail_page":
                row = connection.execute("SELECT * FROM tour_details WHERE page_url=?", (reference.source_key,)).fetchone()
                if not row:
                    raise LookupError("Archived tour detail disappeared")
                payload["detail"] = dict(row)
                page = connection.execute("SELECT url,title,description,language,content_text,fetched_at FROM pages WHERE url=?", (reference.source_key,)).fetchone()
                payload["page"] = dict(page) if page else {}
                snapshot = connection.execute("SELECT id,sha256,observed_at FROM page_versions WHERE url=? ORDER BY observed_at DESC,id DESC LIMIT 1", (reference.source_key,)).fetchone()
                payload["snapshot"] = dict(snapshot) if snapshot else {}
                for table in ("tour_prices", "tour_hotels", "tour_flight_segments"):
                    payload[table] = [dict(r) for r in connection.execute("SELECT * FROM " + table + " WHERE page_url=? ORDER BY ordinal", (reference.source_key,))]
                if connection.execute("SELECT 1 FROM sqlite_master WHERE name='tour_itinerary_days'").fetchone():
                    payload['tour_itinerary_days'] = [dict(r) for r in connection.execute('SELECT * FROM tour_itinerary_days WHERE page_url=? ORDER BY ordinal', (reference.source_key,))]
                payload["tour_hotel_attributes"] = [dict(r) for r in connection.execute("SELECT * FROM tour_hotel_attributes WHERE page_url=? ORDER BY hotel_ordinal", (reference.source_key,))]
                records = connection.execute("SELECT * FROM tour_listing_catalog WHERE item_url=? ORDER BY item_key", (reference.source_key,)).fetchall()
                observed_at = payload["snapshot"].get("observed_at") or payload["page"].get("fetched_at")
            else:
                records = connection.execute("SELECT * FROM tour_listing_catalog WHERE item_key=?", (reference.source_key,)).fetchall()
                if not records:
                    raise LookupError("Archived listing disappeared")
                observed_at = records[0]["last_seen_at"]
            for record in records:
                payload["listing_records"].append(dict(record))
                members = connection.execute("""SELECT i.seed_url,i.ordinal,i.excluded_by_page,i.visible_after_expansion,i.data_json,
                    s.observed_at,s.title AS category_title,s.status AS category_status,
                    s.in_current_sitemap,s.evidence_json AS category_evidence_json
                    FROM tour_category_items i JOIN tour_category_seeds s ON s.url=i.seed_url
                    WHERE i.item_key=? ORDER BY i.seed_url,i.ordinal""", (record["item_key"],)).fetchall()
                payload["memberships"].extend({"item_key": record["item_key"], **dict(m)} for m in members)
            # Other published search cards supply bilingual city names. Retain
            # the exact supporting configuration, rather than title guessing.
            city_names = set()
            for row in payload.get("tour_hotel_attributes", []):
                attrs = json.loads(row["attributes_json"])
                individual = [m["attributes"] for m in attrs.get("priceGroupMembers", [])] or [attrs]
                city_names.update(text_key(a.get("city")) for a in individual)
            city_names.discard("")
            seen_aliases = set()
            if city_names:
                for r in connection.execute("SELECT item_key,search_config_json,(SELECT seed_url FROM tour_category_items i WHERE i.item_key=c.item_key LIMIT 1) AS source_url FROM tour_listing_catalog c"):
                    config = json.loads(r["search_config_json"])
                    for prefix in ("origin", "dest"):
                        if any(text_key(config.get(prefix + "-city-" + language)) in city_names for language in ("fa", "en")):
                            alias_key = (config.get(prefix + "-city-fa"), config.get(prefix + "-city-en"))
                            if alias_key in seen_aliases:
                                continue
                            seen_aliases.add(alias_key)
                            payload["location_aliases"].append({"item_key": r["item_key"], "prefix": prefix, "config": config,
                                                               "source_url": r["source_url"]})
            return RawTourObservation(reference=reference, observed_at=observed_at, payload=payload)
        finally:
            connection.close()

    def normalize_tour(self, observation):
        return normalize_observation(observation, self.agency, self.normalizer_version)

    def coverage(self):
        connection = self._open()
        try:
            statuses = dict(connection.execute("SELECT status,COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 GROUP BY status"))
            return {"scope": "archived sitemap categories, linked details, search configurations and archived unlisted details",
                    "archive_path": str(self.archive_db), "category_statuses": statuses,
                    "incomplete_categories": sum(statuses.get(s, 0) for s in ("pending", "running", "failed")),
                    "missing_categories": statuses.get("not_found", 0),
                    "global_completeness": "unknown", "live_quote_coverage": "observed_online_combined_and_room_search",
                    "live_quote_limits": "explicit dates, IR/IRR/Economy, exact source configuration; static/group flows unsupported",
                    "collection_transport": "pooled_anonymous_http"}
        finally:
            connection.close()


def main(argv=None):
    from travel_crawlers.catalog_cli import import_agency
    parser = argparse.ArgumentParser(description="Import Tahagasht into the shared normalized catalog")
    parser.add_argument("--archive-db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--catalog", type=Path, default=None)
    parser.add_argument("--cdp-url", default=DEFAULT_CDP_URL, type=validate_cdp_url)
    parser.add_argument("--refresh", action="store_true", help="Refresh category pages through public HTTP before importing")
    parser.add_argument("--force", action="store_true", help="Renormalize unchanged archive records")
    parser.add_argument("--max-tours", type=int, default=0)
    parser.add_argument("--max-seeds", type=int, default=0)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--delay", type=float, default=0.8)
    return import_agency("tahagasht", parser.parse_args(argv))
