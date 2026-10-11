"""Tahagasht SQLite archive, schema, writer lock and persistent frontier."""

import base64
import fcntl
import gzip
import hashlib
import json
import os
import sqlite3
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

from travel_crawlers.core.robots import PublicRobots
from travel_crawlers.core.serialization import jsdump, redact, safe_url, utc

from .config import ORIGIN
from .scope import endpoint_class, normalize_url, page_type

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS frontier(url TEXT PRIMARY KEY,source TEXT,parent_url TEXT,depth INTEGER NOT NULL DEFAULT 0,
 priority INTEGER NOT NULL DEFAULT 10,status TEXT NOT NULL DEFAULT 'pending',attempts INTEGER NOT NULL DEFAULT 0,
 http_status INTEGER,error TEXT,next_after REAL DEFAULT 0);
CREATE INDEX IF NOT EXISTS frontier_status ON frontier(status,priority,depth);
CREATE TABLE IF NOT EXISTS pages(url TEXT PRIMARY KEY,final_url TEXT,canonical_url TEXT,http_status INTEGER,page_type TEXT,
 title TEXT,description TEXT,language TEXT,content_text TEXT,content_sha256 TEXT,fetched_at TEXT,fetch_mode TEXT,dom_stats_json TEXT);
CREATE TABLE IF NOT EXISTS page_versions(id INTEGER PRIMARY KEY,url TEXT REFERENCES pages(url),observed_at TEXT,sha256 TEXT,
 html_gzip BLOB,snapshot_json_gzip BLOB,UNIQUE(url,sha256));
