"""Persistent bounded public sitemap graph; indexing never establishes inventory."""
import hashlib
import io
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from travel_crawlers.core.robots import PublicRobots
from travel_crawlers.core.serialization import utc
from .scope import sitemap_link, public_link
from .http import SourceError
from .extract import trip_id

MAX_MAPS=128
MAX_RECORDS=100000
MAX_TRIPS=10000
SCHEMA='''
CREATE TABLE IF NOT EXISTS sitemap_runs(id INTEGER PRIMARY KEY,started TEXT,status TEXT,robots_status TEXT,error TEXT);
CREATE TABLE IF NOT EXISTS sitemap_maps(run_id INTEGER,url TEXT,status TEXT,parent TEXT,checked_at TEXT,hash TEXT,
 records INTEGER DEFAULT 0,excluded INTEGER DEFAULT 0,kind TEXT,error TEXT,PRIMARY KEY(run_id,url));
CREATE TABLE IF NOT EXISTS sitemap_urls(run_id INTEGER,map_url TEXT,url TEXT,family TEXT,PRIMARY KEY(run_id,map_url,url));
CREATE INDEX IF NOT EXISTS sitemap_url_lookup ON sitemap_urls(run_id,url);
CREATE TABLE IF NOT EXISTS sitemap_edges(run_id INTEGER,parent TEXT,child TEXT,PRIMARY KEY(run_id,parent,child));
CREATE TABLE IF NOT EXISTS sitemap_trips(run_id INTEGER,map_url TEXT,trip_id TEXT,url TEXT,PRIMARY KEY(run_id,map_url,trip_id));
'''

def parse_xml(text):
    if len(text.encode())>4*1024*1024 or re.search(r'<!\s*(?:DOCTYPE|ENTITY)',text,re.I):
        raise ValueError('unsafe_xml')
    root=None;urls=[];nodes=0
    for event,elem in ET.iterparse(io.StringIO(text.lstrip('\ufeff \t\r\n')),events=('start','end')):
        if event=='start':
            nodes+=1
            if root is None:root=elem.tag.rsplit('}',1)[-1]
            if nodes>100000:raise ValueError('xml_node_limit')
        else:
            if elem.tag.rsplit('}',1)[-1]=='loc':
                value=(elem.text or '').strip()
                if len(value)>2048:raise ValueError('xml_url_limit')
                urls.append(value)
                if len(urls)>50000:raise ValueError('xml_record_limit')
            elem.clear()
    if root not in {'sitemapindex','urlset'}:raise ValueError('invalid_sitemap_root')
    return root,urls

def robot_roots(text,base):
    if len(text.encode())>65536:raise ValueError('robots_byte_limit')
    roots=[]
    for line in text.splitlines():
        key,sep,value=line.split('#',1)[0].partition(':')
        if sep and key.strip().lower()=='sitemap':
            link=sitemap_link(value.strip(),base)
            if not link:raise ValueError('robots_sitemap_scope')
            if link not in roots:roots.append(link)
            if len(roots)>MAX_MAPS:raise ValueError('sitemap_map_limit')
    return roots

