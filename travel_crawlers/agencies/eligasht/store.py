import gzip
import json
import os
import sqlite3
import uuid
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS windows(
 id TEXT PRIMARY KEY, query_json TEXT NOT NULL, result_gzip BLOB,
 observed_at TEXT, status TEXT NOT NULL, reason TEXT,
 active_generation TEXT
);
CREATE INDEX IF NOT EXISTS windows_status ON windows(status);
CREATE TABLE IF NOT EXISTS window_pages(
 window_id TEXT NOT NULL, generation TEXT NOT NULL DEFAULT '', page_index INTEGER NOT NULL,
 result_gzip BLOB NOT NULL, PRIMARY KEY(window_id, generation, page_index)
);
CREATE TABLE IF NOT EXISTS room_pages(
 window_id TEXT NOT NULL, generation TEXT NOT NULL, hotel_id TEXT NOT NULL,
 result_gzip BLOB NOT NULL, PRIMARY KEY(window_id, generation, hotel_id)
);
CREATE TABLE IF NOT EXISTS room_expansions(
 window_id TEXT NOT NULL, search_key TEXT NOT NULL, flight_ids TEXT NOT NULL, hotel_id TEXT NOT NULL,
 observed_at TEXT NOT NULL, result_gzip BLOB NOT NULL,
 PRIMARY KEY(window_id, search_key, flight_ids, hotel_id)
);
CREATE TABLE IF NOT EXISTS room_cursors(window_id TEXT PRIMARY KEY, cursor INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS flight_expansions(
 window_id TEXT NOT NULL, search_key TEXT NOT NULL, flight_ids TEXT NOT NULL, hotel_id TEXT NOT NULL, offer_id TEXT NOT NULL,
 observed_at TEXT NOT NULL, result_gzip BLOB NOT NULL,
 PRIMARY KEY(window_id, search_key, flight_ids, hotel_id, offer_id)
);
CREATE TABLE IF NOT EXISTS flight_cursors(window_id TEXT PRIMARY KEY, cursor INTEGER NOT NULL DEFAULT 0);

'''

class Store:
    def __init__(self, path):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(self.path); self.db.row_factory = sqlite3.Row; os.chmod(self.path, 0o600)
        self.db.executescript(SCHEMA)
        columns={r['name'] for r in self.db.execute('PRAGMA table_info(windows)')}
        if 'active_generation' not in columns:
            with self.db: self.db.execute('ALTER TABLE windows ADD COLUMN active_generation TEXT')
        columns={r['name'] for r in self.db.execute('PRAGMA table_info(window_pages)')}
        if 'generation' not in columns:  # legacy archive: leave rows readable as generation ''
            with self.db:
                self.db.execute('ALTER TABLE window_pages RENAME TO window_pages_legacy')
                self.db.execute('CREATE TABLE window_pages(window_id TEXT NOT NULL, generation TEXT NOT NULL DEFAULT \'\', page_index INTEGER NOT NULL, result_gzip BLOB NOT NULL, PRIMARY KEY(window_id,generation,page_index))')
                self.db.execute('INSERT INTO window_pages(window_id,generation,page_index,result_gzip) SELECT window_id,\'\',page_index,result_gzip FROM window_pages_legacy')
                self.db.execute('DROP TABLE window_pages_legacy')

        # A 348aebf archive used pages without a generation. Treat its complete
        # page set as the active legacy generation, never as an empty window.
        with self.db:
            self.db.execute("UPDATE windows SET active_generation='' WHERE active_generation IS NULL AND id IN (SELECT DISTINCT window_id FROM window_pages WHERE generation='')")

    @staticmethod
    def _pack(result): return gzip.compress(json.dumps(result,ensure_ascii=False,separators=(',',':')).encode())
    @staticmethod
    def _unpack(blob): return json.loads(gzip.decompress(blob))

    def save(self,key,query,result,at,status,reason=None,generation=None):
        raw=self._pack(result) if result is not None else None
        with self.db:
            self.db.execute('''INSERT INTO windows(id,query_json,result_gzip,observed_at,status,reason,active_generation)
              VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET query_json=excluded.query_json,result_gzip=excluded.result_gzip,
              observed_at=excluded.observed_at,status=excluded.status,reason=excluded.reason,
              active_generation=COALESCE(excluded.active_generation,windows.active_generation)''',
              (key,json.dumps(query,ensure_ascii=False,separators=(',',':')),raw,at,status,reason,generation))

    def begin_capture(self,key): return uuid.uuid4().hex
    def save_capture_page(self,key,generation,page_index,result):
        with self.db: self.db.execute('INSERT OR REPLACE INTO window_pages VALUES(?,?,?,?)',(key,generation,page_index,self._pack(result)))
    def room_cursor(self, key):
        row=self.db.execute('SELECT cursor FROM room_cursors WHERE window_id=?',(key,)).fetchone(); return int(row['cursor']) if row else 0
    def set_room_cursor(self,key,cursor):
        with self.db: self.db.execute('INSERT INTO room_cursors(window_id,cursor) VALUES(?,?) ON CONFLICT(window_id) DO UPDATE SET cursor=excluded.cursor',(key,cursor))
    def save_room_expansion(self,key,search_key,flight_ids,hotel_id,at,result):
        with self.db: self.db.execute('INSERT OR REPLACE INTO room_expansions VALUES(?,?,?,?,?,?)',(key,search_key,'|'.join(flight_ids),str(hotel_id),at,self._pack(result)))
    def room_expansion(self,key,search_key,flight_ids,hotel_id,now,max_age_seconds=20*3600):
        row=self.db.execute('SELECT observed_at,result_gzip FROM room_expansions WHERE window_id=? AND search_key=? AND flight_ids=? AND hotel_id=?',(key,search_key,'|'.join(flight_ids),str(hotel_id))).fetchone()
        if not row: return None
        from datetime import datetime
        try: age=(now-datetime.fromisoformat(row['observed_at'].replace('Z','+00:00'))).total_seconds()
        except ValueError: return None
        return self._unpack(row['result_gzip']) if 0<=age<max_age_seconds else None
    def flight_cursor(self, key):
        row=self.db.execute('SELECT cursor FROM flight_cursors WHERE window_id=?',(key,)).fetchone(); return int(row['cursor']) if row else 0
    def set_flight_cursor(self,key,cursor):
        with self.db: self.db.execute('INSERT INTO flight_cursors(window_id,cursor) VALUES(?,?) ON CONFLICT(window_id) DO UPDATE SET cursor=excluded.cursor',(key,cursor))
    def save_flight_expansion(self,key,search_key,flight_ids,hotel_id,offer_id,at,result):
        with self.db: self.db.execute('INSERT OR REPLACE INTO flight_expansions VALUES(?,?,?,?,?,?,?)',(key,search_key,'|'.join(flight_ids),str(hotel_id),str(offer_id),at,self._pack(result)))
    def flight_expansion_map(self,key,search_key,flight_ids,now,max_age_seconds=20*3600):
        from datetime import datetime
        result={}
        for row in self.db.execute('SELECT hotel_id,offer_id,observed_at,result_gzip FROM flight_expansions WHERE window_id=? AND search_key=? AND flight_ids=?',(key,search_key,'|'.join(flight_ids))):
            try: age=(now-datetime.fromisoformat(row['observed_at'].replace('Z','+00:00'))).total_seconds()
            except ValueError: continue
            if 0 <= age < max_age_seconds: result[(str(row['hotel_id']),str(row['offer_id']))]=self._unpack(row['result_gzip'])
        return result
    def save_room_page(self,key,generation,hotel_id,result):
        with self.db: self.db.execute('INSERT OR REPLACE INTO room_pages VALUES(?,?,?,?)',(key,generation,str(hotel_id),self._pack(result)))
    def capture_page_indices(self,key,generation):
        return [r['page_index'] for r in self.db.execute('SELECT page_index FROM window_pages WHERE window_id=? AND generation=? ORDER BY page_index',(key,generation))]
    def promote_capture(self,key,generation,expected_pages):
        actual=self.capture_page_indices(key,generation)
        if actual != list(range(1,expected_pages+1)): raise ValueError('incomplete_capture_generation')
        with self.db:
            prior=self.db.execute('SELECT active_generation FROM windows WHERE id=?',(key,)).fetchone()
            if prior is None: raise ValueError('capture_manifest_missing')
            prior_generation=(prior['active_generation'] if prior and prior['active_generation'] is not None else '')
            self.db.execute('UPDATE windows SET active_generation=? WHERE id=?',(generation,key))
            # Keep the current and immediately prior complete base snapshots.  A
            # legacy generation remains the previous snapshot until replaced.
            keep=(generation, prior_generation)
            marks=','.join('?' for _ in keep)
            self.db.execute(f'DELETE FROM window_pages WHERE window_id=? AND generation NOT IN ({marks})',(key,*keep))
            self.db.execute(f'DELETE FROM room_pages WHERE window_id=? AND generation NOT IN ({marks})',(key,*keep))
    def save_page(self,key,page_index,result): self.save_capture_page(key,'',page_index,result)  # legacy fixture helper
    def page_payloads(self,key):
        row=self.db.execute('SELECT active_generation FROM windows WHERE id=?',(key,)).fetchone(); generation=(row['active_generation'] if row and row['active_generation'] else '')
        for row in self.db.execute('SELECT result_gzip FROM window_pages WHERE window_id=? AND generation=? ORDER BY page_index',(key,generation)):
            yield self._unpack(row['result_gzip'])
    def page_count(self,key):
        row=self.db.execute('SELECT active_generation FROM windows WHERE id=?',(key,)).fetchone(); generation=(row['active_generation'] if row and row['active_generation'] else '')
        return int(self.db.execute('SELECT count(*) FROM window_pages WHERE window_id=? AND generation=?',(key,generation)).fetchone()[0])
    def page_payloads_for_generation(self,key,generation):
        for row in self.db.execute('SELECT result_gzip FROM window_pages WHERE window_id=? AND generation=? ORDER BY page_index',(key,generation)):
            yield self._unpack(row['result_gzip'])
    def room_expansion_map(self,key,search_key,flight_ids,now,max_age_seconds=20*3600):
        result={}
        for row in self.db.execute('SELECT hotel_id,observed_at,result_gzip FROM room_expansions WHERE window_id=? AND search_key=? AND flight_ids=?',(key,search_key,'|'.join(flight_ids))):
            from datetime import datetime
            try: age=(now-datetime.fromisoformat(row['observed_at'].replace('Z','+00:00'))).total_seconds()
            except ValueError: continue
            if 0<=age<max_age_seconds: result[str(row['hotel_id'])]=self._unpack(row['result_gzip'])
        return result
    def room_payload(self,key,hotel_id):
        row=self.db.execute('SELECT active_generation FROM windows WHERE id=?',(key,)).fetchone(); generation=(row['active_generation'] if row and row['active_generation'] else '')
        row=self.db.execute('SELECT result_gzip FROM room_pages WHERE window_id=? AND generation=? AND hotel_id=?',(key,generation,str(hotel_id))).fetchone()
        return self._unpack(row['result_gzip']) if row else None
    def window_payload(self,key):
        row=self.db.execute('SELECT result_gzip FROM windows WHERE id=?',(key,)).fetchone()
        return self._unpack(row['result_gzip']) if row and row['result_gzip'] else None
    def rows(self): return self.db.execute('SELECT * FROM windows WHERE result_gzip IS NOT NULL ORDER BY id')
    def fresh_terminal(self,key,now,max_age_seconds=20*3600):
        row=self.db.execute('SELECT observed_at,status FROM windows WHERE id=?',(key,)).fetchone()
        if not row or row['status'] not in ('positive','empty') or not row['observed_at']: return False
        from datetime import datetime
        try: observed=datetime.fromisoformat(row['observed_at'].replace('Z','+00:00'))
        except ValueError: return False
        return (now-observed).total_seconds()<max_age_seconds
    def coverage(self): return {r['status']:r['count'] for r in self.db.execute('SELECT status,count(*) count FROM windows GROUP BY status')}
    def close(self): self.db.close()
