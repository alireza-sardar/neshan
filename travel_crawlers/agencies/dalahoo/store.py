"""Incremental sanitized archive and staged primary membership, separate from catalog."""
import hashlib
import gzip
import json
import os
import sqlite3
from pathlib import Path
from travel_crawlers.core.serialization import utc

class Store:
    def __init__(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.db=sqlite3.connect(path);self.db.row_factory=sqlite3.Row
        os.chmod(path,0o600)
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS units(id TEXT PRIMARY KEY,url TEXT NOT NULL,listing_json TEXT,
          listing_at TEXT,raw_gzip BLOB,detail_at TEXT,status TEXT DEFAULT 'pending',error TEXT);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS captures(id TEXT,hash TEXT,at TEXT,raw_gzip BLOB,PRIMARY KEY(id,hash));
        ''')
        from .sitemap import SCHEMA
        self.db.executescript(SCHEMA)
        from .qualification import SCHEMA as QUALIFICATION_SCHEMA
        self.db.executescript(QUALIFICATION_SCHEMA)
        with self.db:
            self.db.execute("UPDATE units SET status='retired',error=NULL WHERE id IN (SELECT id FROM qualification WHERE status='retired')")
            self.db.execute("UPDATE qualification SET reasons=? WHERE status='retired' AND reasons=?",
                (json.dumps(['trip_redirected_to_retired_target']),json.dumps(['trip_redirected_to_destination'])))

    def commit_listings(self,records,at):
        with self.db:
            self.db.execute('UPDATE units SET listing_json=NULL,listing_at=NULL')
            for id,record in records.items():
                self.db.execute('''INSERT INTO units(id,url,listing_json,listing_at) VALUES(?,?,?,?)
                    ON CONFLICT(id) DO UPDATE SET url=excluded.url,listing_json=excluded.listing_json,listing_at=excluded.listing_at''',
                    (id,record['url'],json.dumps(record,ensure_ascii=False),at))
            self.db.execute("INSERT OR REPLACE INTO meta VALUES('discovery_at',?)",(at,))

    def add_url(self,id,url,*,commit=True):
        self.db.execute('INSERT OR IGNORE INTO units(id,url) VALUES(?,?)',(id,url))
        if commit:self.db.commit()

    def get(self,id):
        return self.db.execute('SELECT * FROM units WHERE id=?',(id,)).fetchone()

    def save(self,id,payload,at):
        body=json.dumps(payload,ensure_ascii=False,allow_nan=False).encode()
        if len(body)>512*1024:
            raise ValueError('raw_group_size_limit')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO captures VALUES(?,?,?,?)',(id,hashlib.sha256(body).hexdigest(),at,gzip.compress(body)))
            self.db.execute("UPDATE units SET raw_gzip=?,detail_at=?,status='complete',error=NULL WHERE id=?",(gzip.compress(body),at,id))

    def fail(self,id,kind):
        with self.db:
            self.db.execute("UPDATE units SET status='failed',error=? WHERE id=?",(kind,id))

    def rows(self,ids=(),archive_only=True,listed_only=False):
        query='SELECT id,url FROM units'
        params=()
        if ids:
            query+=' WHERE id IN ('+','.join('?' for _ in ids)+')';params=tuple(ids)
            if listed_only:query+=' AND listing_at IS NOT NULL'
        elif listed_only:
            query+=' WHERE listing_at IS NOT NULL'
        elif not archive_only:
            query+=""" WHERE listing_at IS NOT NULL OR EXISTS (SELECT 1 FROM sitemap_trips s
                WHERE s.run_id=(SELECT max(id) FROM sitemap_runs) AND s.trip_id=units.id)"""
        else:
            query+=' WHERE raw_gzip IS NOT NULL'
        cursor=self.db.execute(query+" ORDER BY (listing_at IS NULL),(status='complete'),id LIMIT 10001",params)
        while batch:=cursor.fetchmany(50):
            yield from batch

    @staticmethod
    def raw(row):
        return json.loads(gzip.decompress(row['raw_gzip'])) if row['raw_gzip'] else None

    def status(self):
        return {'units':self.db.execute('SELECT count(*) FROM units').fetchone()[0],
                'listed':self.db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL').fetchone()[0],
                'states':dict(self.db.execute('SELECT status,count(*) FROM units GROUP BY status'))}

    def close(self):
        self.db.close()
