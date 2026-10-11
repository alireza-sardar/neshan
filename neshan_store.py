"""Transactional, backwards-compatible crawl and enrichment checkpoints."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any


class CheckpointError(RuntimeError):
    pass


# Approximate urban centers only influence request order; they do not filter results.
MAJOR_CITIES = [
    (51.389, 35.689),
    (59.616, 36.288),
    (51.677, 32.657),
    (52.531, 29.610),
    (46.291, 38.080),
    (48.669, 31.318),
    (50.876, 34.640),
    (57.078, 30.283),
    (49.583, 37.280),
    (60.862, 29.497),
]


def merge_location(old, new, source, observed):
    merged = dict(old)
    applied = set()
    for key, value in new.items():
        if key in {
            "provenance",
            "sources",
            "field_sources",
            "first_seen_at",
            "last_seen_at",
            "field_observed_at",
        }:
            continue
        if key == "quality_flags" or (
            source["kind"] == "details"
            and key in {"status_text", "today_hours", "weekly_hours"}
        ):
            merged[key] = value
            applied.add(key)
            continue
        if value is None or value == "" or value == []:
            continue
        if isinstance(value, list) and isinstance(merged.get(key), list):
            combined = merged[key] + value

            def identity(x, key=key):
                if isinstance(x, dict):
                    if key == "photos":
                        return x.get("url") or json.dumps(x, sort_keys=True)
                    if key == "reviews":
                        return x.get("share_url") or json.dumps(
                            (x.get("date"), x.get("comment"), x.get("author_name"))
                        )
                    if key == "similar_places":
                        return x.get("hash_id") or json.dumps(x, sort_keys=True)
                return json.dumps(x, sort_keys=True, ensure_ascii=False)

            merged[key] = list({identity(x): x for x in combined}.values())
        elif isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = {**merged[key], **value}
        else:
            # Cached details are more specific than later search cards.
            if (
                source["kind"] != "details"
                and merged.get("field_sources", {}).get(key) == "details"
                and key
                in {
                    "phone",
                    "website",
                    "rating",
                    "rating_votes",
                    "rating_vote_count",
                    "status_text",
                }
            ):
                continue
            merged[key] = value
        applied.add(key)
    for key, value in new.items():
        if key not in merged:
            merged[key] = value
    provenance = list(old.get("provenance", []))
    provenance.append({**source, "observed_at": observed})
    merged["provenance"] = provenance[-20:]
    merged["sources"] = sorted(set(old.get("sources", [])) | {source["kind"]})
    merged["first_seen_at"] = old.get("first_seen_at", observed)
    merged["last_seen_at"] = observed
    field_sources = dict(old.get("field_sources", {}))
    field_observed = dict(old.get("field_observed_at", {}))
    for key in applied:
        field_sources[key] = source["kind"]
        field_observed[key] = observed
    merged["field_sources"] = field_sources
    merged["field_observed_at"] = field_observed
    return merged


class CrawlStore:
    def __init__(self, path: Path | None, config: dict[str, Any], *, fresh: bool):
        self._lock_fd = None
        self.db = None
        self._transaction_number = 0
        if (
            not 0 <= config["min_depth"] <= min(7, config["max_depth"])
            or not 0 <= config["max_depth"] <= 12
        ):
            raise CheckpointError("invalid checkpoint depth configuration")
        try:
            if path is not None:
                import fcntl

                path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                self._lock_fd = os.open(
                    str(path) + ".lock", os.O_CREAT | os.O_WRONLY, 0o600
                )
                try:
                    fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise CheckpointError(
                        "this query checkpoint is already being processed"
                    ) from exc
                fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
                os.close(fd)
                os.chmod(path, 0o600)
            self.db = sqlite3.connect(path if path is not None else ":memory:")
            self.db.row_factory = sqlite3.Row
            self.db.execute("PRAGMA busy_timeout=5000")
            old_tables = {
                x[0]
                for x in self.db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            if path and "locations" in old_tables and "jobs" not in old_tables:
                backup = Path(str(path) + ".v1-backup")
                if not backup.exists():
                    fd = os.open(backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                    os.close(fd)
                    with closing(sqlite3.connect(backup)) as target:
                        self.db.backup(target)
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS tiles(id INTEGER PRIMARY KEY,bounds TEXT NOT NULL,depth INTEGER NOT NULL,
                  status TEXT NOT NULL DEFAULT 'pending',result_count INTEGER,observed_at REAL);
                CREATE INDEX IF NOT EXISTS pending_tiles ON tiles(status,id);
                CREATE TABLE IF NOT EXISTS locations(key TEXT PRIMARY KEY,payload TEXT NOT NULL,observed_at REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS jobs(key TEXT PRIMARY KEY,kind TEXT NOT NULL,target TEXT NOT NULL,
                  data TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',priority INTEGER NOT NULL DEFAULT 0,
                  completed_at REAL,result_count INTEGER);
                CREATE INDEX IF NOT EXISTS pending_jobs ON jobs(status,kind,priority);
            """)
            columns = {r["name"] for r in self.db.execute("PRAGMA table_info(tiles)")}
            for name, declaration in [
                ("priority", "INTEGER NOT NULL DEFAULT 0"),
                ("inside_tile_count", "INTEGER"),
                ("new_location_count", "INTEGER"),
            ]:
                if name not in columns:
                    self.db.execute(
                        f"ALTER TABLE tiles ADD COLUMN {name} {declaration}"
                    )
            job_columns = {
                row["name"] for row in self.db.execute("PRAGMA table_info(jobs)")
            }
            if "last_error" not in job_columns:
                self.db.execute("ALTER TABLE jobs ADD COLUMN last_error TEXT")
            if fresh:
                with self.transaction():
                    for table in ("tiles", "locations", "meta", "jobs"):
                        self.db.execute(f"DELETE FROM {table}")
            self.config = config
            previous = self.get_meta("config")
            if previous is None:
                with self.transaction():
                    self.set_meta("config", config)
                    self.set_meta("started_at", time.time())
                    self.set_meta("requests", 0)
                    self.set_meta("excluded_results", 0)
                    self.set_meta("skipped_tiles", 0)
                    self.enqueue(config["bounds"], 0)
            else:
                for field in (
                    "version",
                    "query",
                    "bounds",
                    "iran",
                    "min_depth",
                    "region",
                ):
                    if previous.get(field) != config.get(field):
                        raise CheckpointError(
                            "checkpoint belongs to a different query or search configuration"
                        )
                if config["max_depth"] < previous["max_depth"]:
                    raise CheckpointError(
                        "resume depth must be at least the previous checkpoint depth"
                    )
                if config["max_depth"] > previous["max_depth"]:
                    with self.transaction():
                        self.db.execute(
                            "UPDATE tiles SET status='pending' WHERE status='saturated'"
                        )
                        self.set_meta("config", config)
            self.config = config
            self._schedule_baseline()
        except BaseException:
            self.close()
            raise

    @contextmanager
    def transaction(self):
        """Nested savepoints keep a completed read and its follow-up jobs atomic."""
        nested = self.db.in_transaction
        self._transaction_number += 1
        name = f"crawl_{self._transaction_number}"
        self.db.execute(f"SAVEPOINT {name}" if nested else "BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            if nested:
                self.db.execute(f"ROLLBACK TO {name}")
                self.db.execute(f"RELEASE {name}")
            else:
                self.db.rollback()
            raise
        else:
            if nested:
                self.db.execute(f"RELEASE {name}")
            else:
                self.db.commit()

    def get_meta(self, key):
        r = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return json.loads(r[0]) if r else None

    def set_meta(self, key, value):
        self.db.execute(
            "INSERT INTO meta VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value, ensure_ascii=False, separators=(",", ":"))),
        )

    def _priority(self, bounds, depth):
        from neshan_search import Bounds

        tile = Bounds(**bounds)
        root = Bounds(**self.config["bounds"])
        if self.config["iran"]:
            for i, (x, y) in enumerate(MAJOR_CITIES):
                if tile.contains(x, y):
                    return i
        n = 2**depth
        x = min(
            n - 1,
            max(
                0,
                int(
                    ((tile.west + tile.east) / 2 - root.west)
                    / (root.east - root.west)
                    * n
                ),
            ),
        )
        y = min(
            n - 1,
            max(
                0,
                int(
                    ((tile.south + tile.north) / 2 - root.south)
                    / (root.north - root.south)
                    * n
                ),
            ),
        )
        morton = sum(
            ((x >> i) & 1) << (2 * i) | ((y >> i) & 1) << (2 * i + 1)
            for i in range(depth)
        )
        reverse = int(f"{morton:0{max(1, 2 * depth)}b}"[::-1], 2)
        return 100 + reverse

    def enqueue(self, bounds, depth):
        self.db.execute(
            "INSERT INTO tiles(bounds,depth,priority,status) VALUES(?,?,?,'pending')",
            (json.dumps(bounds), depth, self._priority(bounds, depth)),
        )

    def _schedule_baseline(self):
        from dataclasses import asdict

        from neshan_search import Bounds

        # Expand only pending parents: preserve already read tiles and their results.
        with self.transaction():
            while True:
                r = self.db.execute(
                    "SELECT * FROM tiles WHERE status='pending' AND depth<? LIMIT 1",
                    (self.config["min_depth"],),
                ).fetchone()
                if r is None:
                    break
                for child in Bounds(**json.loads(r["bounds"])).quarters():
                    self.enqueue(asdict(child), r["depth"] + 1)
                self.db.execute(
                    "UPDATE tiles SET status='planned' WHERE id=?", (r["id"],)
                )
            for r in self.db.execute(
                "SELECT id,bounds,depth FROM tiles WHERE status='pending'"
            ).fetchall():
                self.db.execute(
                    "UPDATE tiles SET priority=? WHERE id=?",
                    (self._priority(json.loads(r["bounds"]), r["depth"]), r["id"]),
                )

    def next_tile(self):
        r = self.db.execute(
            "SELECT * FROM tiles WHERE status='pending' ORDER BY depth,priority,id LIMIT 1"
        ).fetchone()
        return (
            {"id": r["id"], "bounds": json.loads(r["bounds"]), "depth": r["depth"]}
            if r
            else None
        )

    def skip(self, tile_id):
        with self.transaction():
            self.db.execute("UPDATE tiles SET status='outside' WHERE id=?", (tile_id,))
            self.set_meta("skipped_tiles", self.get_meta("skipped_tiles") + 1)

    def _upsert(self, key, value, source):
        observed = time.time()
        r = self.db.execute(
            "SELECT payload,observed_at FROM locations WHERE key=?", (key,)
        ).fetchone()
        old = json.loads(r[0]) if r else {}
        if r and "first_seen_at" not in old:
            old["first_seen_at"] = r["observed_at"]
        merged = merge_location(old, value, source, observed)
        self.db.execute(
            "INSERT INTO locations VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload,observed_at=excluded.observed_at",
            (key, json.dumps(merged, ensure_ascii=False), observed),
        )
        return r is None

    def record(
        self,
        tile_id,
        *,
        locations,
        children,
        saturated,
        result_count,
        excluded_count,
        inside_tile_count=None,
    ):
        with self.transaction():
            new = sum(
                self._upsert(key, value, {"kind": "search", "tile_id": tile_id})
                for key, value in locations
            )
            for bounds, depth in children:
                self.enqueue(bounds, depth)
            self.db.execute(
                "UPDATE tiles SET status=?,result_count=?,observed_at=?,inside_tile_count=?,new_location_count=? WHERE id=?",
                (
                    "saturated" if saturated else "done",
                    result_count,
                    time.time(),
                    inside_tile_count,
                    new,
                    tile_id,
                ),
            )
            self.set_meta("requests", self.get_meta("requests") + 1)
            self.set_meta(
                "excluded_results", self.get_meta("excluded_results") + excluded_count
            )
            self.set_meta("updated_at", time.time())

    def ensure_job(self, kind, target, data=None, priority=0, ttl=86400):
        key = kind + ":" + target
        with self.transaction():
            self.db.execute(
                "INSERT OR IGNORE INTO jobs(key,kind,target,data,priority) VALUES(?,?,?,?,?)",
                (key, kind, target, json.dumps(data or {}), priority),
            )
            if kind != "category":
                self.db.execute(
                    "UPDATE jobs SET status='pending' WHERE key=? AND status IN ('done','failed') AND completed_at<?",
                    (key, time.time() - ttl),
                )
        return key

    def next_job(self, kinds, max_pages=None):
        if not kinds:
            return None
        marks = ",".join("?" for _ in kinds)
        for r in self.db.execute(
            f"SELECT * FROM jobs WHERE status='pending' AND kind IN ({marks}) ORDER BY priority,key",
            tuple(kinds),
        ):
            data = json.loads(r["data"])
            if max_pages is None or data.get("page", 0) < max_pages:
                return {**dict(r), "data": data}
        return None

    def complete_job(
        self, key, locations=(), *, result_count=0, patch=None, location_key=None
    ):
        with self.transaction():
            r = self.db.execute("SELECT * FROM jobs WHERE key=?", (key,)).fetchone()
            source = {"kind": r["kind"], "target": r["target"]}
            for ident, value in locations:
                self._upsert(ident, value, source)
            if patch is not None and location_key:
                self._upsert(location_key, patch, source)
            self.db.execute(
                "UPDATE jobs SET status='done',completed_at=?,result_count=?,last_error=NULL WHERE key=?",
                (time.time(), result_count, key),
            )
            self.set_meta("updated_at", time.time())

    def fail_job(self, key, error):
        with self.transaction():
            self.db.execute(
                "UPDATE jobs SET status='failed',completed_at=?,last_error=? WHERE key=?",
                (time.time(), error[:240], key),
            )
            self.set_meta("last_enrichment_warning", error)

    def count_jobs(self, kinds, status="pending", max_pages=None):
        if not kinds:
            return 0
        marks = ",".join("?" for _ in kinds)
        if max_pages is None:
            return self.db.execute(
                f"SELECT COUNT(*) FROM jobs WHERE status=? AND kind IN ({marks})",
                (status, *kinds),
            ).fetchone()[0]
        return sum(
            json.loads(r[0]).get("page", 0) < max_pages
            for r in self.db.execute(
                f"SELECT data FROM jobs WHERE status=? AND kind IN ({marks})",
                (status, *kinds),
            )
        )

    def count_tiles(self, status):
        return self.db.execute(
            "SELECT COUNT(*) FROM tiles WHERE status=?", (status,)
        ).fetchone()[0]

    def count_locations(self):
        return self.db.execute("SELECT COUNT(*) FROM locations").fetchone()[0]

    def sample_tiles(self, status):
        return [
            {"bounds": json.loads(r["bounds"]), "depth": r["depth"]}
            for r in self.db.execute(
                "SELECT bounds,depth FROM tiles WHERE status=? ORDER BY depth,priority,id LIMIT 10",
                (status,),
            )
        ]

    def locations(self):
        values = []
        for row in self.db.execute("SELECT payload,observed_at FROM locations"):
            value = json.loads(row["payload"])
            value.setdefault("first_seen_at", row["observed_at"])
            value.setdefault("last_seen_at", row["observed_at"])
            value.setdefault("sources", ["legacy_search"])
            value.setdefault(
                "provenance",
                [{"kind": "legacy_search", "observed_at": row["observed_at"]}],
            )
            values.append(value)
        return values

    def close(self):
        if self.db is not None:
            self.db.close()
            self.db = None
        if self._lock_fd is not None:
            os.close(self._lock_fd)
            self._lock_fd = None
