"""Shared SQLite catalog: current normalized entities, history, evidence and checkpoints."""

import gzip
import hashlib
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path

from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.core.serialization import utc
from travel_crawlers.domain import NormalizedTourBundle, SourceObservation

DEFAULT_CATALOG = agency_data_dir("travel-catalog") / "catalog.sqlite3"

# One row per offer / price line / ordered stay. Do not sum rates across stays.
OFFER_RATE_CONTEXT_SQL = """
CREATE VIEW IF NOT EXISTS offer_rate_context AS
SELECT p.id AS tour_id,p.agency_id,p.title AS tour_title,o.id AS offer_id,o.variant_id,
 o.accommodation_id,s.ordinal AS stay_ordinal,h.id AS hotel_id,h.name AS hotel_name,
 h.stars AS hotel_stars,s.meal_plan,s.nights,
 CASE WHEN h.id IS NOT NULL THEN 'hotel_bound' ELSE 'unbound' END AS association_status,
 o.price_kind,o.availability,l.id AS price_line_id,l.traveler_category,l.room_occupancy,
 l.age_min,l.age_max,
 json_extract(l.data_json,'$.bed_requirement') AS bed_requirement,
 json_extract(l.data_json,'$.charge_basis') AS charge_basis,
 json_extract(l.data_json,'$.original_label') AS original_label,
 CASE WHEN l.id IS NOT NULL THEN json_extract(l.data_json,'$.components')
      ELSE json_extract(o.data_json,'$.price_components') END AS components_json,
 json_extract(o.data_json,'$.advertised_price_text') AS advertised_price_text,
 json_extract(o.data_json,'$.booking_url') AS source_url,
 json_extract(o.data_json,'$.price_observed_at') AS price_observed_at
FROM offers o JOIN products p ON p.id=o.tour_id
LEFT JOIN price_lines l ON l.offer_id=o.id
LEFT JOIN accommodation_stays s ON s.accommodation_id=o.accommodation_id
LEFT JOIN hotels h ON h.id=s.hotel_id AND h.tour_id=o.tour_id;
"""


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def content_hash(value):
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()


