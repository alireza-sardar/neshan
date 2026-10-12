"""Private immutable public snapshots; collection state is separate from catalog state."""

import fcntl
import hashlib
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from travel_crawlers.core.serialization import jsdump, redact, utc
from .extract import PARSER_VERSION, parse_detail, parse_listing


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
                CREATE TABLE IF NOT EXISTS extractions(
                  snapshot_id TEXT REFERENCES snapshots(id), parser_version TEXT NOT NULL,
                  html_hash TEXT NOT NULL, facts TEXT NOT NULL, facts_hash TEXT NOT NULL,
                  PRIMARY KEY(snapshot_id,parser_version));
                CREATE TABLE IF NOT EXISTS inventories(
                  seed TEXT PRIMARY KEY, status TEXT NOT NULL, report TEXT);
                CREATE TABLE IF NOT EXISTS frontier(
                  seed TEXT REFERENCES inventories(seed), url TEXT NOT NULL, status TEXT NOT NULL,
                  snapshot_id TEXT REFERENCES snapshots(id), error TEXT, PRIMARY KEY(seed,url));
                CREATE TABLE IF NOT EXISTS staged_cards(
                  seed TEXT REFERENCES inventories(seed), service_id TEXT NOT NULL,
                  snapshot_id TEXT REFERENCES snapshots(id), card TEXT NOT NULL,
                  PRIMARY KEY(seed,service_id));
                CREATE INDEX IF NOT EXISTS details_snapshot ON details(snapshot_id);
                CREATE INDEX IF NOT EXISTS members_snapshot ON members(snapshot_id);
                CREATE INDEX IF NOT EXISTS frontier_snapshot ON frontier(snapshot_id);
            """)
            self.db.commit()
        self.has_extractions = bool(self.db.execute("SELECT 1 FROM sqlite_master WHERE name='extractions'").fetchone())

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
            self.db.execute("INSERT OR IGNORE INTO extractions VALUES(?,?,?,?,?)",
                            (sid, PARSER_VERSION, digest(html), facts_json, digest(facts_json)))
        return sid

    def get_snapshot(self, sid):
        row = self.db.execute("SELECT * FROM snapshots WHERE id=?", (sid,)).fetchone()
        if row is None:
            raise ValueError("Missing Hipersia source snapshot")
        value = dict(row)
        if digest(value["html"]) != value["html_hash"] or digest(value["facts"]) != value["facts_hash"]:
            raise ValueError("Hipersia source checksum mismatch")
        value["capture_facts_hash"] = value["facts_hash"]
        value["facts"] = json.loads(value["facts"])
        parsed = (self.db.execute("SELECT * FROM extractions WHERE snapshot_id=? AND parser_version=?",
                  (sid, PARSER_VERSION)).fetchone() if self.has_extractions else None)
        if parsed:
            if parsed["html_hash"] != value["html_hash"] or digest(parsed["facts"]) != parsed["facts_hash"]:
                raise ValueError("Hipersia extraction checksum mismatch")
            value["facts"] = json.loads(parsed["facts"])
        else:
            value["facts"] = self.extract(value)
        value["parser_version"] = PARSER_VERSION
        value["facts_hash"] = digest(jsdump(redact(value["facts"])))
        return value

    @staticmethod
    def extract(value):
        if value["kind"] == "detail_page":
            return parse_detail(value["html"], value["url"].split("/service/")[1].split("/")[0], sanitized=True)[0]
        facts = parse_listing(value["html"], value["url"])[0]
        # Legacy fragments omitted paging anchors; their immutable captured facts retain that evidence.
        if 'id="hipersiaListing"' not in value["html"]:
            facts["pages"] = value["facts"]["pages"]
        facts["unknown_paging"] |= value["facts"]["unknown_paging"]
        return facts

    def reprocess(self, *, deadline=None):
        """Stream only referenced captures lacking this parser's checkpoint; never fetch."""
        count = 0
        rows = self.db.execute("""SELECT r.snapshot_id FROM (
          SELECT snapshot_id FROM details WHERE snapshot_id IS NOT NULL UNION
          SELECT snapshot_id FROM members WHERE snapshot_id IS NOT NULL UNION
          SELECT snapshot_id FROM frontier WHERE snapshot_id IS NOT NULL) r WHERE
          NOT EXISTS(SELECT 1 FROM extractions e WHERE e.snapshot_id=r.snapshot_id AND e.parser_version=?)""", (PARSER_VERSION,))
        for row in rows:
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("Hipersia offline extraction time budget reached")
            value = self.get_snapshot(row[0])
            facts = jsdump(redact(value["facts"]))
            with self.db:
                self.db.execute("INSERT INTO extractions VALUES(?,?,?,?,?)",
                    (row[0], PARSER_VERSION, value["html_hash"], facts, digest(facts)))
            count += 1
        return count

    def membership(self, seed, cards, snapshots, *, complete):
        if not complete:
            return
        with self.db:
            if complete:
                self.db.execute("UPDATE members SET visible=0 WHERE seed=?", (seed,))
            for sid, card in cards.items():
                snap = snapshots[sid]
                at = self.db.execute("SELECT observed_at FROM snapshots WHERE id=?", (snap,)).fetchone()[0]
                self.db.execute("INSERT OR REPLACE INTO members VALUES(?,?,?,?,?,1)",
                                (seed, sid, snap, jsdump(card), at))
                self.db.execute("INSERT OR IGNORE INTO details VALUES(?,NULL,'pending',NULL,NULL)", (sid,))

    def discovery(self, seed, *, refresh=False):
        row = self.db.execute("SELECT * FROM inventories WHERE seed=?", (seed,)).fetchone()
        if row and row["status"] == "complete" and not refresh:
            return {**json.loads(row["report"]), "cached": True}
        with self.db:
            if refresh or row is None:
                self.db.execute("DELETE FROM staged_cards WHERE seed=?", (seed,))
                self.db.execute("DELETE FROM frontier WHERE seed=?", (seed,))
                self.db.execute("INSERT OR REPLACE INTO inventories VALUES(?,'pending',NULL)", (seed,))
                self.db.execute("INSERT INTO frontier VALUES(?,?,'pending',NULL,NULL)", (seed, seed))
            else:
                self.db.execute("UPDATE frontier SET status='pending',error=NULL WHERE seed=? AND status='failed'", (seed,))
        return None

    def next_page(self, seed):
        return self.db.execute("SELECT url FROM frontier WHERE seed=? AND status='pending' ORDER BY rowid LIMIT 1", (seed,)).fetchone()

    def stage_page(self, seed, url, snap, facts, *, max_pages, max_pending, max_tours):
        # Entire page admission is transactional; rejected units stay pending.
        with self.db:
            existing = {r[0] for r in self.db.execute("SELECT url FROM frontier WHERE seed=?", (seed,))}
            additions = set(facts["pages"]) - existing
            pending = self.db.execute("SELECT COUNT(*) FROM frontier WHERE seed=? AND status='pending' AND url!=?", (seed, url)).fetchone()[0]
            count = self.db.execute("SELECT COUNT(*) FROM staged_cards WHERE seed=?", (seed,)).fetchone()[0]
            new_cards = [c for c in facts["cards"] if not self.db.execute(
                "SELECT 1 FROM staged_cards WHERE seed=? AND service_id=?", (seed, c["service_id"])).fetchone()]
            if len(existing) + len(additions) > max_pages or pending + len(additions) > max_pending or count + len(new_cards) > max_tours:
                raise ValueError("Hipersia discovery admission cap exceeded")
            for target in sorted(additions):
                self.db.execute("INSERT INTO frontier VALUES(?,?,'pending',NULL,NULL)", (seed, target))
            for card in facts["cards"]:
                self.db.execute("INSERT OR REPLACE INTO staged_cards VALUES(?,?,?,?)", (seed, card["service_id"], snap, jsdump(card)))
            self.db.execute("UPDATE frontier SET status='complete',snapshot_id=?,error=NULL WHERE seed=? AND url=?", (snap, seed, url))

    def page_failed(self, seed, url, error):
        with self.db:
            self.db.execute("UPDATE frontier SET status='failed',error=? WHERE seed=? AND url=?", (error, seed, url))

    def finish_discovery(self, seed, errors):
        totals, unknown = set(), False
        for row in self.db.execute("SELECT snapshot_id FROM frontier WHERE seed=? AND status='complete'", (seed,)):
            facts = self.get_snapshot(row[0])["facts"]
            totals.add(facts["total"])
            unknown |= facts["unknown_paging"]
        pages = self.db.execute("SELECT COUNT(*) FROM frontier WHERE seed=? AND status='complete'", (seed,)).fetchone()[0]
        pending = self.db.execute("SELECT COUNT(*) FROM frontier WHERE seed=? AND status!='complete'", (seed,)).fetchone()[0]
        tours = self.db.execute("SELECT COUNT(*) FROM staged_cards WHERE seed=?", (seed,)).fetchone()[0]
        complete = not errors and not pending and not unknown and len(totals) == 1 and tours == next(iter(totals))
        report = {"seed": seed, "pages": pages, "pending_pages": pending, "declared_totals": sorted(totals),
                  "tours": tours, "completeness": "complete" if complete else "partial", "errors": errors, "cached": False}
        with self.db:
            if complete:
                self.db.execute("UPDATE members SET visible=0 WHERE seed=?", (seed,))
                self.db.execute("""INSERT OR REPLACE INTO members
                    SELECT c.seed,c.service_id,c.snapshot_id,c.card,s.observed_at,1
                    FROM staged_cards c JOIN snapshots s ON s.id=c.snapshot_id WHERE c.seed=?""", (seed,))
                self.db.execute("INSERT OR IGNORE INTO details SELECT service_id,NULL,'pending',NULL,NULL FROM staged_cards WHERE seed=?", (seed,))
            self.db.execute("UPDATE inventories SET status=?,report=? WHERE seed=?", ("complete" if complete else "pending", jsdump(report), seed))
        return report

    def collection_references(self, seeds):
        placeholders = ','.join('?' for _ in seeds)
        yield from self.db.execute(f"""SELECT d.service_id,d.snapshot_id,d.status FROM details d WHERE EXISTS
          (SELECT 1 FROM members m WHERE m.service_id=d.service_id AND m.visible=1 AND m.seed IN ({placeholders}))
          ORDER BY d.service_id LIMIT 2001""", seeds)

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
            source = self.get_snapshot(m["snapshot_id"])
            card = next((c for c in source["facts"]["cards"] if c["service_id"] == sid), None)
            if card is None:
                card = {**json.loads(m["card"]), "association_status": "unknown"}
            memberships.append({"seed": m["seed"], "visible": bool(m["visible"]),
                                "card": card, "source": source})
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
        extractions = 0
        if self.has_extractions:
            for row in self.db.execute("SELECT e.*,s.html_hash AS source_hash FROM extractions e JOIN snapshots s ON s.id=e.snapshot_id"):
                extractions += 1
                if digest(row["facts"]) != row["facts_hash"] or row["html_hash"] != row["source_hash"]:
                    failures.append(row["snapshot_id"] + ":" + row["parser_version"])
        return {"passed": integrity == "ok" and not foreign and not failures,
                "integrity": integrity, "foreign_key_violations": foreign,
                "snapshots_checked": checked, "extractions_checked": extractions, "checksum_failures": failures}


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