class Inventory:
    def __init__(self,store):
        self.store=store;self.db=store.db

    def latest(self):
        return self.db.execute('SELECT * FROM sitemap_runs ORDER BY id DESC LIMIT 1').fetchone()

    def summary(self):
        run=self.latest()
        if not run:return {'status':'not_checked'}
        rid=run['id']
        counts=dict(self.db.execute('SELECT status,count(*) FROM sitemap_maps WHERE run_id=? GROUP BY status',(rid,)))
        families=dict(self.db.execute('SELECT family,count(DISTINCT url) FROM sitemap_urls WHERE run_id=? GROUP BY family',(rid,)))
        listed=self.db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL').fetchone()[0]
        overlap=self.db.execute("SELECT count(DISTINCT u.id) FROM units u JOIN sitemap_trips s ON s.trip_id=u.id AND s.run_id=? WHERE u.listing_at IS NOT NULL",(rid,)).fetchone()[0]
        trips=self.db.execute('SELECT count(DISTINCT trip_id) FROM sitemap_trips WHERE run_id=?',(rid,)).fetchone()[0]
        return {'status':run['status'],'started_at':run['started'],'robots_status':run['robots_status'],
            'error':run['error'],'maps':counts,'url_families':families,
            'records':self.db.execute('SELECT coalesce(sum(records),0) FROM sitemap_maps WHERE run_id=?',(rid,)).fetchone()[0],
            'url_records':self.db.execute("SELECT coalesce(sum(records),0) FROM sitemap_maps WHERE run_id=? AND kind='urlset'",(rid,)).fetchone()[0],
            'unique_urls':self.db.execute('SELECT count(DISTINCT url) FROM sitemap_urls WHERE run_id=?',(rid,)).fetchone()[0],
            'excluded_records':self.db.execute('SELECT coalesce(sum(excluded),0) FROM sitemap_maps WHERE run_id=?',(rid,)).fetchone()[0],
            'trip_candidates':trips,'listed_and_indexed':overlap,'sitemap_only_trips':trips-overlap,'listing_only_trips':listed-overlap,
            'combined_trip_candidates':listed+trips-overlap,
            'bounds':{'maps':MAX_MAPS,'records':MAX_RECORDS,'trip_candidates':MAX_TRIPS,'retained_runs':3}}

    def enqueue(self,rid,url,parent):
        self.db.execute('INSERT OR IGNORE INTO sitemap_edges VALUES(?,?,?)',(rid,parent,url))
        if self.db.execute('SELECT 1 FROM sitemap_maps WHERE run_id=? AND url=?',(rid,url)).fetchone():return
        if self.db.execute('SELECT count(*) FROM sitemap_maps WHERE run_id=?',(rid,)).fetchone()[0]>=MAX_MAPS:
            raise ValueError('sitemap_map_limit')
        self.db.execute('INSERT INTO sitemap_maps(run_id,url,parent,status) VALUES(?,?,?,?)',(rid,url,parent,'pending'))

    async def refresh(self,client,*,force=False):
        # Local import avoids a provider/normalizer import cycle.
        from .normalize import fresh
        from datetime import datetime,timezone
        run=self.latest();now=datetime.now(timezone.utc)
        if run and fresh(run['started'],now) and not force:
            if run['status']=='complete':return self.summary()
            rid=run['id']
        else:
            with self.db:
                rid=self.db.execute("INSERT INTO sitemap_runs(started,status) VALUES(?,'partial')",(utc(),)).lastrowid
                self.enqueue(rid,'https://dalahoo.com/sitemap.xml','default')
                keep=[r[0] for r in self.db.execute('SELECT id FROM sitemap_runs ORDER BY id DESC LIMIT 3')]
                for table in ('sitemap_maps','sitemap_urls','sitemap_edges','sitemap_trips'):
                    self.db.execute(f'DELETE FROM {table} WHERE run_id NOT IN ({",".join("?" for _ in keep)})',keep)
                self.db.execute(f'DELETE FROM sitemap_runs WHERE id NOT IN ({",".join("?" for _ in keep)})',keep)
        robots=PublicRobots()
        try:
            text,final=await client.get('https://dalahoo.com/robots.txt')
            if urlsplit(final).path!='/robots.txt':raise ValueError('robots_redirect_drift')
            roots=robot_roots(text,final);robots.parse(text.splitlines())
            with self.db:
                for root in roots:self.enqueue(rid,root,'robots')
                self.db.execute("UPDATE sitemap_runs SET robots_status='checked',error=NULL WHERE id=?",(rid,))
        except SourceError as exc:
            if str(exc)=='http_missing':
                robots.parse(['User-agent: *'])
                with self.db:self.db.execute("UPDATE sitemap_runs SET robots_status='missing' WHERE id=?",(rid,))
            else:
                with self.db:self.db.execute("UPDATE sitemap_runs SET status='partial',robots_status='failed',error=? WHERE id=?",(str(exc),rid))
                return self.summary()
        except ValueError as exc:
            with self.db:self.db.execute("UPDATE sitemap_runs SET status='partial',robots_status='failed',error=? WHERE id=?",(str(exc),rid))
            return self.summary()
        attempted=set();issue=None
        while True:
            rows=self.db.execute("SELECT * FROM sitemap_maps WHERE run_id=? AND status IN ('pending','failed') ORDER BY url",(rid,))
            row=next((r for r in rows if r['url'] not in attempted),None)
            if row is None:break
            url=row['url'];attempted.add(url)
            try:
                if not robots.can_fetch('*',url):raise SourceError('robots_disallowed')
                text,final=await client.get(url)
                if not sitemap_link(final):raise SourceError('sitemap_redirect_drift')
                kind,values=parse_xml(text)
                current=self.db.execute('SELECT coalesce(sum(records),0) FROM sitemap_maps WHERE run_id=?',(rid,)).fetchone()[0]
                if current+len(values)>MAX_RECORDS:raise ValueError('sitemap_record_limit')
                excluded=0
                with self.db:
                    for value in values:
                        if kind=='sitemapindex':
                            link=sitemap_link(value,final)
                            if link:self.enqueue(rid,link,url)
                            else:excluded+=1
                        else:
                            link=public_link(value,final)
                            if not link:excluded+=1;continue
                            family='trip' if trip_id(link) else urlsplit(link).path
                            self.db.execute('INSERT OR IGNORE INTO sitemap_urls VALUES(?,?,?,?)',(rid,url,link,family))
                            if family=='trip':
                                self.db.execute('INSERT OR IGNORE INTO sitemap_trips VALUES(?,?,?,?)',(rid,url,trip_id(link),link))
                                self.store.add_url(trip_id(link),link,commit=False)
                    if self.db.execute("SELECT count(DISTINCT trip_id) FROM sitemap_trips WHERE run_id=?",(rid,)).fetchone()[0]>MAX_TRIPS:
                        raise ValueError('sitemap_trip_limit')
                    self.db.execute("UPDATE sitemap_maps SET status='complete',checked_at=?,hash=?,records=?,excluded=?,kind=?,error=NULL WHERE run_id=? AND url=?",
                        (utc(),hashlib.sha256(text.encode()).hexdigest(),len(values),excluded,kind,rid,url))
            except (ValueError,ET.ParseError) as exc:
                error=str(exc) if isinstance(exc,SourceError) or re.fullmatch(r'[a-z_]+',str(exc)) else type(exc).__name__
                status='unavailable' if row['parent']=='default' and error in {'http_missing','unexpected_http_response','invalid_sitemap_root','ParseError'} else 'failed'
                with self.db:self.db.execute('UPDATE sitemap_maps SET status=?,error=? WHERE run_id=? AND url=?',(status,error,rid,url))
                if error=='operation_budget_exhausted':issue=error;break
        statuses=dict(self.db.execute('SELECT status,count(*) FROM sitemap_maps WHERE run_id=? GROUP BY status',(rid,)))
        state='partial' if statuses.get('pending') or statuses.get('failed') else 'complete' if statuses.get('complete') else 'unavailable'
        with self.db:self.db.execute('UPDATE sitemap_runs SET status=?,error=? WHERE id=?',(state,issue,rid))
        return self.summary()

    def provenance(self,url):
        run=self.latest()
        if not run:return []
        return [dict(row) for row in self.db.execute('''SELECT m.url AS sitemap_url,m.checked_at,m.hash,u.url AS candidate_url
            FROM sitemap_trips u JOIN sitemap_maps m ON m.run_id=u.run_id AND m.url=u.map_url
            WHERE u.run_id=? AND u.trip_id=? AND m.status='complete' ORDER BY m.url LIMIT 128''',(run['id'],trip_id(url)))]
