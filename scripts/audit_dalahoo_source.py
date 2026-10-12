"""Bounded read-only Dalahoo structural observations; no provider or booking work.

Attach only to the existing loopback operator CDP. Default output is private
ignored diagnostics. HTTP probes are anonymous and retain whitelisted public
structure, not cookies, headers, scripts, form values or account data.
"""
import argparse
import asyncio
import hashlib
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qsl

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import aiohttp
from xml.etree import ElementTree
from travel_crawlers.agencies.tahagasht.html import Document
from playwright.async_api import async_playwright
from neshan_transport import BrowserLane
from travel_crawlers.core.browser import validate_cdp_url
from travel_crawlers.core.serialization import safe_url, write_private, utc, SECRET

HOSTS = {'dalahoo.com', 'www.dalahoo.com'}
MAX_BYTES = 4 * 1024 * 1024
PUBLIC_PATHS = {'/', '/robots.txt', '/404.html', '/trip.cfm', '/tourlist.cfm',
                '/destination.cfm', '/destinationlist.cfm', '/services.cfm',
                '/norouz.cfm', '/news.cfm', '/wtourtype.cfm', '/wreltours.cfm',
                '/compare.cfm', '/about.cfm', '/contact.cfm', '/feedback.cfm',
                '/en/index.cfm', '/en/news.cfm', '/en/services.cfm'}
PUBLIC_KEYS = {'id','type','tab','loc','page','yseason','chandrooze','tid','error'}


def scoped(url):
    try:
        p = urlsplit(url)
        return p.scheme in {'http','https'} and p.hostname in HOSTS and not p.username and not p.password and p.port in {None,80,443}
    except ValueError:
        return False


def public_link(url, base):
    result = urljoin(base,url)
    return safe_url(result) if scoped(result) else None


def audit_url(url):
    if not scoped(url):
        return False
    p = urlsplit(url)
    return (p.path in PUBLIC_PATHS or re.fullmatch(r'/sitemap(?:_[a-z_]+)?\.xml',p.path)) and all(
        key in PUBLIC_KEYS and not SECRET.search(key) for key,_ in parse_qsl(p.query,keep_blank_values=True))


def structure(html, url):
    # Reuse the existing generic bounded HTML tree, never Tahagasht selectors.
    root = Document(html).root
    # Financial/account forms and attributed testimonials are unrelated to tour facts.
    for node in list(root.walk()):
        identity = node.attrs.get('id','')+' '+node.attrs.get('class','')
        if node.tag == 'table' and any(v in node.text() for v in ('شماره شبا','شماره کارت','شماره حساب')) or re.search(r'comment|testimonial|quote|review|matlab_comm|matcom_',identity,re.I):
            if node.parent and node in node.parent.children:
                node.parent.children.remove(node)
    def text(node):
        return node.text(skip=('script','style','noscript'))
    links = [{'text':text(a)[:160],'url':link} for a in root.all('a[href]')
             if (link := public_link(a.attrs['href'],url))]
    headings = [{'tag':e.tag,'id':e.attrs.get('id'),'class':e.attrs.get('class','').split(),'text':text(e)[:500]}
                for e in root.all('h1,h2,h3,h4')][:120]
    tables = [{'id':t.attrs.get('id'),'class':t.attrs.get('class','').split(),
               'rows':[[{'tag':c.tag,'text':text(c)[:1200],
                          'rowspan':c.attrs.get('rowspan'),'colspan':c.attrs.get('colspan')} for c in r.all('th,td')][:20]
                       for r in t.all('tr')][:120]} for t in root.all('table')][:30]
    controls = [{'tag':e.tag,'type':e.attrs.get('type'),'id':e.attrs.get('id'),'name':e.attrs.get('name'),
                 'text':text(e)[:150]} for e in root.all('select,button,input')
                if e.attrs.get('type') not in {'hidden','password'}][:100]
    title = root.one('title')
    return {'title':text(title) if title else None,'headings':headings,
            'links':links[:4000], 'link_count':len(links),'tables':tables,'controls':controls,
            'text':text(root)[:24000],
            'dom_ids':list(dict.fromkeys(n.attrs['id'] for n in root.walk() if n.attrs.get('id') and not SECRET.search(n.attrs['id'])))[:300],
            'script_functions':sorted(set(re.findall(r'function\s+(\w+)\s*\(',html)))[:120],
            'source_endpoint_paths':sorted(set(re.findall(r'[\w/.-]+\.cfm',html)))[:100],
            'event_functions':sorted(set(re.findall(r'(\w+)\s*\(', ' '.join(v for n in root.walk() for k,v in n.attrs.items() if k.startswith('on')))))[:120]}


