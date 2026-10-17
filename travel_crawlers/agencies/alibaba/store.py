"""Incremental private evidence/frontier store, separate from normalized catalogs."""
import json
import os
import sqlite3
from pathlib import Path

from travel_crawlers.core.serialization import jsdump, redact


class Store:
    def __init__(self,path):
        path=Path(path)
        path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path)
        os.chmod(path,0o600)
        self.db.row_factory=sqlite3.Row
        self.db.executescript('''
          CREATE TABLE IF NOT EXISTS units(
            id TEXT PRIMARY KEY,kind TEXT NOT NULL,url TEXT NOT NULL,payload TEXT NOT NULL,
            observed_at TEXT NOT NULL,decision TEXT,reasons TEXT);
          CREATE TABLE IF NOT EXISTS frontier(
            kind TEXT NOT NULL,key TEXT NOT NULL,parent TEXT,status TEXT NOT NULL DEFAULT 'pending',
            payload TEXT,error TEXT,checked_at TEXT,PRIMARY KEY(kind,key));
          CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,started_at TEXT,finished_at TEXT,report TEXT);
          CREATE TABLE IF NOT EXISTS choice_decisions(
            unit_id TEXT NOT NULL,choice_id TEXT NOT NULL,decision TEXT NOT NULL,reasons TEXT NOT NULL,
            PRIMARY KEY(unit_id,choice_id));
        ''')

    def save(self,key,kind,url,payload,at):
        with self.db:
            self.db.execute('''INSERT INTO units(id,kind,url,payload,observed_at) VALUES(?,?,?,?,?)
              ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,url=excluded.url,
              payload=excluded.payload,observed_at=excluded.observed_at,decision=NULL,reasons=NULL''',
              (key,kind,url,jsdump(redact(payload)),at))

    def add(self,kind,key,parent=None):
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO frontier(kind,key,parent) VALUES(?,?,?)',(kind,key,parent))

    def finish(self,kind,key,payload,at,error=None):
        with self.db:
            self.db.execute('UPDATE frontier SET status=?,payload=?,checked_at=?,error=? WHERE kind=? AND key=?',
                ('failed' if error else 'complete',jsdump(redact(payload)),at,error,kind,key))

    def get(self,key):
        return self.db.execute('SELECT * FROM units WHERE id=?',(key,)).fetchone()

    def frontier(self,kind,key):
        row=self.db.execute('SELECT * FROM frontier WHERE kind=? AND key=?',(kind,key)).fetchone()
        if not row:return None
        value=dict(row)
        value['payload']=json.loads(value['payload']) if value['payload'] else None
        return value

    def frontiers(self,kind):
        for row in self.db.execute('SELECT * FROM frontier WHERE kind=? ORDER BY key',(kind,)):
            value=dict(row)
            value['payload']=json.loads(value['payload']) if value['payload'] else None
            yield value

    def rows(self,keys=()):
        # Cursor streams; no whole-archive list.
        for row in self.db.execute('SELECT * FROM units ORDER BY id'):
            if not keys or row['id'] in keys:
                yield row

    def decision(self,key,reasons):
        with self.db:
            self.db.execute('UPDATE units SET decision=?,reasons=? WHERE id=?',
                ('noncurrent' if reasons else 'current',jsdump(reasons),key))

    def choice_decisions(self,key,choices):
        with self.db:
            self.db.execute('DELETE FROM choice_decisions WHERE unit_id=?',(key,))
            self.db.executemany('INSERT INTO choice_decisions VALUES(?,?,?,?)',
                ((key,choice,'rejected' if reasons else 'eligible',jsdump(reasons))
                 for choice,reasons in choices.items()))

    def summary(self):
        reasons={}
        for row in self.db.execute('SELECT reasons FROM units WHERE reasons IS NOT NULL'):
            for reason in json.loads(row[0]):reasons[reason]=reasons.get(reason,0)+1
        choice_reasons={}
        for row in self.db.execute('SELECT reasons FROM choice_decisions WHERE decision="rejected"'):
            for reason in json.loads(row[0]):choice_reasons[reason]=choice_reasons.get(reason,0)+1
        return dict(units=self.db.execute('SELECT count(*) FROM units').fetchone()[0],
            decisions=dict(self.db.execute('SELECT coalesce(decision,"pending"),count(*) FROM units GROUP BY decision')),
            reasons_overlapping=reasons,
            choice_decisions=dict(self.db.execute('SELECT decision,count(*) FROM choice_decisions GROUP BY decision')),
            choice_reasons_overlapping=choice_reasons,frontier=[dict(x) for x in self.db.execute(
                'SELECT kind,status,count(*) AS count FROM frontier GROUP BY kind,status')])

    def close(self):
        self.db.close()