SCHEMA = """
CREATE TABLE IF NOT EXISTS catalog_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agencies(id TEXT PRIMARY KEY,data_json TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS products(id TEXT PRIMARY KEY,agency_id TEXT NOT NULL REFERENCES agencies(id),
 title TEXT NOT NULL,canonical_url TEXT,visibility TEXT,nights INTEGER,data_json TEXT NOT NULL,bundle_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS products_agency ON products(agency_id,visibility,nights);
CREATE TABLE IF NOT EXISTS variants(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS variants_tour ON variants(tour_id);
CREATE TABLE IF NOT EXISTS departures(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 start_date TEXT,end_date TEXT,schedule_type TEXT,availability TEXT,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS departures_start ON departures(start_date,tour_id);
CREATE INDEX IF NOT EXISTS departures_tour ON departures(tour_id);
CREATE TABLE IF NOT EXISTS hotels(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 name TEXT,stars REAL,city TEXT,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS hotels_tour ON hotels(tour_id);
CREATE TABLE IF NOT EXISTS accommodation_options(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS accommodation_options_tour ON accommodation_options(tour_id);
CREATE TABLE IF NOT EXISTS accommodation_stays(accommodation_id TEXT REFERENCES accommodation_options(id) ON DELETE CASCADE,
 ordinal INTEGER,hotel_id TEXT REFERENCES hotels(id),meal_plan TEXT,nights INTEGER,data_json TEXT NOT NULL,PRIMARY KEY(accommodation_id,ordinal));
CREATE INDEX IF NOT EXISTS accommodation_stays_hotel ON accommodation_stays(hotel_id);
CREATE TABLE IF NOT EXISTS transport_options(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS transport_options_tour ON transport_options(tour_id);
CREATE TABLE IF NOT EXISTS transport_segments(id TEXT PRIMARY KEY,transport_id TEXT REFERENCES transport_options(id) ON DELETE CASCADE,
 ordinal INTEGER,mode TEXT,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS transport_segments_transport ON transport_segments(transport_id);
CREATE TABLE IF NOT EXISTS offers(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 variant_id TEXT REFERENCES variants(id),accommodation_id TEXT REFERENCES accommodation_options(id),
 transport_id TEXT REFERENCES transport_options(id),price_kind TEXT,availability TEXT,observed_at TEXT,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS offers_tour ON offers(tour_id,price_kind,availability);
CREATE INDEX IF NOT EXISTS offers_variant ON offers(variant_id);
CREATE INDEX IF NOT EXISTS offers_accommodation ON offers(accommodation_id);
CREATE INDEX IF NOT EXISTS offers_transport ON offers(transport_id);
CREATE TABLE IF NOT EXISTS offer_departures(offer_id TEXT REFERENCES offers(id) ON DELETE CASCADE,
 departure_id TEXT REFERENCES departures(id),PRIMARY KEY(offer_id,departure_id));
CREATE INDEX IF NOT EXISTS offer_departures_departure ON offer_departures(departure_id);
CREATE TABLE IF NOT EXISTS price_lines(id TEXT PRIMARY KEY,offer_id TEXT REFERENCES offers(id) ON DELETE CASCADE,
 traveler_category TEXT,room_occupancy INTEGER,age_min REAL,age_max REAL,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS price_lines_offer ON price_lines(offer_id);
CREATE TABLE IF NOT EXISTS price_components(id TEXT PRIMARY KEY,offer_id TEXT REFERENCES offers(id) ON DELETE CASCADE,
 price_line_id TEXT REFERENCES price_lines(id) ON DELETE CASCADE,currency TEXT,amount_decimal TEXT,amount_status TEXT,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS price_components_offer ON price_components(offer_id);
CREATE INDEX IF NOT EXISTS price_components_line ON price_components(price_line_id);
CREATE TABLE IF NOT EXISTS sources(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 url TEXT,observed_at TEXT,content_hash TEXT,data_json TEXT NOT NULL,raw_gzip BLOB NOT NULL);
CREATE INDEX IF NOT EXISTS sources_tour ON sources(tour_id);
CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY,tour_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
 entity_id TEXT,field_path TEXT,source_id TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,data_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS evidence_field ON evidence(entity_id,field_path);
CREATE INDEX IF NOT EXISTS evidence_tour ON evidence(tour_id);
CREATE INDEX IF NOT EXISTS evidence_source ON evidence(source_id);
CREATE TABLE IF NOT EXISTS bundle_versions(tour_id TEXT,content_hash TEXT,observed_at TEXT,bundle_gzip BLOB NOT NULL,
 PRIMARY KEY(tour_id,content_hash));
CREATE TABLE IF NOT EXISTS checkpoints(agency_id TEXT,reference_id TEXT,input_hash TEXT,normalizer_version TEXT,
 status TEXT,tour_id TEXT,error TEXT,updated_at TEXT,PRIMARY KEY(agency_id,reference_id));
CREATE TABLE IF NOT EXISTS crawl_runs(id TEXT PRIMARY KEY,agency_id TEXT,started_at TEXT,finished_at TEXT,status TEXT,summary_json TEXT);
CREATE TABLE IF NOT EXISTS quotes(id TEXT PRIMARY KEY,agency_id TEXT,request_fingerprint TEXT,observed_at TEXT,data_json TEXT NOT NULL);
CREATE VIRTUAL TABLE IF NOT EXISTS catalog_search USING fts5(tour_id UNINDEXED,search_text);
"""
SCHEMA += OFFER_RATE_CONTEXT_SQL
from travel_crawlers.search_projection import SCHEMA as SEARCH_SCHEMA
SCHEMA += SEARCH_SCHEMA