async def http(urls, output):
    count, total = 0, 0
    rows = []
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(limit=2),timeout=aiohttp.ClientTimeout(total=30),
                                    cookie_jar=aiohttp.DummyCookieJar(),headers={'User-Agent':'Neshan-Dalahoo-Source-Audit/1.0'}) as client:
        for i, url in enumerate(urls):
            if not audit_url(url):
                raise ValueError('Out-of-scope URL')
            hops = []
            try:
                for _ in range(5):
                    if count >= 80:
                        raise ValueError('HTTP request budget reached')
                    count += 1
                    async with client.get(url,allow_redirects=False) as response:
                        hops.append({'url':safe_url(url),'status':response.status})
                        if response.status in {301,302,303,307,308}:
                            url = urljoin(url,response.headers.get('Location',''))
                            if not audit_url(url):
                                raise ValueError('Out-of-scope redirect')
                            continue
                        body = bytearray()
                        async for chunk in response.content.iter_chunked(65536):
                            if len(body)+len(chunk)>MAX_BYTES:
                                raise ValueError('Response exceeds 4 MiB decoded-byte cap')
                            body.extend(chunk)
                        total += len(body)
                        text = body.decode(response.charset or 'utf-8',errors='replace')
                        row = {'observed_at':utc(),'url':safe_url(url),'status':response.status,'redirects':hops,
                               'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),
                               'content_type':response.content_type}
                        if response.content_type in {'text/xml','application/xml'} or text.lstrip().startswith('<?xml'):
                            xml = ElementTree.fromstring(text)
                            locations = [safe_url(e.text.strip()) for e in xml.iter() if e.tag.split('}')[-1]=='loc' and e.text and scoped(e.text.strip())]
                            row.update(xml_root=xml.tag.split('}')[-1],locations=locations[:50000],location_count=len(locations))
                        elif response.content_type == 'text/plain':
                            row['text'] = text[:24000]
                        else:
                            row.update(structure(text,url))
                        write_private(output/f'http-{i:02d}.json',row)
                        rows.append({'url':row['url'],'status':row['status'],'bytes':len(body),'file':f'http-{i:02d}.json'})
                        print(json.dumps(rows[-1],ensure_ascii=False),flush=True)
                        break
                else:
                    raise ValueError('Redirect hop cap reached')
            except (aiohttp.ClientError,asyncio.TimeoutError,ValueError,ElementTree.ParseError) as exc:
                row = {'url':safe_url(url),'error_type':type(exc).__name__,'error':str(exc)[:200],'redirects':hops}
                write_private(output/f'http-{i:02d}.json',row)
                rows.append({'url':safe_url(url),'error_type':type(exc).__name__})
                print(json.dumps(rows[-1]),flush=True)
            await asyncio.sleep(0.75)
    return {'requests':count,'decoded_bytes':total,'rows':rows,'active_http_concurrency':1,'pool_limit':2}