CREATE INDEX IF NOT EXISTS page_versions_observed ON page_versions(url,observed_at DESC,id DESC);
CREATE TABLE IF NOT EXISTS headings(page_url TEXT REFERENCES pages(url),ordinal INTEGER,level INTEGER,text TEXT,selector TEXT,region TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS sections(page_url TEXT REFERENCES pages(url),ordinal INTEGER,selector TEXT,heading TEXT,text TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS links(page_url TEXT REFERENCES pages(url),ordinal INTEGER,target_url TEXT,text TEXT,rel TEXT,region TEXT,internal INTEGER,PRIMARY KEY(page_url,ordinal));
CREATE INDEX IF NOT EXISTS links_target ON links(target_url);
CREATE TABLE IF NOT EXISTS images(page_url TEXT REFERENCES pages(url),ordinal INTEGER,url TEXT,alt TEXT,properties_json TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS forms(page_url TEXT REFERENCES pages(url),ordinal INTEGER,form_id TEXT,method TEXT,action TEXT,fields_json TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS content_tables(page_url TEXT REFERENCES pages(url),ordinal INTEGER,caption TEXT,selector TEXT,headers_json TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS table_rows(page_url TEXT REFERENCES pages(url),table_ordinal INTEGER,row_ordinal INTEGER,cells_json TEXT,PRIMARY KEY(page_url,table_ordinal,row_ordinal));
CREATE TABLE IF NOT EXISTS faqs(page_url TEXT REFERENCES pages(url),ordinal INTEGER,question TEXT,answer TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS structured_data(page_url TEXT REFERENCES pages(url),ordinal INTEGER,format TEXT,types_json TEXT,data_json TEXT,PRIMARY KEY(page_url,ordinal,format));
CREATE TABLE IF NOT EXISTS tour_packages(page_url TEXT REFERENCES pages(url),ordinal INTEGER,title TEXT,subtitle TEXT,text TEXT,links_json TEXT,selector TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS tour_offer_details(page_url TEXT REFERENCES pages(url),ordinal INTEGER,departure TEXT,duration TEXT,accommodation TEXT,airlines_json TEXT,tags_json TEXT,prices_json TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS page_scripts(page_url TEXT REFERENCES pages(url),script_url TEXT,PRIMARY KEY(page_url,script_url));
CREATE TABLE IF NOT EXISTS assets(url TEXT PRIMARY KEY,status INTEGER,content_type TEXT,sha256 TEXT,body_gzip BLOB,fetched_at TEXT);
CREATE TABLE IF NOT EXISTS api_endpoints(path TEXT PRIMARY KEY,names_json TEXT,classification TEXT,source TEXT,observed_count INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS network_observations(id INTEGER PRIMARY KEY,page_url TEXT,url TEXT,method TEXT,status INTEGER,
 resource_type TEXT,content_type TEXT,request_json TEXT,response_sha256 TEXT,response_body_gzip BLOB,observed_at TEXT);
CREATE TABLE IF NOT EXISTS reference_items(id INTEGER PRIMARY KEY,endpoint TEXT,kind TEXT,identifier TEXT,name TEXT,data_json TEXT,
 observed_at TEXT,UNIQUE(endpoint,kind,identifier,data_json));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,observed_at TEXT,kind TEXT,url TEXT,details_json TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS page_search USING fts5(url UNINDEXED,title,content_text);
"""


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.lock = self.path.with_suffix(".lock").open("a+")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            raise RuntimeError("Another Tahagasht crawl owns this database") from None
        os.chmod(self.lock.name, 0o600)
        self.db = sqlite3.connect(self.path)
        os.chmod(self.path, 0o600)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)
        self.db.execute("UPDATE frontier SET status='pending' WHERE status='running'")
        self.db.commit()
        self.robots = PublicRobots()
        row = self.db.execute("SELECT value FROM meta WHERE key='robots'").fetchone()
        if row:
            self.robots.parse(row[0].splitlines())

    def close(self):
        self.db.close()
        self.lock.close()

    def meta(self, key, value):
        self.db.execute("INSERT INTO meta VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, jsdump(value) if not isinstance(value, str) else value))
        self.db.commit()

    def event(self, kind, url, details):
        self.db.execute("INSERT INTO events(observed_at,kind,url,details_json) VALUES(?,?,?,?)", (utc(), kind, safe_url(url), jsdump(redact(details))))
        self.db.commit()

    def enqueue(self, url, source, parent=None, depth=0):
        url = normalize_url(url, parent or ORIGIN)
        if not url:
            return False
        if not self.robots.can_fetch("*", url):
            return False
        priority = {"home": 0, "tour": 1, "visa": 1, "blog": 2, "contact": 1}.get(page_type(url), 3)
        self.db.execute("INSERT OR IGNORE INTO frontier(url,source,parent_url,depth,priority) VALUES(?,?,?,?,?)", (url, source, parent, depth, priority))
        return True

    def claim(self):
        row = self.db.execute("SELECT * FROM frontier WHERE status='pending' AND next_after<=? ORDER BY priority,depth,rowid LIMIT 1", (time.time(),)).fetchone()
        if row:
            self.db.execute("UPDATE frontier SET status='running',attempts=attempts+1 WHERE url=?", (row["url"],))
            self.db.commit()
        return row

    def finish(self, url, status, http_status=None, error=None, next_after=0):
        self.db.execute("UPDATE frontier SET status=?,http_status=?,error=?,next_after=? WHERE url=?", (status, http_status, error, next_after, url))
        self.db.commit()

    def endpoint(self, path, name=None, source="observed"):
        parsed = urlsplit(urljoin(ORIGIN, path))
        path = parsed.path if parsed.hostname in ("tahagasht.com", "www.tahagasht.com") else urlunsplit((parsed.scheme,parsed.netloc,parsed.path,"",""))
        row = self.db.execute("SELECT names_json,source FROM api_endpoints WHERE path=?", (path,)).fetchone()
        names = set(json.loads(row[0])) if row else set()
        if name:
            names.add(name)
        self.db.execute("INSERT INTO api_endpoints(path,names_json,classification,source) VALUES(?,?,?,?) ON CONFLICT(path) DO UPDATE SET names_json=excluded.names_json", (path, jsdump(sorted(names)), endpoint_class(" ".join(names), path), source))
        return path

    def save_page(self, url, final_url, status, data, mode="browser_fetch_domparser"):
        content = data["contentText"]
        checksum = hashlib.sha256(content.encode()).hexdigest()
        if "_html_gzip_b64" in data:
            html_archive = base64.b64decode(data.pop("_html_gzip_b64"), validate=True)
            html_hash = data.pop("_html_sha256")
        else:
            html = data.pop("html")
            html_hash = hashlib.sha256(html.encode()).hexdigest()
            html_archive = gzip.compress(html.encode())
        description = next((m["content"] for m in data["metas"] if m["name"] == "description"), None)
        with self.db:
            self.db.execute("INSERT INTO pages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET final_url=excluded.final_url,canonical_url=excluded.canonical_url,http_status=excluded.http_status,page_type=excluded.page_type,title=excluded.title,description=excluded.description,language=excluded.language,content_text=excluded.content_text,content_sha256=excluded.content_sha256,fetched_at=excluded.fetched_at,fetch_mode=excluded.fetch_mode,dom_stats_json=excluded.dom_stats_json", (url, final_url, data["canonical"], status, page_type(final_url), data["title"], description, data["language"], content, checksum, utc(), mode, jsdump(data["domStats"])))
            self.db.execute("INSERT INTO page_versions(url,observed_at,sha256,html_gzip,snapshot_json_gzip) VALUES(?,?,?,?,?) ON CONFLICT(url,sha256) DO UPDATE SET observed_at=excluded.observed_at,snapshot_json_gzip=excluded.snapshot_json_gzip", (url, utc(), html_hash, html_archive, gzip.compress(jsdump(redact(data)).encode())))
            for table in ("headings", "sections", "links", "images", "forms", "content_tables", "table_rows", "faqs", "structured_data", "tour_packages", "tour_offer_details", "page_scripts"):
                self.db.execute(f"DELETE FROM {table} WHERE page_url=?", (url,))
            for i, h in enumerate(data["headings"]):
                self.db.execute("INSERT INTO headings VALUES(?,?,?,?,?,?)", (url, i, h["level"], h["text"], h["selector"], h["region"]))
            for i, s in enumerate(data["sections"]):
                self.db.execute("INSERT INTO sections VALUES(?,?,?,?,?)", (url, i, s["selector"], s["heading"], s["text"]))
            for i, link in enumerate(data["links"]):
                normalize_url(link["url"])
                internal = urlsplit(link["url"]).hostname in ("tahagasht.com", "www.tahagasht.com")
                self.db.execute("INSERT INTO links VALUES(?,?,?,?,?,?,?)", (url, i, safe_url(link["url"]), link["text"], link["rel"], link["region"], int(internal)))
                parent = self.db.execute("SELECT depth FROM frontier WHERE url=?", (url,)).fetchone()
                self.enqueue(link["url"], "link", url, (parent[0] if parent else 0) + 1)
            for i, image in enumerate(data["images"]):
                self.db.execute("INSERT INTO images VALUES(?,?,?,?,?)", (url, i, safe_url(image["url"]), image["alt"], jsdump(image)))
            for i, form in enumerate(data["forms"]):
                self.db.execute("INSERT INTO forms VALUES(?,?,?,?,?,?)", (url, i, form["id"], form["method"], safe_url(form["action"]), jsdump(form["fields"])))
            for i, table in enumerate(data["tables"]):
                self.db.execute("INSERT INTO content_tables VALUES(?,?,?,?,?)", (url, i, table["caption"], table["selector"], jsdump(table["headers"])))
                for j, cells in enumerate(table["rows"]):
                    self.db.execute("INSERT INTO table_rows VALUES(?,?,?,?)", (url, i, j, jsdump(cells)))
            for i, faq in enumerate(data["faqs"]):
                self.db.execute("INSERT INTO faqs VALUES(?,?,?,?)", (url, i, faq["question"], faq["answer"]))
            for format_, items in (("jsonld", data["jsonld"]), ("microdata", data["microdata"])):
                for i, item in enumerate(items):
                    types = item.get("@type", item.get("type")) if isinstance(item, dict) else None
                    self.db.execute("INSERT INTO structured_data VALUES(?,?,?,?,?)", (url, i, format_, jsdump(types), jsdump(redact(item))))
            for i, package in enumerate(data["tourPackages"]):
                self.db.execute("INSERT INTO tour_packages VALUES(?,?,?,?,?,?,?)", (url, i, package["title"], package["subtitle"], package["text"], jsdump(package["links"]), package["selector"]))
                self.db.execute("INSERT INTO tour_offer_details VALUES(?,?,?,?,?,?,?,?)", (url, i, package.get("departure"), package.get("duration"), package.get("accommodation"), jsdump(package.get("airlines", [])), jsdump(package.get("tags", [])), jsdump(package.get("prices", []))))
            for script in data["scripts"]:
                self.db.execute("INSERT OR IGNORE INTO page_scripts VALUES(?,?)", (url, safe_url(script)))
            for endpoint in data["endpointRefs"]:
                self.endpoint(endpoint["path"], endpoint["name"], "inline_constants")
            self.db.execute("DELETE FROM page_search WHERE url=?", (url,))
            self.db.execute("INSERT INTO page_search(url,title,content_text) VALUES(?,?,?)", (url, data["title"], content))

    def report(self):
        counts = {t: self.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("pages", "page_versions", "headings", "sections", "links", "images", "forms", "content_tables", "table_rows", "faqs", "structured_data", "tour_packages", "api_endpoints", "network_observations", "reference_items")}
        counts["frontier_statuses"] = dict(self.db.execute("SELECT status,COUNT(*) FROM frontier GROUP BY status").fetchall())
        counts["http_statuses"] = dict(self.db.execute("SELECT http_status,COUNT(*) FROM frontier GROUP BY http_status").fetchall())
        counts["page_types"] = dict(self.db.execute("SELECT page_type,COUNT(*) FROM pages GROUP BY page_type").fetchall())
        return {"observed_at": utc(), "database": str(self.path), "counts": counts,
                "coverage": "Discovered same-origin public canonical URLs; pooled HTTP parsing (explicit browser compatibility) with scoped rendered template audit. Search permutations and account/reservation flows are not an enumerable public content inventory.",
                "http_metrics": json.loads(self.db.execute("SELECT value FROM meta WHERE key='http_collection_metrics'").fetchone()[0]) if self.db.execute("SELECT 1 FROM meta WHERE key='http_collection_metrics'").fetchone() else None}