class TourCatalog:
    def __init__(self, path=DEFAULT_CATALOG, *, readonly=False):
        self.path = Path(path).expanduser().resolve()
        if readonly:
            self.db = sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True, timeout=30)
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            self.db = sqlite3.connect(self.path, timeout=30)
            os.chmod(self.path, 0o600)
            self.db.execute("PRAGMA journal_mode=WAL")
            from travel_crawlers.search_projection import upgrade_schema
            try:
                self.db.executescript(SCHEMA)
            except sqlite3.OperationalError as exc:
                # Existing pre-family catalogs can fail while creating an
                # index whose columns are added by upgrade_schema below.
                # The table DDL is idempotent, so migrate first and replay the
                # complete schema script to create all dependent indexes.
                if "no such column" not in str(exc):
                    raise
                upgrade_schema(self.db)
                self.db.executescript(SCHEMA)
            else:
                upgrade_schema(self.db)
            self.db.execute("INSERT OR IGNORE INTO catalog_meta VALUES('schema_version','1.0')")
            if not self.db.execute('SELECT 1 FROM products LIMIT 1').fetchone():
                from travel_crawlers.search_projection import VERSION
                self.db.execute("INSERT OR IGNORE INTO catalog_meta VALUES('search_projection_version',?)", (VERSION,))
            self.db.commit()
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self._write_batch_limit = 0
        self._write_batch_operations = 0
        self._write_savepoint = 0
        version = self.db.execute("SELECT value FROM catalog_meta WHERE key='schema_version'").fetchone()
        if not version or version[0] != "1.0":
            self.db.close()
            raise ValueError("Unsupported catalog schema version")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self.db.close()

    @contextmanager
    def write_batch(self, max_operations=100):
        """Commit rebuildable catalog writes in bounded groups.

        Source archives remain independently incremental.  This only batches
        normalized catalog writes made through this catalog instance.
        """
        if self._write_batch_limit:
            raise RuntimeError("Nested catalog write batches are unsupported")
        if max_operations < 1:
            raise ValueError("max_operations must be positive")
        self._write_batch_limit = int(max_operations)
        self._write_batch_operations = 0
        self.db.execute("BEGIN")
        try:
            yield self
        except BaseException:
            self.db.rollback()
            raise
        else:
            self.db.commit()
        finally:
            self._write_batch_limit = 0
            self._write_batch_operations = 0

    @contextmanager
    def _write_transaction(self):
        if not self._write_batch_limit:
            with self.db:
                yield
            return
        self._write_savepoint += 1
        name = f"catalog_write_{self._write_savepoint}"
        self.db.execute(f"SAVEPOINT {name}")
        try:
            yield
        except BaseException:
            self.db.execute(f"ROLLBACK TO {name}")
            self.db.execute(f"RELEASE {name}")
            raise
        else:
            self.db.execute(f"RELEASE {name}")
            self._write_batch_operations += 1
            if self._write_batch_operations >= self._write_batch_limit:
                self.db.commit()
                self.db.execute("BEGIN")
                self._write_batch_operations = 0

    def save_bundle(self, bundle: NormalizedTourBundle):
        # Revalidate, including models constructed/mutated by provider code.
        bundle = NormalizedTourBundle.model_validate(bundle.model_dump(mode="json"))
        data = bundle.model_dump(mode="json")
        payload = canonical_json(data)
        sha = hashlib.sha256(payload.encode()).hexdigest()
        product = bundle.product
        with self._write_transaction():
            self.db.execute("INSERT INTO agencies VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data_json=excluded.data_json",
                            (bundle.agency.id, canonical_json(data["agency"])))
            # Remove only the current projection; immutable previous bundles are retained.
            self.db.execute("DELETE FROM catalog_search WHERE tour_id=?", (product.id,))
            self.db.execute("DELETE FROM products WHERE id=?", (product.id,))
            self.db.execute("INSERT INTO products VALUES(?,?,?,?,?,?,?,?)", (
                product.id, product.agency_id, product.title, product.canonical_url,
                product.listing_visibility, product.duration.nights, canonical_json(data["product"]), payload))
            for v in bundle.variants:
                self.db.execute("INSERT INTO variants VALUES(?,?,?)", (v.id, product.id, v.model_dump_json()))
            for d in bundle.departures:
                self.db.execute("INSERT INTO departures VALUES(?,?,?,?,?,?,?)", (
                    d.id, product.id, d.start.iso_date if d.start else None, d.end.iso_date if d.end else None,
                    d.schedule_type, d.availability_status, d.model_dump_json()))
            for h in bundle.hotels:
                self.db.execute("INSERT INTO hotels VALUES(?,?,?,?,?,?)", (
                    h.id, product.id, h.name, h.star_rating, h.location.city if h.location else None, h.model_dump_json()))
            for a in bundle.accommodation_options:
                self.db.execute("INSERT INTO accommodation_options VALUES(?,?,?)", (a.id, product.id, a.model_dump_json()))
                for i, s in enumerate(a.stay_items):
                    self.db.execute("INSERT INTO accommodation_stays VALUES(?,?,?,?,?,?)", (
                        a.id, i, s.hotel_id, s.meal_plan, s.nights, s.model_dump_json()))
            for t in bundle.transport_options:
                self.db.execute("INSERT INTO transport_options VALUES(?,?,?)", (t.id, product.id, t.model_dump_json()))
                for i, s in enumerate(t.segments):
                    self.db.execute("INSERT INTO transport_segments VALUES(?,?,?,?,?)", (s.id, t.id, i, s.mode, s.model_dump_json()))
            for o in bundle.offers:
                self.db.execute("INSERT INTO offers VALUES(?,?,?,?,?,?,?,?,?)", (
                    o.id, product.id, o.variant_id, o.accommodation_option_id, o.transport_option_id,
                    o.price_kind, o.availability_status, o.observed_at, o.model_dump_json()))
                for d in o.departure_ids:
                    self.db.execute("INSERT INTO offer_departures VALUES(?,?)", (o.id, d))
                for line in o.price_lines:
                    self.db.execute("INSERT INTO price_lines VALUES(?,?,?,?,?,?,?)", (
                        line.id, o.id, line.traveler_category, line.room_occupancy, line.age_min, line.age_max, line.model_dump_json()))
                components = [(c, line.id) for line in o.price_lines for c in line.components]
                components += [(c, None) for c in o.price_components]
                for c, line_id in components:
                    self.db.execute("INSERT INTO price_components VALUES(?,?,?,?,?,?,?)", (
                        c.id, o.id, line_id, c.currency_code, c.amount_decimal, c.amount_status, c.model_dump_json()))
            for s in bundle.sources:
                metadata = s.model_dump(mode="json", exclude={"raw_payload"})
                self.db.execute("INSERT INTO sources VALUES(?,?,?,?,?,?,?)", (
                    s.id, product.id, s.source_url, s.observed_at, s.content_hash,
                    canonical_json(metadata), gzip.compress(canonical_json(s.raw_payload).encode())))
            for e in bundle.evidence:
                self.db.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?)", (
                    e.id, product.id, e.entity_id, e.field_path, e.source_id, e.model_dump_json()))
            self.db.execute("INSERT OR IGNORE INTO bundle_versions VALUES(?,?,?,?)", (
                product.id, sha, product.observed_at or utc(), gzip.compress(payload.encode())))
            # Search can find original Farsi/English text and untouched provider attributes.
            self.db.execute("INSERT INTO catalog_search VALUES(?,?)", (product.id, payload))
            from travel_crawlers.search_projection import replace_product
            replace_product(self.db, bundle)
        return sha

    def get_tour(self, tour_id):
        row = self.db.execute("SELECT bundle_json FROM products WHERE id=?", (tour_id,)).fetchone()
        return NormalizedTourBundle.model_validate_json(row[0]) if row else None

    def get_source(self, source_id):
        row = self.db.execute("SELECT data_json,raw_gzip FROM sources WHERE id=?", (source_id,)).fetchone()
        if not row:
            return None
        return SourceObservation.model_validate({**json.loads(row[0]), "raw_payload": json.loads(gzip.decompress(row[1]))})

    def get_evidence(self, entity_id, field_path=None):
        where, args = "entity_id=?", [entity_id]
        if field_path:
            where += " AND field_path=?"
            args.append(field_path)
        return [json.loads(row[0]) for row in self.db.execute("SELECT data_json FROM evidence WHERE " + where, args)]

    def versions(self, tour_id):
        return [dict(r) for r in self.db.execute(
            "SELECT content_hash,observed_at FROM bundle_versions WHERE tour_id=? ORDER BY observed_at", (tour_id,))]

    def checkpoint(self, agency_id, reference_id):
        return self.db.execute("SELECT * FROM checkpoints WHERE agency_id=? AND reference_id=?", (agency_id, reference_id)).fetchone()

    def save_checkpoint(self, agency_id, reference_id, input_hash, version, status, tour_id=None, error=None):
        with self._write_transaction():
            self.db.execute("INSERT OR REPLACE INTO checkpoints VALUES(?,?,?,?,?,?,?,?)", (
                agency_id, reference_id, input_hash, version, status, tour_id, error, utc()))

    def start_run(self, agency_id):
        run_id = str(uuid.uuid4())
        with self.db:
            self.db.execute("INSERT INTO crawl_runs VALUES(?,?,?,NULL,'running',NULL)", (run_id, agency_id, utc()))
        return run_id

    def finish_run(self, run_id, summary):
        coverage = summary.get("coverage", {})
        partial = summary.get("failed") or coverage.get("budget_exhausted") or coverage.get("incomplete_categories")
        with self.db:
            self.db.execute("UPDATE crawl_runs SET finished_at=?,status=?,summary_json=? WHERE id=?", (
                utc(), "partial" if partial else "complete",
                canonical_json(summary), run_id))

    def stats(self):
        tables = [r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'catalog_search_%' AND name NOT LIKE 'sqlite_%'")]
        return {"schema_version": "1.0", "database": str(self.path),
                "counts": {t: self.db.execute('SELECT COUNT(*) FROM "' + t + '"').fetchone()[0] for t in tables},
                "integrity": self.db.execute("PRAGMA integrity_check").fetchone()[0],
                "foreign_key_violations": len(self.db.execute("PRAGMA foreign_key_check").fetchall()),
                "checkpoint_states": dict(self.db.execute("SELECT status,COUNT(*) FROM checkpoints GROUP BY status"))}

    def export(self, path):
        """Stream complete validated bundles as JSONL, retaining source evidence."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "wt", encoding="utf-8") as stream:
            for row in self.db.execute("SELECT bundle_json FROM products ORDER BY agency_id,id"):
                stream.write(row[0] + "\n")
        os.chmod(path, 0o600)

