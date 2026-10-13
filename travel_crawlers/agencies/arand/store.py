"""Incremental Arand archive, independent of shared catalog checkpoints."""
import gzip
import hashlib
import json
import os
import sqlite3
from pathlib import Path


SCHEMA = '''
CREATE TABLE IF NOT EXISTS units(id TEXT PRIMARY KEY,url TEXT NOT NULL,listing_json TEXT,listing_at TEXT,
 raw_gzip BLOB,detail_at TEXT,status TEXT NOT NULL DEFAULT 'pending',decision TEXT,error TEXT);
CREATE TABLE IF NOT EXISTS captures(id TEXT,hash TEXT,at TEXT,raw_gzip BLOB,PRIMARY KEY(id,hash));
CREATE TABLE IF NOT EXISTS maps(url TEXT PRIMARY KEY,parent TEXT,status TEXT NOT NULL,checked_at TEXT,hash TEXT,
 kind TEXT,records INTEGER DEFAULT 0,error TEXT);
CREATE TABLE IF NOT EXISTS map_urls(map_url TEXT,url TEXT,family TEXT,PRIMARY KEY(map_url,url));
CREATE TABLE IF NOT EXISTS map_families(map_url TEXT,family TEXT,records INTEGER NOT NULL,
 PRIMARY KEY(map_url,family));
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
'''


class Store:
    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        os.chmod(path, 0o600)
        self.db.executescript(SCHEMA)

    def commit_listings(self, records, at):
        with self.db:
            self.db.execute('UPDATE units SET listing_json=NULL,listing_at=NULL')
            for identity, record in records.items():
                self.db.execute('''INSERT INTO units(id,url,listing_json,listing_at) VALUES(?,?,?,?)
                    ON CONFLICT(id) DO UPDATE SET url=excluded.url,listing_json=excluded.listing_json,listing_at=excluded.listing_at''',
                    (identity, record['url'], json.dumps(record, ensure_ascii=False), at))
            self.db.execute("INSERT OR REPLACE INTO meta VALUES('listing_at',?)", (at,))

    def add_url(self, identity, url):
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO units(id,url) VALUES(?,?)', (identity, url))

    def get(self, identity):
        return self.db.execute('SELECT * FROM units WHERE id=?', (identity,)).fetchone()

    def save(self, identity, payload, at):
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        if len(body) > 512*1024:
            raise ValueError('raw_group_size_limit')
        compressed = gzip.compress(body)
        digest = hashlib.sha256(body).hexdigest()
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO captures VALUES(?,?,?,?)', (identity, digest, at, compressed))
            self.db.execute("UPDATE units SET raw_gzip=?,detail_at=?,status='complete',error=NULL WHERE id=?", (compressed, at, identity))

    def decision(self, identity, status, reasons):
        with self.db:
            self.db.execute('UPDATE units SET decision=? WHERE id=?', (json.dumps({'status':status,'reasons':reasons}), identity))

    def fail(self, identity, reason):
        with self.db:
            self.db.execute("UPDATE units SET status='failed',error=? WHERE id=?", (reason, identity))

    @staticmethod
    def raw(row):
        return json.loads(gzip.decompress(row['raw_gzip'])) if row and row['raw_gzip'] else None

    def rows(self, ids=(), *, listed_only=False):
        sql = 'SELECT id,url,listing_json,listing_at,status,detail_at FROM units'
        args = ()
        if ids:
            sql += ' WHERE id IN (' + ','.join('?' for _ in ids) + ')'
            args = tuple(ids)
        elif listed_only:
            sql += ' WHERE listing_at IS NOT NULL'
        sql += ''' ORDER BY (listing_at IS NULL),
            CASE json_extract(listing_json,'$.categories[0]')
                WHEN 2 THEN 0 WHEN 3 THEN 1 WHEN 1 THEN 2 WHEN 4 THEN 3 ELSE 4 END,
            id LIMIT 2001'''
        cursor = self.db.execute(sql, args)
        while batch := cursor.fetchmany(50):
            yield from batch

    def summary(self):
        return dict(candidates=self.db.execute('SELECT count(*) FROM units').fetchone()[0],
            listed=self.db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL').fetchone()[0],
            details=self.db.execute('SELECT count(*) FROM units WHERE detail_at IS NOT NULL').fetchone()[0],
            decisions=dict(self.db.execute('SELECT coalesce(json_extract(decision,"$.status"),"pending"),count(*) FROM units GROUP BY 1')),
            maps=dict(self.db.execute('SELECT status,count(*) FROM maps GROUP BY status')),
            sitemap_candidates=self.db.execute("SELECT count(DISTINCT url) FROM map_urls WHERE family='tour'").fetchone()[0])

    def close(self):
        self.db.close()
