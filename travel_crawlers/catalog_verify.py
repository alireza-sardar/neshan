"""Verify the normalized catalog, preserved observations and immutable versions."""

import gzip
import hashlib
import json
import zlib

from travel_crawlers.catalog import content_hash
from travel_crawlers.domain import NormalizedTourBundle


def verify_catalog(catalog):
    db = catalog.db
    checks = {"sqlite_integrity": db.execute("PRAGMA integrity_check").fetchone()[0],
              "foreign_key_violations": len(db.execute("PRAGMA foreign_key_check").fetchall()),
              "invalid_bundles": [], "source_checksum_failures": [], "version_checksum_failures": [],
              "current_bundle_version_missing": [], "projection_mismatches": []}
    for row in db.execute("SELECT id,bundle_json FROM products"):
        raw = row["bundle_json"]
        try:
            bundle = NormalizedTourBundle.model_validate_json(raw)
        except ValueError as exc:
            checks["invalid_bundles"].append({"tour_id": row["id"], "error": str(exc)})
            continue
        sha = hashlib.sha256(raw.encode()).hexdigest()
        if not db.execute("SELECT 1 FROM bundle_versions WHERE tour_id=? AND content_hash=?", (row["id"], sha)).fetchone():
            checks["current_bundle_version_missing"].append(row["id"])
        for table, expected in (("variants", bundle.variants), ("departures", bundle.departures),
                                ("hotels", bundle.hotels), ("accommodation_options", bundle.accommodation_options),
                                ("transport_options", bundle.transport_options), ("offers", bundle.offers),
                                ("sources", bundle.sources), ("evidence", bundle.evidence)):
            actual = {r[0] for r in db.execute("SELECT id FROM " + table + " WHERE tour_id=?", (row["id"],))}
            if actual != {x.id for x in expected}:
                checks["projection_mismatches"].append({"tour_id": row["id"], "table": table})
    for row in db.execute("SELECT id,content_hash,raw_gzip FROM sources"):
        try:
            actual = content_hash(json.loads(gzip.decompress(row["raw_gzip"])))
        except (ValueError, OSError, EOFError, zlib.error):
            actual = None
        if actual != row["content_hash"]:
            checks["source_checksum_failures"].append(row["id"])
    for row in db.execute("SELECT tour_id,content_hash,bundle_gzip FROM bundle_versions"):
        try:
            actual = hashlib.sha256(gzip.decompress(row["bundle_gzip"])).hexdigest()
        except (OSError, EOFError, zlib.error):
            actual = None
        if actual != row["content_hash"]:
            checks["version_checksum_failures"].append(row["tour_id"])
    products = {r[0] for r in db.execute("SELECT id FROM products")}
    search_ids = [r[0] for r in db.execute("SELECT tour_id FROM catalog_search")]
    checks["missing_search_rows"] = len(products - set(search_ids))
    checks["orphan_search_rows"] = len(set(search_ids) - products)
    checks["duplicate_search_rows"] = len(search_ids) - len(set(search_ids))
    checks["bundles_checked"] = len(products)
    checks["passed"] = checks["sqlite_integrity"] == "ok" and not any(
        checks[key] for key in ("foreign_key_violations", "invalid_bundles", "source_checksum_failures",
                               "version_checksum_failures", "current_bundle_version_missing", "projection_mismatches",
                               "missing_search_rows", "orphan_search_rows", "duplicate_search_rows"))
    return checks


def quality_report(catalog):
    db = catalog.db
    return {"schema_version": "1.0", "stats": catalog.stats(),
            "records_with_unknown_values": {
                "unresolved_origin": db.execute("SELECT COUNT(*) FROM products WHERE json_array_length(json_extract(data_json,'$.origin_options'))=0").fetchone()[0],
                "unresolved_destination": db.execute("SELECT COUNT(*) FROM products WHERE json_array_length(json_extract(data_json,'$.destination_stops'))=0").fetchone()[0],
                "departures_with_exact_start": db.execute("SELECT COUNT(*) FROM departures WHERE start_date IS NOT NULL").fetchone()[0],
                "departures_without_exact_start": db.execute("SELECT COUNT(*) FROM departures WHERE start_date IS NULL").fetchone()[0],
                "numeric_components_without_currency": db.execute("SELECT COUNT(*) FROM price_components WHERE amount_decimal IS NOT NULL AND currency IS NULL").fetchone()[0],
                "unpriced_components": db.execute("SELECT COUNT(*) FROM price_components WHERE amount_status!='known'").fetchone()[0],
                "priced_offers_with_bound_hotel": db.execute("SELECT COUNT(*) FROM offers WHERE accommodation_id IS NOT NULL").fetchone()[0],
                "child_rates_without_age_rules": db.execute("SELECT COUNT(*) FROM price_lines WHERE traveler_category='child' AND (age_min IS NULL OR age_max IS NULL)").fetchone()[0]},
            "limits": ["Source visibility does not establish current availability",
                       "Yearless dates are preserved without assigning a year",
                       "Independent hotel/flight searches are not packaged together",
                       "Published prices are not confirmed quotes",
                       "Unsupported live package quoting is explicitly reported",
                       "Standalone archived details may be historical; use exact dates and evidence"]}
