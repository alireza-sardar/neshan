"""Validate and finalize the portable public content archive after its crawl."""

import argparse
import gzip
import hashlib
import json
import os
import sqlite3
from pathlib import Path

from travel_crawlers.core.serialization import jsdump, redact, utc

from .config import DEFAULT_DB


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=DEFAULT_DB)
    args = parser.parse_args(argv)
    out = args.db.parent / 'audit'
    db=sqlite3.connect(args.db,timeout=30)
    db.execute('PRAGMA foreign_keys=ON')
    checks={}
    scrubbed=0
    # Earlier snapshots were collected before nonce handling was added. Preserve
    # their content and timestamps while removing short-lived form capabilities.
    for id_, url, sha, archive, snapshot in db.execute('SELECT id,url,sha256,html_gzip,snapshot_json_gzip FROM page_versions').fetchall():
        html=gzip.decompress(archive).decode()
        if hashlib.sha256(html.encode()).hexdigest()!=sha:
            raise RuntimeError('HTML archive checksum mismatch: '+url)
        safe_html=redact(html)
        data=json.loads(gzip.decompress(snapshot))
        safe_data=redact(data)
        if safe_html!=html or safe_data!=data:
            new_sha=hashlib.sha256(safe_html.encode()).hexdigest()
            conflict=db.execute('SELECT id FROM page_versions WHERE url=? AND sha256=? AND id!=?',(url,new_sha,id_)).fetchone()
            if conflict:
                db.execute('UPDATE page_versions SET snapshot_json_gzip=? WHERE id=?',(gzip.compress(jsdump(safe_data).encode()),conflict[0]))
                db.execute('DELETE FROM page_versions WHERE id=?',(id_,))
            else:
                db.execute('UPDATE page_versions SET sha256=?,html_gzip=?,snapshot_json_gzip=? WHERE id=?',(new_sha,gzip.compress(safe_html.encode()),gzip.compress(jsdump(safe_data).encode()),id_))
            scrubbed+=1
    for id_, body in db.execute('SELECT id,response_body_gzip FROM network_observations WHERE response_body_gzip IS NOT NULL').fetchall():
        text=gzip.decompress(body).decode()
        try:
            safe=jsdump(redact(json.loads(text)))
        except ValueError:
            safe=redact(text)
        if safe!=text:
            db.execute('UPDATE network_observations SET response_body_gzip=?,response_sha256=? WHERE id=?',(gzip.compress(safe.encode()),hashlib.sha256(safe.encode()).hexdigest(),id_))
    for key,data in db.execute('SELECT path,schema_json FROM rest_route_schemas').fetchall():
        safe=jsdump(redact(json.loads(data)))
        if safe!=data:
            db.execute('UPDATE rest_route_schemas SET schema_json=? WHERE path=?',(safe,key))
    for kind,id_,data in db.execute('SELECT kind,wordpress_id,data_json FROM wordpress_entities').fetchall():
        safe=jsdump(redact(json.loads(data)))
        if safe!=data:
            db.execute('UPDATE wordpress_entities SET data_json=? WHERE kind=? AND wordpress_id=?',(safe,kind,id_))
    db.execute('''UPDATE links SET internal=CASE WHEN
      target_url LIKE 'https://www.tahagasht.com/%' OR target_url LIKE 'http://www.tahagasht.com/%' OR
      target_url LIKE 'https://tahagasht.com/%' OR target_url LIKE 'http://tahagasht.com/%' THEN 1 ELSE 0 END''')
    db.commit()
    for path in out.glob('*.json*'):
        compressed=path.suffix=='.gz'
        data=json.loads(gzip.decompress(path.read_bytes()) if compressed else path.read_bytes())
        safe=redact(data)
        if safe!=data:
            content=jsdump(safe).encode()
            path.write_bytes(gzip.compress(content) if compressed else content)
            os.chmod(path,0o600)
    checks['sqlite_integrity']=db.execute('PRAGMA integrity_check').fetchone()[0]
    checks['foreign_key_violations']=len(db.execute('PRAGMA foreign_key_check').fetchall())
    page_urls={row[0] for row in db.execute('SELECT url FROM pages')}
    search_urls=[row[0] for row in db.execute('SELECT url FROM page_search')]
    checks['missing_search_rows']=len(page_urls-set(search_urls))
    checks['duplicate_search_rows']=len(search_urls)-len(set(search_urls))
    checks['stale_content_checksums']=sum(hashlib.sha256(text.encode()).hexdigest()!=sha for text,sha in db.execute('SELECT content_text,content_sha256 FROM pages'))
    checks['unfinished_urls']=db.execute("SELECT COUNT(*) FROM frontier WHERE status IN ('pending','running')").fetchone()[0]
    checks['failed_urls']=db.execute("SELECT COUNT(*) FROM frontier WHERE status='failed'").fetchone()[0]
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='tour_category_seeds'").fetchone():
        checks['tour_category_seeds']=db.execute('SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1').fetchone()[0]
        checks['unfinished_tour_categories']=db.execute("SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 AND status IN ('pending','running')").fetchone()[0]
        checks['failed_tour_categories']=db.execute("SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 AND status='failed'").fetchone()[0]
        checks['unexpanded_complete_categories']=db.execute("SELECT COUNT(*) FROM tour_category_seeds WHERE status='complete' AND eligible_count!=visible_count").fetchone()[0]
    checks['fts_query_hits']=db.execute("SELECT COUNT(*) FROM page_search WHERE page_search MATCH 'استانبول'").fetchone()[0]
    checks['scrubbed_snapshots']=scrubbed
    checks['archive_versions_checked']=db.execute('SELECT COUNT(*) FROM page_versions').fetchone()[0]
    checks['observed_at']=utc()
    db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('verification',jsdump(checks)))
    db.commit()
    db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    db.close()
    path=args.db.parent/'verification.json'
    path.write_text(jsdump(checks));os.chmod(path,0o600)
    print(jsdump(checks),flush=True)


if __name__=='__main__':
    main()
