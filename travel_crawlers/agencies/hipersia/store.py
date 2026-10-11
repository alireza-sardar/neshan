"""Private immutable public snapshots; collection state is separate from catalog state."""

import fcntl
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from travel_crawlers.core.serialization import jsdump, redact, utc


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class Store:
    def __init__(self, path, *, readonly=False):
        self.path = Path(path).resolve()
        if readonly:
            self.db = sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            # Create privately before SQLite opens it; existing contents are never truncated.
            fd = os.open(self.path, os.O_CREAT | os.O_WRONLY, 0o600)
            os.close(fd)
            os.chmod(self.path, 0o600)
            self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        if not readonly:
            self.db.executescript("""
                CREATE TABLE IF NOT EXISTS snapshots(
                  id TEXT PRIMARY KEY, url TEXT NOT NULL, kind TEXT NOT NULL, observed_at TEXT NOT NULL,
                  html TEXT NOT NULL, html_hash TEXT NOT NULL, response_hash TEXT NOT NULL,
                  facts TEXT NOT NULL, facts_hash TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS details(
                  service_id TEXT PRIMARY KEY, snapshot_id TEXT REFERENCES snapshots(id),
                  status TEXT NOT NULL, error TEXT, attempted_at TEXT);
                CREATE TABLE IF NOT EXISTS members(
                  seed TEXT NOT NULL, service_id TEXT NOT NULL, snapshot_id TEXT REFERENCES snapshots(id),
                  card TEXT NOT NULL, checked_at TEXT NOT NULL, visible INTEGER NOT NULL,
                  PRIMARY KEY(seed,service_id));
                CREATE TABLE IF NOT EXISTS runs(
                  id INTEGER PRIMARY KEY, started_at TEXT NOT NULL, finished_at TEXT, report TEXT);
            """)
            self.db.commit()

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def snapshot(self, url, kind, html, facts, response_hash, observed_at=None):
        at = observed_at or utc()
        facts_json = jsdump(redact(facts))
        sid = digest(url + kind + at + digest(html))
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO snapshots VALUES(?,?,?,?,?,?,?,?,?)",
                            (sid, url, kind, at, html, digest(html), response_hash, facts_json, digest(facts_json)))
        return sid

    def get_snapshot(self, sid):
        row = self.db.execute("SELECT * FROM snapshots WHERE id=?", (sid,)).fetchone()
        if row is None:
            raise ValueError("Missing Hipersia source snapshot")
        value = dict(row)
        if digest(value["html"]) != value["html_hash"] or digest(value["facts"]) != value["facts_hash"]:
            raise ValueError("Hipersia source checksum mismatch")
        value["facts"] = json.loads(value["facts"])
        return value

    def membership(self, seed, cards, snapshots, *, complete):
        with self.db:
            if complete:
                self.db.execute("UPDATE members SET visible=0 WHERE seed=?", (seed,))
            for sid, card in cards.items():
                snap = snapshots[sid]
                at = self.db.execute("SELECT observed_at FROM snapshots WHERE id=?", (snap,)).fetchone()[0]
                self.db.execute("INSERT OR REPLACE INTO members VALUES(?,?,?,?,?,1)",
                                (seed, sid, snap, jsdump(card), at))
                self.db.execute("INSERT OR IGNORE INTO details VALUES(?,NULL,'pending',NULL,NULL)", (sid,))

    def detail(self, sid, snapshot_id=None, error=None):
        with self.db:
            self.db.execute("""INSERT INTO details VALUES(?,?,?,?,?) ON CONFLICT(service_id) DO UPDATE SET
                            snapshot_id=COALESCE(excluded.snapshot_id,details.snapshot_id),
                            status=excluded.status,error=excluded.error,attempted_at=excluded.attempted_at""",
                            (sid, snapshot_id, "failed" if error else "complete", error, utc()))

    def references(self, *, include_unlisted=True):
        where = "" if include_unlisted else " WHERE EXISTS(SELECT 1 FROM members m WHERE m.service_id=d.service_id AND m.visible=1)"
        yield from self.db.execute("SELECT d.service_id,d.snapshot_id,d.status FROM details d" + where + " ORDER BY d.service_id")

    def observation(self, sid):
        row = self.db.execute("SELECT * FROM details WHERE service_id=?", (sid,)).fetchone()
        if row is None or row["snapshot_id"] is None:
            raise ValueError("Hipersia detail has no successful capture; resume collection")
        detail = self.get_snapshot(row["snapshot_id"])
        memberships = []
        for m in self.db.execute("SELECT * FROM members WHERE service_id=? ORDER BY seed", (sid,)):
            memberships.append({"seed": m["seed"], "visible": bool(m["visible"]),
                                "card": json.loads(m["card"]), "source": self.get_snapshot(m["snapshot_id"])})
        return {"detail": detail, "memberships": memberships, "detail_status": row["status"]}

    def start(self):
        with self.db:
            return self.db.execute("INSERT INTO runs(started_at) VALUES(?)", (utc(),)).lastrowid

    def finish(self, run_id, report):
        with self.db:
            self.db.execute("UPDATE runs SET finished_at=?,report=? WHERE id=?", (utc(), jsdump(report), run_id))

    def status(self):
        run = self.db.execute("SELECT id,started_at,finished_at,report FROM runs ORDER BY id DESC LIMIT 1").fetchone()
        return {"archive": str(self.path), "details": dict(self.db.execute("SELECT status,COUNT(*) FROM details GROUP BY status")),
                "snapshots": self.db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0],
                "visible_tours": self.db.execute("SELECT COUNT(DISTINCT service_id) FROM members WHERE visible=1").fetchone()[0],
                "last_run": ({**dict(run), "report": json.loads(run["report"]) if run["report"] else None} if run else None)}

    def verify(self):
        failures = []
        checked = 0
        for row in self.db.execute("SELECT id,html,html_hash,facts,facts_hash FROM snapshots"):
            checked += 1
            if digest(row["html"]) != row["html_hash"] or digest(row["facts"]) != row["facts_hash"]:
                failures.append(row["id"])
        integrity = self.db.execute("PRAGMA integrity_check").fetchone()[0]
        foreign = len(self.db.execute("PRAGMA foreign_key_check").fetchall())
        return {"passed": integrity == "ok" and not foreign and not failures,
                "integrity": integrity, "foreign_key_violations": foreign,
                "snapshots_checked": checked, "checksum_failures": failures}


@contextmanager
def writer_lock(path):
    lock = Path(str(Path(path).resolve()) + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Hipersia archive already has an active collector") from None
        yield
    finally:
        os.close(fd)
