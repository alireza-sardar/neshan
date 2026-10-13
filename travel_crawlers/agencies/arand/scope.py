"""Narrow allowlist for Arand's public tour and sitemap URLs."""
import re
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

HOSTS = {'arandtour.com', 'www.arandtour.com'}


def scoped(url):
    try:
        p = urlsplit(url)
        return p.scheme == 'https' and p.hostname in HOSTS and not p.username and not p.password and p.port in {None, 443}
    except ValueError:
        return False


def tour_id(url):
    if not scoped(url):
        return None
    p = urlsplit(url)
    pairs = parse_qsl(p.query, keep_blank_values=True)
    return pairs[0][1] if p.path == '/tour.cfm' and len(pairs) == 1 and pairs[0][0] == 'id' and re.fullmatch(r'\d{1,9}', pairs[0][1]) else None


def sitemap_url(url):
    if not scoped(url):
        return False
    p = urlsplit(url)
    if p.path == '/rss.cfm':
        pairs = parse_qsl(p.query, keep_blank_values=True)
        return not p.fragment and len(pairs) == 1 and pairs[0][0] == 'type' and pairs[0][1] in {'1','2','3','4','5'}
    return not p.query and not p.fragment and not re.search(r'(?i)(?:secret|token|key|auth|private)', p.path) and bool(re.fullmatch(r'/[a-zA-Z0-9_./-]+\.xml(?:\.gz)?', p.path)) and '..' not in p.path


def public_url(url):
    if not scoped(url):
        return False
    p = urlsplit(url)
    if p.fragment or len(url) > 2048:
        return False
    if p.path in {'/', '/robots.txt'} and not p.query:
        return True
    if sitemap_url(url) or tour_id(url):
        return True
    pairs = parse_qsl(p.query, keep_blank_values=True)
    return p.path == '/tourlist.cfm' and 1 <= len(pairs) <= 2 and all(k in {'type', 'id'} and re.fullmatch(r'\d{1,3}', v) for k, v in pairs)


def link(value, base, *, booking=False):
    if not isinstance(value, str) or len(value) > 2048:
        return None
    try:
        url = urljoin(base, value)
        p = urlsplit(url)
        if booking:
            pairs = parse_qsl(p.query, keep_blank_values=True)
            ok = scoped(url) and p.path == '/trip_order.cfm' and len(pairs) == 1 and pairs[0][0] == 'id' and bool(re.fullmatch(r'\d{1,9}', pairs[0][1]))
        else:
            ok = public_url(url)
        if not ok:
            return None
        return urlunsplit(('https', p.hostname, p.path, urlencode(parse_qsl(p.query)), ''))
    except ValueError:
        return None