async def browser(urls,output,cdp,preview=False):
    lane = BrowserLane(Path.home()/'.local/state/neshan-cdp',cdp)
    rows = []
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(cdp)
            operator = list(browser.contexts[0].pages)
            context = await browser.new_context(viewport={'width':1280,'height':900})
            context.set_default_timeout(30000)
            try:
                page = await context.new_page()
                async def read_only(route):
                    if route.request.method != 'GET' or urlsplit(route.request.url).path.endswith(('trip_order.cfm','fumost_aj.cfm')):
                        await route.abort()
                    else:
                        await route.continue_()
                await context.route('**/*',read_only)
                network = []
                def response(r):
                    if r.request.resource_type in {'document','xhr','fetch'} and len(network)<300:
                        p = urlsplit(r.url)
                        network.append({'url':safe_url(r.url) if p.hostname in HOSTS else f'{p.scheme}://{p.netloc}{p.path}',
                                        'status':r.status,'method':r.request.method,'type':r.request.resource_type})
                page.on('response',response)
                for i,url in enumerate(urls):
                    if not audit_url(url):
                        raise ValueError('Out-of-scope URL')
                    network.clear()
                    try:
                        await page.goto(url,wait_until='domcontentloaded',timeout=30000)
                        if not audit_url(page.url):
                            raise ValueError('Out-of-scope browser redirect')
                        await page.wait_for_timeout(1000)
                        html = await page.content()
                        if len(html.encode())>MAX_BYTES:
                            raise ValueError('DOM exceeds 4 MiB cap')
                        row = {'observed_at':utc(),'url':safe_url(page.url),'requested_url':safe_url(url),
                               'network':list(network),'dom_bytes':len(html.encode()),**structure(html,page.url)}
                        row['scripts'] = await page.locator('script[src]').evaluate_all('es=>es.map(e=>e.src)')
                        row['scripts'] = [public_link(v,page.url) for v in row['scripts'] if public_link(v,page.url)]
                        row['groups'] = await page.evaluate('''()=>({
                          cards:Array.from(document.querySelectorAll('.trippack')).slice(0,200).map(e=>({
                            text:e.innerText.slice(0,700),links:Array.from(e.querySelectorAll('a[href]')).map(a=>a.getAttribute('href'))})),
                          sections:Array.from(document.querySelectorAll('article.tour section[id],article.tour h2')).slice(0,80).map(e=>({tag:e.tagName,id:e.id,class:e.className,heading:e.querySelector('h2,h3')?.textContent|| (e.matches('h2')?e.textContent:null)})),
                          controls:Array.from(document.querySelectorAll('select')).map(e=>({id:e.id,options:Array.from(e.options).map(o=>({text:o.textContent,value:o.value}))})),
                          forms:Array.from(document.forms).map(e=>({id:e.id,method:e.method,action:e.getAttribute('action')}))
                        })''')
                        if preview and urlsplit(page.url).path == '/tourlist.cfm':
                            row['season_links']=await page.locator('#line_tag a').evaluate_all('es=>es.map(e=>({text:e.textContent,url:e.href}))')
                            views=[]
                            for selector in ('#listButton','#dateButton','#aksButton'):
                                if await page.locator(selector).count():
                                    await page.locator(selector).click()
                                    views.append({'control':selector,'visible_cards':await page.locator('.trippack:visible').count(),
                                        'visible_group_rows':await page.locator('#tlist_rows:visible').count(),
                                        'visible_date_rows':await page.locator('#tlist_rows2:visible').count()})
                            row['listing_views']=views
                            row['preview_network']=list(network)
                        if preview and urlsplit(page.url).path == '/trip.cfm' and await page.locator('#p_select').count():
                            states=[]
                            for choice in ('1','3'):
                                if not await page.locator(f'#p_select option[value="{choice}"]').count():
                                    continue
                                await page.locator('#p_select').select_option(choice)
                                await page.wait_for_timeout(400)
                                for count in ('1','2'):
                                    if await page.locator(f'#capacityOption select option[value="{count}"]').count():
                                        await page.locator('#capacityOption select').select_option(count)
                                    states.append({'registration_type':choice,'requested_count':count,
                                        'public_price':await page.locator('#da_cost').inner_text(),
                                        'passenger_options':await page.locator('#capacityOption').inner_text()})
                            row['preview']=states
                            row['preview_network']=list(network)
                        write_private(output/f'browser-{i:02d}.json',row)
                        try:
                            await page.screenshot(path=str(output/f'browser-{i:02d}.png'),timeout=10000)
                        except Exception as exc:
                            row['screenshot_error'] = type(exc).__name__
                            write_private(output/f'browser-{i:02d}.json',row)
                        rows.append({'url':row['url'],'file':f'browser-{i:02d}.json','title':row['title'],'links':row['link_count'],'tables':len(row['tables'])})
                    except Exception as exc:
                        row = {'url':safe_url(url),'error_type':type(exc).__name__}
                        write_private(output/f'browser-{i:02d}.json',row)
                        rows.append(row)
                    print(json.dumps(rows[-1],ensure_ascii=False),flush=True)
                    await asyncio.sleep(0.75)
            finally:
                await context.close()
            assert all(not p.is_closed() for p in operator)
            return {'browser_navigations':len(urls),'rows':rows,'operator_tabs_preserved':True,'browser_concurrency':1}
    finally:
        lane.close()


async def main(args):
    args.output.mkdir(parents=True,exist_ok=True,mode=0o700)
    if len(args.url) > (40 if args.mode == 'browser' else 80):
        raise ValueError('Navigation/request input budget exceeded')
    started,cpu=time.monotonic(),time.process_time()
    async with asyncio.timeout(1200):
        result = await (browser(args.url,args.output,validate_cdp_url(args.cdp),args.preview) if args.mode == 'browser' else http(args.url,args.output))
    result.update(elapsed_seconds=round(time.monotonic()-started,3),process_cpu_seconds=round(time.process_time()-cpu,3),
                  process_vmhwm=next(l.strip() for l in Path('/proc/self/status').read_text().splitlines() if l.startswith('VmHWM')),
                  memory_scope='Python audit process; excludes shared Chrome and Playwright driver')
    write_private(args.output/'metrics.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=['http','browser'],required=True)
    parser.add_argument('--url',action='append',required=True)
    parser.add_argument('--output',type=Path,default=Path('var/health/dalahoo-source-audit'))
    parser.add_argument('--cdp',default='http://127.0.0.1:9339')
    parser.add_argument('--preview',action='store_true',help='Read-only public registration/count selectors; block non-GET requests, never submit')
    asyncio.run(main(parser.parse_args()))
