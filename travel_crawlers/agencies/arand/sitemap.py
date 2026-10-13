"""Resumable bounded sitemap graph with explicit unavailable declarations."""
import hashlib
import re
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from travel_crawlers.core.serialization import utc

from .http import SourceError
from .scope import link, scoped, sitemap_url, tour_id

MAX_MAPS = 32
MAX_RECORDS = 20000


def url_family(value):
    if not scoped(value):
        return 'external_or_invalid'
    if tour_id(value):
        return 'tour'
    path = urlsplit(value).path
    return {'/news.cfm':'blog', '/destination.cfm':'destination',
        '/tourlist.cfm':'listing'}.get(path, 'static' if path in {'/','/contact.cfm','/about.cfm'} else 'other')


def parse_xml(value):
    if len(value.encode()) > 4*1024*1024 or re.search(r'<!\s*(DOCTYPE|ENTITY)', value, re.I):
        raise ValueError('unsafe_xml')
    root = ET.fromstring(value.lstrip('\ufeff \t\r\n'))
    kind = root.tag.rsplit('}', 1)[-1]
    if kind not in {'sitemapindex', 'urlset'}:
        if kind != 'rss':
            raise ValueError('invalid_sitemap_root')
        locations = [(e.findtext('link') or '').strip() for e in root.findall('./channel/item')]
    else:
        locations = [(e.text or '').strip() for e in root.iter() if e.tag.rsplit('}', 1)[-1] == 'loc']
    if len(locations) > MAX_RECORDS or any(len(x) > 2048 for x in locations):
        raise ValueError('sitemap_record_limit')
    return kind, locations


class Inventory:
    def __init__(self, store):
        self.store = store
        self.db = store.db

    def enqueue(self, url, parent):
        if not sitemap_url(url):
            raise ValueError('sitemap_scope')
        if self.db.execute('SELECT count(*) FROM maps').fetchone()[0] >= MAX_MAPS and not self.db.execute('SELECT 1 FROM maps WHERE url=?', (url,)).fetchone():
            raise ValueError('sitemap_map_limit')
        self.db.execute("INSERT OR IGNORE INTO maps(url,parent,status) VALUES(?,?,'pending')", (url, parent))

    async def refresh(self, client):
        from urllib.robotparser import RobotFileParser
        robots_text, final = await client.get('https://arandtour.com/robots.txt')
        if urlsplit(final).path != '/robots.txt':
            raise SourceError('robots_redirect_drift')
        roots = ['https://arandtour.com/sitemap.xml']
        for line in robots_text.splitlines():
            key, sep, value = line.split('#', 1)[0].partition(':')
            if sep and key.strip().lower() == 'sitemap':
                candidate = value.strip()
                if not sitemap_url(candidate):
                    raise SourceError('robots_sitemap_scope')
                roots.append(candidate)
        robot = RobotFileParser()
        robot.parse(robots_text.splitlines())
        with self.db:
            for root in roots:
                self.enqueue(root, 'default' if root.endswith('/sitemap.xml') else 'robots')
        attempted = set()
        cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
        while True:
            def due(row):
                if row['status'] in {'pending','failed'}:
                    return True
                if row['kind'] in {'urlset','rss'} and not self.db.execute(
                    'SELECT 1 FROM map_families WHERE map_url=?', (row['url'],)).fetchone():
                    return True
                try:
                    return datetime.fromisoformat(row['checked_at']) < cutoff
                except (TypeError, ValueError):
                    return True
            row = next((r for r in self.db.execute('SELECT * FROM maps ORDER BY url')
                if r['url'] not in attempted and due(r)), None)
            if row is None:
                break
            url = row['url']
            attempted.add(url)
            try:
                if not robot.can_fetch('*', url):
                    raise SourceError('robots_disallowed')
                content, final = await client.get(url)
                if not sitemap_url(final):
                    raise SourceError('sitemap_redirect_drift')
                kind, values = parse_xml(content)
                total = self.db.execute('SELECT coalesce(sum(records),0) FROM maps').fetchone()[0]
                if total - row['records'] + len(values) > MAX_RECORDS:
                    raise ValueError('sitemap_total_limit')
                families = Counter(url_family(value) for value in values) if kind != 'sitemapindex' else Counter()
                with self.db:
                    self.db.execute('DELETE FROM map_families WHERE map_url=?', (url,))
                    self.db.executemany('INSERT INTO map_families VALUES(?,?,?)',
                        [(url,name,count) for name,count in families.items()])
                    self.db.execute('DELETE FROM map_urls WHERE map_url=?', (url,))
                    for value in values:
                        candidate = link(value, final)
                        if kind == 'sitemapindex':
                            if candidate and sitemap_url(candidate):
                                self.enqueue(candidate, url)
                        elif candidate:
                            family = 'tour' if tour_id(candidate) else urlsplit(candidate).path
                            self.db.execute('INSERT OR IGNORE INTO map_urls VALUES(?,?,?)', (url, candidate, family))
                            if family == 'tour':
                                self.db.execute('INSERT OR IGNORE INTO units(id,url) VALUES(?,?)', (tour_id(candidate), candidate))
                    self.db.execute("UPDATE maps SET status='complete',checked_at=?,hash=?,kind=?,records=?,error=NULL WHERE url=?",
                        (utc(), hashlib.sha256(content.encode()).hexdigest(), kind, len(values), url))
            except (SourceError, ValueError, ET.ParseError) as exc:
                error = str(exc) if isinstance(exc, SourceError) else type(exc).__name__
                status = 'unavailable' if error == 'http_missing' else 'failed'
                with self.db:
                    self.db.execute('UPDATE maps SET status=?,checked_at=?,error=? WHERE url=?', (status, utc(), error, url))
                if error == 'operation_budget_exhausted':
                    break
        return self.summary()

    def summary(self):
        statuses = dict(self.db.execute('SELECT status,count(*) FROM maps GROUP BY status'))
        indexed = self.db.execute("SELECT count(DISTINCT u.id) FROM units u JOIN map_urls m ON m.url=u.url WHERE m.family='tour'").fetchone()[0]
        overlap = self.db.execute("SELECT count(DISTINCT u.id) FROM units u JOIN map_urls m ON m.url=u.url WHERE m.family='tour' AND u.listing_at IS NOT NULL").fetchone()[0]
        listed = self.db.execute('SELECT count(*) FROM units WHERE listing_at IS NOT NULL').fetchone()[0]
        return dict(status='partial' if statuses.get('pending') or statuses.get('failed') else 'complete', maps=statuses,
            url_families=dict(self.db.execute('SELECT family,sum(records) FROM map_families GROUP BY family')),
            indexed_tours=indexed, listed_and_indexed=overlap, sitemap_only=indexed-overlap, listing_only=listed-overlap,
            known_urls=self.db.execute('SELECT count(DISTINCT url) FROM map_urls').fetchone()[0])

    def provenance(self, url):
        return [dict(x) for x in self.db.execute('''SELECT m.url AS sitemap_url,m.checked_at,m.hash,u.url AS candidate_url
            FROM map_urls u JOIN maps m ON m.url=u.map_url WHERE u.url=? AND m.status='complete' ORDER BY m.url''', (url,))]
