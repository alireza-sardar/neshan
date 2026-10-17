"""Incremental source archive independent of normalized catalog checkpoints."""
import gzip
import hashlib
import json
import os
import sqlite3
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS units(id TEXT PRIMARY KEY,url TEXT NOT NULL,family TEXT NOT NULL,
 listing_json TEXT,listing_at TEXT,raw_gzip BLOB,detail_at TEXT,
 status TEXT NOT NULL DEFAULT 'pending',decision TEXT,error TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS units_url ON units(url);
CREATE TABLE IF NOT EXISTS captures(id TEXT,hash TEXT,at TEXT,raw_gzip BLOB,PRIMARY KEY(id,hash));
CREATE TABLE IF NOT EXISTS maps(url TEXT PRIMARY KEY,parent TEXT,status TEXT NOT NULL,checked_at TEXT,
 hash TEXT,kind TEXT,records INTEGER DEFAULT 0,error TEXT);
CREATE TABLE IF NOT EXISTS map_urls(map_url TEXT,url TEXT,family TEXT,PRIMARY KEY(map_url,url));
CREATE TABLE IF NOT EXISTS aliases(url TEXT PRIMARY KEY,target TEXT NOT NULL,checked_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
'''


class Store:
    def __init__(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.db=sqlite3.connect(path)
        self.db.row_factory=sqlite3.Row
        os.chmod(path,0o600)
        self.db.executescript(SCHEMA)

    def commit_listings(self,records,at):
        with self.db:
            self.db.execute('UPDATE units SET listing_json=NULL,listing_at=NULL')
            for record in records.values():
                old=self.db.execute('SELECT id FROM units WHERE url=?',(record['url'],)).fetchone()
                if old:
                    if old['id']!=record['id']:
                        if self.db.execute('SELECT 1 FROM units WHERE id=?',(record['id'],)).fetchone():
                            raise ValueError('narvan_listing_identity_conflict')
                        self.db.execute('UPDATE captures SET id=? WHERE id=?',(record['id'],old['id']))
                        self.db.execute('UPDATE units SET id=? WHERE url=?',(record['id'],record['url']))
                    self.db.execute('''UPDATE units SET listing_json=?,listing_at=?,family=? WHERE url=?''',
                        (json.dumps(record,ensure_ascii=False),at,record['family'],record['url']))
                else:
                    self.db.execute('INSERT INTO units(id,url,family,listing_json,listing_at) VALUES(?,?,?,?,?)',
                        (record['id'],record['url'],record['family'],json.dumps(record,ensure_ascii=False),at))
            self.db.execute("INSERT OR REPLACE INTO meta VALUES('listing_at',?)",(at,))

    def refresh_selected_listings(self,records,urls,at):
        """Update only an explicit cohort after both aggregate pages succeeded."""
        with self.db:
            for url in urls:
                record=records.get(url)
                old=self.db.execute('SELECT id FROM units WHERE url=?',(url,)).fetchone()
                if record is None:
                    if old:self.db.execute('UPDATE units SET listing_json=NULL,listing_at=NULL WHERE url=?',(url,))
                    continue
                if old and old['id']!=record['id']:
                    raise ValueError('narvan_selected_listing_identity_conflict')
                if old:
                    self.db.execute('UPDATE units SET listing_json=?,listing_at=?,family=? WHERE url=?',
                        (json.dumps(record,ensure_ascii=False),at,record['family'],url))
                else:
                    self.db.execute('INSERT INTO units(id,url,family,listing_json,listing_at) VALUES(?,?,?,?,?)',
                        (record['id'],url,record['family'],json.dumps(record,ensure_ascii=False),at))

    def add_url(self,url,family):
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO units(id,url,family) VALUES(?,?,?)',('url:'+url.split('://',1)[1],url,family))

    def exclude_url(self,url):
        with self.db:
            self.db.execute('''UPDATE units SET family='non_tour_product',status='excluded',
                decision=? WHERE url=? AND listing_at IS NULL''',
                (json.dumps({'status':'noncurrent','reasons':['source_non_tour_product_family']}),url))

    def get(self,identity):
        return self.db.execute('SELECT * FROM units WHERE id=?',(identity,)).fetchone()

    def rows(self,ids=(),*,listed_only=False,include_aliases=False):
        sql="SELECT id,url,family,listing_json,listing_at,detail_at,status FROM units WHERE family IN ('domestic','international')"
        args=()
        if ids:
            sql+=' AND id IN ('+','.join('?' for _ in ids)+')';args=tuple(ids)
        elif listed_only:
            sql+=' AND listing_at IS NOT NULL'
        if not include_aliases:
            sql+=' AND url NOT IN (SELECT url FROM aliases)'
        sql+=' ORDER BY (listing_at IS NULL),family,id'
        cursor=self.db.execute(sql,args)
        while batch:=cursor.fetchmany(50):
            yield from batch

    def save(self,identity,payload,at):
        body=json.dumps(payload,ensure_ascii=False,allow_nan=False).encode()
        if len(body)>512*1024:
            raise ValueError('raw_group_size_limit')
        packed=gzip.compress(body)
        digest=hashlib.sha256(body).hexdigest()
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO captures VALUES(?,?,?,?)',(identity,digest,at,packed))
            self.db.execute("UPDATE units SET raw_gzip=?,detail_at=?,status='complete',error=NULL WHERE id=?",
                (packed,at,identity))

    @staticmethod
    def raw(row):
        return json.loads(gzip.decompress(row['raw_gzip'])) if row and row['raw_gzip'] else None

    def decision(self,identity,status,reasons):
        with self.db:
            self.db.execute('UPDATE units SET decision=? WHERE id=?',
                (json.dumps({'status':status,'reasons':reasons}),identity))

    def fail(self,identity,reason):
        with self.db:
            self.db.execute("UPDATE units SET status='failed',error=? WHERE id=?",(reason,identity))

    def record_alias(self,identity,url,target,at):
        if not self.db.execute('SELECT 1 FROM units WHERE url=?',(target,)).fetchone():
            raise ValueError('narvan_redirect_target_not_discovered')
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO aliases VALUES(?,?,?)',(url,target,at))
            self.db.execute("UPDATE units SET status='alias',error=NULL,decision=? WHERE id=?",
                (json.dumps({'status':'noncurrent','reasons':['redirect_alias'],'target':target}),identity))

    def summary(self):
        return dict(candidates=self.db.execute("SELECT count(*) FROM units WHERE family IN ('domestic','international')").fetchone()[0],
            excluded_non_tour=self.db.execute("SELECT count(*) FROM units WHERE family='non_tour_product'").fetchone()[0],
            redirect_aliases=self.db.execute('SELECT count(*) FROM aliases').fetchone()[0],
            listed=self.db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL').fetchone()[0],
            details=self.db.execute('SELECT count(*) FROM units WHERE detail_at IS NOT NULL').fetchone()[0],
            decisions=dict(self.db.execute('SELECT coalesce(json_extract(decision,"$.status"),"pending"),count(*) FROM units GROUP BY 1')),
            maps=dict(self.db.execute('SELECT status,count(*) FROM maps GROUP BY status')))

    def close(self):
        self.db.close()
