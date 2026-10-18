import gzip,json,sqlite3,os
from pathlib import Path
SCHEMA='''CREATE TABLE IF NOT EXISTS windows(id TEXT PRIMARY KEY, query_json TEXT NOT NULL, result_gzip BLOB, observed_at TEXT, status TEXT NOT NULL, reason TEXT);'''
class Store:
 def __init__(self,path):
  self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700);self.db=sqlite3.connect(self.path);self.db.row_factory=sqlite3.Row;os.chmod(self.path,0o600);self.db.executescript(SCHEMA)
 def save(self,key,query,result,at,status,reason=None):
  raw=json.dumps(result,ensure_ascii=False).encode() if result is not None else None
  with self.db:self.db.execute('INSERT OR REPLACE INTO windows VALUES(?,?,?,?,?,?)',(key,json.dumps(query,ensure_ascii=False),gzip.compress(raw) if raw else None,at,status,reason))
 def rows(self):
  return self.db.execute("SELECT * FROM windows WHERE result_gzip IS NOT NULL ORDER BY id")
 def close(self):self.db.close()
