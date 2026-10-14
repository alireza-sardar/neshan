"""Declared sitemap graph, direct URL locs only, persisted after every map."""
import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime,timedelta,timezone
from urllib.parse import urlsplit

from travel_crawlers.core.serialization import utc

from .http import SourceError
from .scope import BASE,canonical,non_tour_url,sitemap_url,tour_url

MAX_MAPS=30
MAX_URLS=10000


def parse_xml(body):
    if len(body.encode())>2*1024*1024 or re.search(r'<!\s*(?:DOCTYPE|ENTITY)',body,re.I):
        raise ValueError('narvan_unsafe_xml')
    root=ET.fromstring(body.lstrip('\ufeff \t\r\n'))
    kind=root.tag.rsplit('}',1)[-1]
    if kind not in {'sitemapindex','urlset'}:
        raise ValueError('narvan_sitemap_root_drift')
    rows=[]
    for item in root:
        expected='sitemap' if kind=='sitemapindex' else 'url'
        if item.tag.rsplit('}',1)[-1]!=expected:
            continue
        direct=next(((child.text or '').strip() for child in item if child.tag.rsplit('}',1)[-1]=='loc'),None)
        if direct:
            rows.append(direct)
        if len(rows)>MAX_URLS:
            raise ValueError('narvan_sitemap_url_limit')
    return kind,rows


class Inventory:
    def __init__(self,store):
        self.store=store;self.db=store.db

    def enqueue(self,url,parent):
        if not sitemap_url(url):
            raise ValueError('narvan_sitemap_scope')
        if self.db.execute('SELECT count(*) FROM maps').fetchone()[0]>=MAX_MAPS and not self.db.execute('SELECT 1 FROM maps WHERE url=?',(url,)).fetchone():
            raise ValueError('narvan_sitemap_map_limit')
        self.db.execute("INSERT OR IGNORE INTO maps(url,parent,status) VALUES(?,?,'pending')",(url,parent))

    async def refresh(self,client):
        robots,final=await client.get(BASE+'/robots.txt')
        if urlsplit(final).path!='/robots.txt':
            raise SourceError('narvan_robots_redirect_drift')
        roots=[BASE+'/sitemap.xml']
        for line in robots.splitlines():
            key,sep,value=line.split('#',1)[0].partition(':')
            if sep and key.strip().lower()=='sitemap':
                candidate=canonical(value.strip())
                if not sitemap_url(candidate):
                    raise SourceError('narvan_robots_sitemap_scope')
                roots.append(candidate)
        with self.db:
            for root in roots:self.enqueue(root,'robots_or_default')
        attempted=set()
        cutoff=datetime.now(timezone.utc)-timedelta(hours=24)
        while True:
            def due(row):
                if row['status'] in {'pending','failed'}:return True
                try:return datetime.fromisoformat(row['checked_at'])<cutoff
                except (TypeError,ValueError):return True
            row=next((r for r in self.db.execute('SELECT * FROM maps ORDER BY url') if r['url'] not in attempted and due(r)),None)
            if row is None:break
            url=row['url'];attempted.add(url)
            try:
                body,final=await client.get(url)
                if not sitemap_url(final):raise SourceError('narvan_sitemap_redirect_drift')
                kind,values=parse_xml(body)
                with self.db:
                    self.db.execute('DELETE FROM map_urls WHERE map_url=?',(url,))
                    for value in values:
                        candidate=canonical(value)
                        if kind=='sitemapindex':
                            if candidate and sitemap_url(candidate):self.enqueue(candidate,url)
                            else:raise ValueError('narvan_sitemap_child_scope')
                        elif candidate:
                            family='non_tour_product' if 'product-sitemap' in url and non_tour_url(candidate) else \
                                'domestic' if 'product-sitemap' in url else \
                                'international' if 'international-sitemap' in url else 'other'
                            self.db.execute('INSERT OR IGNORE INTO map_urls VALUES(?,?,?)',(url,candidate,family))
                            if family=='non_tour_product':self.store.exclude_url(candidate)
                            elif family in {'domestic','international'} and tour_url(candidate):self.store.add_url(candidate,family)
                    self.db.execute('''UPDATE maps SET status='complete',checked_at=?,hash=?,kind=?,records=?,error=NULL WHERE url=?''',
                        (utc(),hashlib.sha256(body.encode()).hexdigest(),kind,len(values),url))
            except (SourceError,ValueError,ET.ParseError) as exc:
                error=str(exc) if isinstance(exc,SourceError) else type(exc).__name__
                with self.db:
                    self.db.execute('UPDATE maps SET status=?,checked_at=?,error=? WHERE url=?',
                        ('unavailable' if error=='http_missing' else 'failed',utc(),error,url))
                if error=='operation_budget_exhausted':break
        # Reclassify archive rows when the parser gains an explicit non-tour
        # product family. This is local evidence reconciliation, no refetch.
        for record in self.db.execute("SELECT url FROM map_urls WHERE family='domestic'").fetchall():
            if non_tour_url(record['url']):
                with self.db:
                    self.db.execute("UPDATE map_urls SET family='non_tour_product' WHERE url=?",(record['url'],))
                self.store.exclude_url(record['url'])
        return self.summary()

    def summary(self):
        counts=dict(self.db.execute('SELECT status,count(*) FROM maps GROUP BY status'))
        families=dict(self.db.execute('SELECT family,count(DISTINCT url) FROM map_urls GROUP BY family'))
        listed=self.db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL').fetchone()[0]
        overlap=self.db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL AND url IN (SELECT url FROM map_urls)').fetchone()[0]
        indexed=self.db.execute("""SELECT count(DISTINCT m.url) FROM map_urls m JOIN units u ON u.url=m.url
            WHERE m.family IN ('domestic','international')""").fetchone()[0]
        return dict(status='partial' if counts.get('pending') or counts.get('failed') else 'complete',
            maps=counts,url_families=families,indexed_tours=indexed,
            listed_and_indexed=overlap,sitemap_only=indexed-overlap,listing_only=listed-overlap)

    def provenance(self,url):
        return [dict(r) for r in self.db.execute('''SELECT m.url AS sitemap_url,m.checked_at,m.hash
            FROM maps m JOIN map_urls u ON u.map_url=m.url WHERE u.url=? AND m.status='complete' ORDER BY m.url''',(url,))]
