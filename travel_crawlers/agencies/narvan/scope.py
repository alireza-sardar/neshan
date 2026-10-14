"""Public Narvan URL boundaries; source redirects are checked before following."""
import re
from urllib.parse import urljoin, urlsplit, urlunsplit

HOST = 'narvanecotour.com'
BASE = 'https://' + HOST
SEEDS = {'domestic': BASE + '/domestic-tours/', 'international': BASE + '/international/'}
TOUR_CATEGORIES = ('explore', 'trekking-tours', 'mountaineering', 'hiking')


def category_url(value):
    url=canonical(value)
    if not url:return None
    path=urlsplit(url).path
    for slug in TOUR_CATEGORIES:
        if path==f'/{slug}/':return url
        match=re.fullmatch(rf'/{slug}/page/([1-9][0-9]?)/',path)
        if match and int(match[1])<=32:return url
    return None


def non_tour_url(value):
    """Only source URL families that visibly denote goods, forms or workshops."""
    url=canonical(value)
    if not url:return False
    slug=urlsplit(url).path.strip('/').split('/')[-1]
    return bool(re.search(r'(?:-magnet|-mug|-bookmark|-t-shirt|-visa-form|-event(?:-\d+-[a-z]+)?)$',slug))


def canonical(value, base=BASE + '/'):
    if not isinstance(value, str) or len(value) > 2048:
        return None
    try:
        p = urlsplit(urljoin(base, value))
        if (p.scheme != 'https' or p.hostname not in {HOST, 'www.' + HOST}
                or p.port not in {None, 443} or p.username or p.password
                or p.query or p.fragment or '..' in p.path):
            return None
        return urlunsplit(('https', HOST, p.path or '/', '', ''))
    except ValueError:
        return None


def tour_url(value):
    url = canonical(value)
    if not url or non_tour_url(url) or category_url(url):
        return None
    path = urlsplit(url).path
    if re.fullmatch(r'/international/[a-z0-9][a-z0-9-]{1,120}/', path):
        return url
    if re.fullmatch(r'/[a-z0-9][a-z0-9-]{1,120}/', path) and path not in {
            '/domestic-tours/', '/international/', '/contact/', '/about/',
            '/cart/', '/checkout/', '/my-account/', '/login/', '/feed/',
            '/shop/', '/events/'} and not path.startswith('/wp-'):
        return url
    return None


def public_url(value):
    url = canonical(value)
    if not url:
        return False
    path = urlsplit(url).path
    return bool(url in SEEDS.values() or category_url(url) or tour_url(url) or path in {'/', '/robots.txt', '/sitemap.xml', '/sitemap_index.xml'}
        or re.fullmatch(r'/[a-z0-9_-]+-sitemap(?:\d+)?\.xml(?:\.gz)?', path))


def sitemap_url(value):
    url = canonical(value)
    return bool(url and (urlsplit(url).path in {'/sitemap.xml', '/sitemap_index.xml'}
        or re.fullmatch(r'/[a-z0-9_-]+-sitemap(?:\d+)?\.xml(?:\.gz)?', urlsplit(url).path)))
