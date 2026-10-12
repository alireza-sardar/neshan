"""Public Dalahoo URL/control policy, shared by diagnostics and collection."""
import re
from travel_crawlers.core.serialization import SECRET
from urllib.parse import urlsplit, urljoin, parse_qsl, urlencode, urlunsplit

HOSTS = {'dalahoo.com', 'www.dalahoo.com'}
PUBLIC_PATHS = {'/', '/robots.txt', '/404.html', '/trip.cfm', '/tourlist.cfm',
 '/destination.cfm', '/destinationlist.cfm', '/services.cfm', '/norouz.cfm',
 '/news.cfm', '/wtourtype.cfm', '/wreltours.cfm', '/compare.cfm', '/about.cfm',
 '/contact.cfm', '/feedback.cfm', '/en/index.cfm', '/en/news.cfm', '/en/services.cfm'}
PUBLIC_KEYS = {'id', 'type', 'tab', 'loc', 'page', 'yseason', 'chandrooze', 'tid', 'error'}

def sitemap_link(url, base='https://dalahoo.com/'):
    if not isinstance(url,str) or len(url)>2048:
        return None
    try:result=urljoin(base,url);p=urlsplit(result)
    except ValueError:return None
    if not scoped(result) or p.query or p.fragment or '..' in p.path or SECRET.search(p.path) or re.search(r'/(?:api|private|account|admin|profile)(?:/|\.)',p.path,re.I) or not re.fullmatch(r'/[A-Za-z0-9_./-]+\.xml(?:\.gz)?',p.path):
        return None
    return urlunsplit(('https',p.hostname,p.path,'',''))

def scoped(url):
    try:
        p = urlsplit(url)
        return p.scheme in {'http','https'} and p.hostname in HOSTS and not p.username and not p.password and p.port in {None,80,443}
    except ValueError:
        return False

def audit_url(url):
    if not scoped(url):
        return False
    p = urlsplit(url)
    return bool(p.path in PUBLIC_PATHS or sitemap_link(url)) and all(
        k in PUBLIC_KEYS and re.fullmatch(r'\d{1,9}', v) for k,v in parse_qsl(p.query, keep_blank_values=True))

def public_link(url, base, *, booking=False):
    if not isinstance(url,str) or len(url)>2048:
        return None
    try:
        result = urljoin(base,url)
        p = urlsplit(result)
        action = booking and scoped(result) and p.path == '/trip_order.cfm' and parse_qsl(p.query) and all(
            k=='id' and re.fullmatch(r'\d{1,9}',v) for k,v in parse_qsl(p.query,keep_blank_values=True))
        if not audit_url(result) and not action:
            return None
        return urlunsplit((p.scheme,p.netloc,p.path,urlencode(parse_qsl(p.query)),''))
    except ValueError:
        return None

def request_allowed(method, url, resource_type):
    if method != 'GET':
        return False
    # Applied before fetching documents/subframes or public API requests.
    if resource_type in {'document','xhr','fetch'}:
        return audit_url(url)
    p = urlsplit(url)
    return not p.path.endswith(('trip_order.cfm','fumost_aj.cfm'))

async def browser_guard(route):
    """Read-only diagnostic guard; never allow an automatic document redirect.

    Playwright routes only the first URL of a redirect chain. Fetch separately
    with zero redirects and abort redirect responses instead of fulfilling them.
    APIResponse is buffered by Playwright; recurring collection uses streamed HTTP.
    """
    request = route.request
    if not request_allowed(request.method, request.url, request.resource_type):
        await route.abort()
        return
    if request.resource_type not in {'document', 'xhr', 'fetch'}:
        await route.continue_()
        return
    response = None
    try:
        response = await route.fetch(max_redirects=0, max_retries=0, timeout=30000)
        if 300 <= response.status < 400:
            await route.abort()
            return
        body = await response.body()
        if len(body) > 4 * 1024 * 1024:
            await route.abort()
            return
        await route.fulfill(response=response, body=body)
    except Exception:
        # Never retain response headers, redirect locations or exception text.
        await route.abort()
    finally:
        if response is not None:
            await response.dispose()

def sanitize_groups(groups, base):
    controls=[]
    for c in groups.get('controls',[])[:100]:
        key=c.get('id')
        if key not in {'p_select','num','tedad'}:
            continue
        options=[]
        for o in c.get('options',[])[:30]:
            value=o.get('value','')
            allowed = value in {'0','1','3','4'} if key=='p_select' else bool(re.fullmatch(r'\d{1,2}',str(value)) and 0<=int(value)<=20)
            if allowed:
                options.append({'text':o.get('text','')[:160], 'value':value})
        controls.append({'id':key,'options':options})
    return {'cards':[{'text':c.get('text','')[:700], 'links':[v for u in c.get('links',[])[:40] if (v:=public_link(u,base))]} for c in groups.get('cards',[])[:200]],
            'sections':groups.get('sections',[])[:80], 'controls':controls,
            'forms':[{'id':'information_form','method':f.get('method'), 'action':public_link(f.get('action'),base,booking=True)}
                     for f in groups.get('forms',[]) if f.get('id')=='information_form']}
