import gzip
import json
import os
import sqlite3
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS windows(
 id TEXT PRIMARY KEY, query_json TEXT NOT NULL, result_gzip BLOB,
 observed_at TEXT, status TEXT NOT NULL, reason TEXT
);
CREATE INDEX IF NOT EXISTS windows_status ON windows(status);
CREATE TABLE IF NOT EXISTS window_pages(
 window_id TEXT NOT NULL, page_index INTEGER NOT NULL, result_gzip BLOB NOT NULL,
 PRIMARY KEY(window_id, page_index)
);
'''

class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        os.chmod(self.path, 0o600)
        self.db.executescript(SCHEMA)

    def save(self, key, query, result, at, status, reason=None):
        raw = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode() if result is not None else None
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO windows VALUES(?,?,?,?,?,?)',
                (key, json.dumps(query, ensure_ascii=False, separators=(',', ':')),
                 gzip.compress(raw) if raw else None, at, status, reason))

    def reset_pages(self, key):
        with self.db:
            self.db.execute('DELETE FROM window_pages WHERE window_id=?', (key,))

    def save_page(self, key, page_index, result):
        raw = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO window_pages VALUES(?,?,?)',
                (key, page_index, gzip.compress(raw)))

    def page_payloads(self, key):
        for row in self.db.execute('SELECT result_gzip FROM window_pages WHERE window_id=? ORDER BY page_index', (key,)):
            yield json.loads(gzip.decompress(row['result_gzip']))

    def rows(self):
        return self.db.execute('SELECT * FROM windows WHERE result_gzip IS NOT NULL ORDER BY id')

    def fresh_terminal(self, key, now, max_age_seconds=20*3600):
        row = self.db.execute("SELECT observed_at,status FROM windows WHERE id=?", (key,)).fetchone()
        if not row or row['status'] not in ('positive', 'empty') or not row['observed_at']:
            return False
        from datetime import datetime, timezone
        try:
            observed = datetime.fromisoformat(row['observed_at'].replace('Z', '+00:00'))
        except ValueError:
            return False
        return (now - observed).total_seconds() < max_age_seconds

    def coverage(self):
        return {row['status']: row['count'] for row in self.db.execute(
            'SELECT status, count(*) AS count FROM windows GROUP BY status')}

    def close(self):
        self.db.close()
