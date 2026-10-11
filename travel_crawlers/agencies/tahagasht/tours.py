"""Crawl sitemap tour categories and exhaust their native show-more controls."""

import argparse
import asyncio
import base64
import gzip
import hashlib
import json
import os
import re
import time
from contextlib import suppress
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import async_playwright

from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.pacing import Pacer
from travel_crawlers.core.serialization import jsdump, json_body, redact, safe_url, utc
from travel_crawlers.core.sitemap import parse_sitemap

from .audit import Recorder
from .availability import AVAILABILITY_MODE, availability_basis
from .config import DEFAULT_DB, ORIGIN
from .crawl import FETCH_EXTRACT, browser_fetch
from .extract import EXTRACT
from .prices import LISTING_PRICE_JS
from .scope import normalize_url
from .store import Store

HOSTS = {'www.tahagasht.com', 'tahagasht.com'}
SCHEMA = '''
CREATE TABLE IF NOT EXISTS tour_category_seeds(
 url TEXT PRIMARY KEY,source_sitemap TEXT,in_current_sitemap INTEGER DEFAULT 1,
 status TEXT DEFAULT 'pending',attempts INTEGER DEFAULT 0,next_after REAL DEFAULT 0,
 http_status INTEGER,title TEXT,category_id TEXT,card_count INTEGER DEFAULT 0,
 eligible_count INTEGER DEFAULT 0,visible_count INTEGER DEFAULT 0,click_count INTEGER DEFAULT 0,
 completion_reason TEXT,evidence_json TEXT,seeded_at TEXT,observed_at TEXT,error TEXT);
CREATE INDEX IF NOT EXISTS tour_category_seed_status ON tour_category_seeds(in_current_sitemap,status,next_after);
CREATE TABLE IF NOT EXISTS tour_listing_catalog(
 item_key TEXT PRIMARY KEY,kind TEXT,item_url TEXT,title TEXT,subtitle TEXT,
 origin_code TEXT,destination_code TEXT,tag_ids_json TEXT,airline_codes_json TEXT,
 search_config_json TEXT,latest_data_json TEXT,first_seen_at TEXT,last_seen_at TEXT);
CREATE INDEX IF NOT EXISTS tour_listing_catalog_url ON tour_listing_catalog(item_url);
CREATE TABLE IF NOT EXISTS tour_category_items(
 seed_url TEXT REFERENCES tour_category_seeds(url),ordinal INTEGER,
 item_key TEXT REFERENCES tour_listing_catalog(item_key),
 excluded_by_page INTEGER,visible_after_expansion INTEGER,data_json TEXT,
 PRIMARY KEY(seed_url,ordinal));
CREATE INDEX IF NOT EXISTS tour_category_item_key ON tour_category_items(item_key);
CREATE TABLE IF NOT EXISTS tour_category_expansions(
 seed_url TEXT REFERENCES tour_category_seeds(url),ordinal INTEGER,observed_at TEXT,
 button_text TEXT,before_json TEXT,after_json TEXT,requests_json TEXT,
 PRIMARY KEY(seed_url,ordinal));
CREATE TABLE IF NOT EXISTS tour_category_responses(
 seed_url TEXT REFERENCES tour_category_seeds(url),ordinal INTEGER,entry_json_gzip BLOB,
 PRIMARY KEY(seed_url,ordinal));
'''

# Scope membership to the actual tour listing, not navigation/recommendations.
STATE = r'''()=>{
 const visible=e=>!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)&&getComputedStyle(e).visibility!=='hidden';
 const roots=[...document.querySelectorAll('section.tim-section.newTours')];
 if(!roots.length&&document.querySelector('#tour-list-container'))roots.push(document.querySelector('#tour-list-container'));
 return {category_id:document.querySelector('#categoryId')?.value||null,
   show_more_state:typeof window.showMore==='boolean'?window.showMore:null,
   sections:roots.map((e,index)=>{
    const listing=e.id==='tour-list-container'?e:e.querySelector('#tour-list-container');
    const cards=[...(listing?.querySelectorAll('.tourPackageItem')||[])];
    const eligible=cards.filter(c=>!c.classList.contains('d-none'));
    const b=e.querySelector('#show-more-btn');
    return {index,id:e.id,listing_present:!!listing,total:cards.length,eligible:eligible.length,visible:eligible.filter(visible).length,
      excluded:cards.length-eligible.length,button:b?{text:b.textContent.trim(),visible:visible(b),disabled:b.disabled}:null}
   })};
}'''

CARDS = r'''()=>{
 const roots=[...document.querySelectorAll('section.tim-section.newTours')];
 if(!roots.length&&document.querySelector('#tour-list-container'))roots.push(document.querySelector('#tour-list-container'));
 const text=e=>(e?.textContent||'').replace(/\s+/g,' ').trim();
 const attrs=e=>Object.fromEntries([...e.attributes].filter(a=>!/^on/i.test(a.name)&&!/nonce|token|csrf|password/i.test(a.name)).map(a=>[a.name,a.value]));
 const visible=e=>!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)&&getComputedStyle(e).visibility!=='hidden';
 return roots.flatMap((root,section)=>[...(root.id==='tour-list-container'?root:root.querySelector('#tour-list-container'))?.querySelectorAll('.tourPackageItem')||[]].map((e,ordinal)=>({
   section,ordinal,package_id:e.querySelector('.lmst-ticket')?.className.match(/(?:^|\s)(\d+)(?=\s|$)/)?.[1]||null,
   title:text(e.querySelector('.packageInfoList .customTitle,h3.customTitle')),
   subtitle:text(e.querySelector('.subTitlePackage')),text:text(e),attributes:attrs(e),
   excluded:e.classList.contains('d-none'),visible:visible(e),
   links:[...e.querySelectorAll('a[href]')].map(a=>({text:text(a),url:new URL(a.getAttribute('href'),location.href).href,
     enabled:!a.classList.contains('disabled')&&a.getAttribute('aria-disabled')!=='true'&&visible(a)})),
   controls:[...e.querySelectorAll('button[data-bs-target],[data-tag-ids]')].map(b=>({text:text(b),attributes:attrs(b),
     enabled:!b.disabled&&b.getAttribute('aria-disabled')!=='true'&&visible(b)})),
   images:[...e.querySelectorAll('img')].map(i=>({url:new URL(i.getAttribute('data-src')||i.getAttribute('src')||'',location.href).href,alt:i.alt})),
   duration:text(e.querySelector('.daynights')),accommodation:text(e.querySelector('.airline-hotel')),
   tags:[...e.querySelectorAll('.packageTagItem')].map(text),
   prices:[...e.querySelectorAll('.lmsttl-price')].map(listingPrice)
 })));}'''

CARDS = CARDS.replace("const roots=", LISTING_PRICE_JS + "\n const roots=", 1)


def category_url(url):
    normalized=normalize_url(url)
    return normalized if normalized and re.fullmatch(r'/tours/[^/]+',urlsplit(normalized).path) and urlsplit(normalized).path!='/tours/item' else None


def fingerprint(card):
    detail_urls=sorted({url for link in card['links'] if (url:=normalize_url(link['url'])) and urlsplit(url).path.startswith('/tours/item/')})
    config={k.removeprefix('data-'):v for control in card['controls'] for k,v in control['attributes'].items()
            if k.startswith('data-') and k not in ('data-bs-toggle','data-bs-target','data-tour-title')}
    tags=sorted({t.strip() for t in config.get('tag-ids','').split(',') if t.strip()})
    airlines=sorted({a.strip() for a in config.get('expected-airline-codes','').split(',') if a.strip()})
    kind='detail_page' if detail_urls else 'dated_search' if config else 'listing_card'
    # A static detail can have different airlines/departures; retain each offer.
    identity={'urls':detail_urls,'config':config,'source':card['attributes'].get('data-pkg-source')}
    if not config and not detail_urls:
        identity.update(title=card['title'],subtitle=card['subtitle'])
    key=kind+':'+hashlib.sha256(json.dumps(identity,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return key,kind,detail_urls[0] if detail_urls else None,config,tags,airlines


def save_items(store,url,cards):
    db=store.db
    at=utc()
    db.execute('DELETE FROM tour_category_items WHERE seed_url=?',(url,))
    for ordinal,card in enumerate(cards):
        card=redact(card)
        key,kind,item_url,config,tags,airlines=fingerprint(card)
        db.execute('''INSERT INTO tour_listing_catalog VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
          ON CONFLICT(item_key) DO UPDATE SET title=excluded.title,subtitle=excluded.subtitle,
          latest_data_json=excluded.latest_data_json,last_seen_at=excluded.last_seen_at''',
          (key,kind,item_url,card['title'],card['subtitle'],config.get('origin-code'),config.get('dest-code'),
           jsdump(tags),jsdump(airlines),jsdump(config),jsdump(card),at,at))
        db.execute('INSERT INTO tour_category_items VALUES(?,?,?,?,?,?)',
                   (url,ordinal,key,int(card['excluded']),int(card['visible']),jsdump(card)))
        if item_url:
            store.enqueue(item_url,'tour_category_item',url,1)


def reconcile_offers(store):
    """Reapply the shared rule to observed cards without changing observation times."""
    changed = 0
    with store.db:
        seeds = store.db.execute("""SELECT url,evidence_json FROM tour_category_seeds WHERE status='complete'
            AND json_extract(evidence_json,'$.mode')=?""", (AVAILABILITY_MODE,)).fetchall()
        for seed in seeds:
            count = 0
            for row in store.db.execute('SELECT ordinal,data_json FROM tour_category_items WHERE seed_url=?', (seed['url'],)).fetchall():
                card = json.loads(row['data_json'])
                offered = bool(availability_basis(card))
                changed += offered != card.get('offered_now')
                card.update(offered_now=offered, excluded=not offered)
                count += offered
                store.db.execute('UPDATE tour_category_items SET excluded_by_page=?,data_json=? WHERE seed_url=? AND ordinal=?',
                                 (int(not offered),jsdump(card),seed['url'],row['ordinal']))
            evidence = json.loads(seed['evidence_json'])
            evidence.setdefault('after', {})['offered_cards'] = count
            evidence['availability_rule'] = 'enabled_action_and_native_upcoming_or_published_dates_or_flexible_booking'
            store.db.execute('UPDATE tour_category_seeds SET eligible_count=?,visible_count=?,evidence_json=? WHERE url=?',
                             (count,count,jsdump(evidence),seed['url']))
        for row in store.db.execute('SELECT item_key,latest_data_json FROM tour_listing_catalog').fetchall():
            card = json.loads(row['latest_data_json'])
            if 'offered_now' in card:
                card.update(offered_now=bool(availability_basis(card)), excluded=not availability_basis(card))
                store.db.execute('UPDATE tour_listing_catalog SET latest_data_json=? WHERE item_key=?', (jsdump(card),row['item_key']))
    return changed


def needs_expansion(state):
    def has_more(s):
        button=s['button']
        return bool(button and button['visible'] and not button['disabled'] and
                    re.search(r'بیشتر|more|مشاهده همه|نمایش همه',button['text'],re.IGNORECASE))
    return [s for s in state['sections'] if s['eligible']>s['visible'] or has_more(s)]


class StaticCache:
    """Reuse public static resources within this run; preserve actual page scripts."""
    def __init__(self):
        self.cache={}
        self.locks={}

    async def route(self,route):
        req=route.request
        host=urlsplit(req.url).hostname
        if host not in HOSTS or req.resource_type in ('image','font','media'):
            await route.abort()
            return
        if req.method=='GET' and req.resource_type in ('script','stylesheet'):
            lock=self.locks.setdefault(req.url,asyncio.Lock())
            async with lock:
                try:
                    cached=self.cache.get(req.url)
                    if cached is None:
                        response=await route.fetch(timeout=30000)
                        cached=(response.status,response.headers,await response.body())
                        if response.status==200:
                            self.cache[req.url]=cached
                        await response.dispose()
                    status,headers,body=cached
                    await route.fulfill(status=status,headers=headers,body=body)
                except Exception:  # noqa: BLE001 -- the page's readiness check detects failed scripts
                    with suppress(Exception):
                        await route.abort()
        else:
            await route.continue_()


async def seed_categories(store,page,refresh=False):
    await page.goto(ORIGIN+'/robots.txt',wait_until='domcontentloaded',timeout=30000)
    robots=await browser_fetch(page,ORIGIN+'/robots.txt')
    if robots['status']!=200:
        raise RuntimeError('robots.txt unavailable')
    store.meta('robots',robots['body']);store.robots.parse(robots['body'].splitlines())
    pending=[ORIGIN+'/sitemap.xml'];seen=set();seeds=[]
    while pending:
        url=pending.pop()
        if url in seen:
            continue
        seen.add(url)
        response=await browser_fetch(page,url)
        if response['status']!=200:
            raise RuntimeError('Sitemap unavailable: '+url)
        store.db.execute('INSERT OR REPLACE INTO assets VALUES(?,?,?,?,?,?)',
            (url,200,response['type'],hashlib.sha256(response['body'].encode()).hexdigest(),gzip.compress(response['body'].encode()),utc()))
        index,urls=parse_sitemap(response['body'])
        if index:
            pending.extend(u for u in urls if urlsplit(u).hostname in HOSTS)
        else:
            seeds.extend((seed,url) for u in urls if (seed:=category_url(u)))
    if not seeds:
        raise RuntimeError('No tour category URLs found in sitemap; existing inventory preserved')
    with store.db:
        store.db.execute('UPDATE tour_category_seeds SET in_current_sitemap=0')
        for url,source in seeds:
            store.db.execute('''INSERT INTO tour_category_seeds(url,source_sitemap,seeded_at) VALUES(?,?,?)
              ON CONFLICT(url) DO UPDATE SET in_current_sitemap=1,source_sitemap=excluded.source_sitemap,seeded_at=excluded.seeded_at''',(url,source,utc()))
            store.enqueue(url,'tour_category_sitemap')
        if refresh:
            store.db.execute("UPDATE tour_category_seeds SET status='pending',attempts=0,next_after=0,error=NULL WHERE in_current_sitemap=1")
    return len({u for u,_ in seeds})


async def expand(page,url,store,max_more):
    await page.wait_for_function("!document.querySelector('#show-more-btn') || typeof window.updateTourPackagesVisibility==='function'",timeout=15000)
    # The normal page loader waits for its automatic guest/session lookup. Let
    # that read finish rather than leaving an overlay over the listing control.
    await page.locator('body > .spinner').first.wait_for(state='hidden',timeout=20000)
    if await page.locator('#loaderFilter').count():
        await page.locator('#loaderFilter').first.wait_for(state='hidden',timeout=20000)
    await page.wait_for_timeout(250)
    initial=await page.evaluate(STATE)
    if not any(s['listing_present'] for s in initial['sections']):
        alerts=await page.locator('.block_tours2 .alert').all_text_contents()
        if not any('نتیجه ای یافت نشد' in text or 'نتیجه‌ای یافت نشد' in text for text in alerts):
            raise RuntimeError('No recognized listing or explicit empty-list response')
    state=initial
    actions=[]
    recorder=Recorder()
    requests=[]
    pending=set()
    seen=set()

    def request_listener(req):
        if urlsplit(req.url).hostname in HOSTS and req.resource_type in ('xhr','fetch'):
            pending.add(req)
            seen.add(req)
            requests.append({'url':safe_url(req.url),'method':req.method,'body':json_body(req.post_data),'kind':req.resource_type})

    def finished_listener(req):
        pending.discard(req)

    def response_listener(response):
        if response.request in seen:
            recorder.listen(response)

    page.on('request',request_listener);page.on('response',response_listener)
    page.on('requestfinished',finished_listener);page.on('requestfailed',finished_listener)
    try:
        origin_options=await page.locator('.js-source-city-btn').evaluate_all('(els)=>els.map(e=>({code:e.dataset.code,source_text:e.dataset.text||null}))')
        origins=[option['code'] for option in origin_options]
        merged={}
        # Capture every unfiltered origin before the checked filter replaces the DOM.
        for phase in ('published', 'upcoming'):
            for option in origin_options or [None]:
                origin=option['code'] if option else None
                if option:
                    await page.locator('.js-source-city-btn').evaluate_all('(els,option)=>els.find(e=>e.dataset.code===option.code&&(e.dataset.text||null)===(option.source_text||null)).click()',option)
                    await page.wait_for_timeout(250)
                    if await page.locator('#loaderFilter').count():
                        await page.locator('#loaderFilter').first.wait_for(state='hidden',timeout=20000)
                    state=await page.evaluate(STATE)
                # The source filter also submits the selected origin. Apply it for
                # every native city tab, then expand only the returned upcoming list.
                if phase == 'upcoming' and any(section['listing_present'] for section in initial['sections']):
                    checkbox=page.locator('#filter-sidebar input[name="upcomingTours"]')
                    if await checkbox.count()!=1:
                        raise RuntimeError('Upcoming-tour filter is missing or ambiguous')
                    await checkbox.check()
                    before=state
                    start=len(requests)
                    async with page.expect_response(lambda response: urlsplit(response.url).path.endswith('/tours2_filter_handler.php'), timeout=30000) as result:
                        await page.locator('#apply-filters').click(timeout=10000)
                    response=await result.value
                    body=await response.text()
                    submitted=parse_qs(response.request.post_data or '')
                    recognized=bool(re.search(r'class=[\"\'][^\"\']*\btourPackageItem\b',body) or 'نتیجه ای یافت نشد' in body or 'نتیجه‌ای یافت نشد' in body)
                    exact_origin=not option or not option['source_text'] or submitted.get('selected_source_text')==[option['source_text']]
                    if response.status!=200 or submitted.get('upcomingTours')!=['on'] or not recognized or not exact_origin:
                        raise RuntimeError('Upcoming-tour filter did not return a verified successful response')
                    await page.wait_for_function('!window.jQuery || window.jQuery.active===0',timeout=30000)
                    if await page.locator('#loaderFilter').count():
                        await page.locator('#loaderFilter').first.wait_for(state='hidden',timeout=20000)
                    await page.wait_for_timeout(250)
                    state=await page.evaluate(STATE)
                    if not any(section['total'] for section in state['sections']):
                        alerts=await page.locator('.block_tours2 .alert').all_text_contents()
                        if not any('نتیجه ای یافت نشد' in text or 'نتیجه‌ای یافت نشد' in text for text in alerts):
                            raise RuntimeError('Upcoming filter returned no cards without an explicit empty response')
                    actions.append({'button':'upcomingTours', 'at':utc(), 'before':before, 'after':state, 'requests':requests[start:]})
                while needs_expansion(state):
                    if len(actions)>=max_more:
                        raise RuntimeError('Show-more safety limit reached before completion')
                    section=needs_expansion(state)[0]
                    if not section['button'] or not section['button']['visible'] or section['button']['disabled']:
                        raise RuntimeError('Hidden eligible cards have no enabled show-more control')
                    before=state
                    start=len(requests)
                    roots=page.locator('section.tim-section.newTours')
                    root=roots.nth(section['index']) if await roots.count() else page.locator('#tour-list-container')
                    button=root.locator('#show-more-btn')
                    await button.click(timeout=10000)
                    # Wait for the native event and any future asynchronous implementation.
                    last=None;stable=0
                    for _ in range(60):
                        await page.wait_for_timeout(250)
                        state=await page.evaluate(STATE)
                        signature=jsdump(state)
                        stable=stable+1 if signature==last else 0
                        last=signature
                        active=await page.evaluate('!window.jQuery || window.jQuery.active===0')
                        if stable>=1 and active and not pending:
                            break
                    else:
                        raise RuntimeError('Show-more action did not settle before its timeout')
                    await recorder.flush()
                    actions.append({'button':section['button']['text'],'at':utc(),'before':before,'after':state,'requests':requests[start:]})
                    if len(actions)>=2 and state==actions[-2]['before']:
                        raise RuntimeError('Show-more control cycles without exhausting the listing')
                    if state==before:
                        raise RuntimeError('Show-more control made no progress')
                captured=await page.evaluate(CARDS)
                if len(captured)!=sum(s['total'] for s in state['sections']):
                    raise RuntimeError('Listing changed during extraction')
                for card in captured:
                    card['upcoming_filter_applied']=phase == 'upcoming'
                    card['availability_basis']=availability_basis(card)
                    card['offered_now']=bool(card['availability_basis'])
                    card['observed_origins']=[origin] if card['offered_now'] and origin else []
                    # Different cards can link to the same detail/search configuration.
                    # Keep each occurrence while merging its views across origin tabs.
                    key=(fingerprint(card)[0],card.get('package_id') or (card['section'],card['ordinal']))
                    previous=merged.get(key)
                    if not previous or card['offered_now'] or (card['visible'] and not previous['visible']):
                        if previous:
                            card['observed_origins']=sorted(set(previous['observed_origins']+card['observed_origins']))
                        merged[key]=card
        cards=list(merged.values())
        for card in cards:
            card['excluded']=not card['offered_now']
            card['native_filter_checked']=True
        state={**state,'origin_codes_checked':origins,'origin_options_checked':origin_options,'unique_cards':len(cards),
               'offered_cards':sum(c['offered_now'] for c in cards)}
        return initial,state,cards,actions,recorder
    finally:
        page.remove_listener('request',request_listener)
        page.remove_listener('response',response_listener)
        page.remove_listener('requestfinished',finished_listener)
        page.remove_listener('requestfailed',finished_listener)
        await recorder.flush()
        # Even an interrupted/incomplete expansion retains its request evidence.
        with store.db:
            store.db.execute('DELETE FROM tour_category_expansions WHERE seed_url=?',(url,))
            store.db.execute('DELETE FROM tour_category_responses WHERE seed_url=?',(url,))
            for i,action in enumerate(actions):
                store.db.execute('INSERT INTO tour_category_expansions VALUES(?,?,?,?,?,?,?)',
                    (url,i,action['at'],action['button'],jsdump(action['before']),jsdump(action['after']),jsdump(redact(action['requests']))))
            for i,entry in enumerate(recorder.entries):
                store.db.execute('INSERT INTO tour_category_responses VALUES(?,?,?)',(url,i,gzip.compress(jsdump(redact(entry)).encode())))


def summary(store):
    db=store.db
    return {'observed_at':utc(),'seeds':db.execute('SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1').fetchone()[0],
        'statuses':dict(db.execute('SELECT status,COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 GROUP BY status')),
        'category_card_rows':db.execute('SELECT COUNT(*) FROM tour_category_items').fetchone()[0],
        'unique_listings':db.execute('SELECT COUNT(DISTINCT item_key) FROM tour_category_items').fetchone()[0],
        'eligible_category_card_rows':db.execute('SELECT COUNT(*) FROM tour_category_items WHERE excluded_by_page=0').fetchone()[0],
        'clicks':db.execute('SELECT COUNT(*) FROM tour_category_expansions').fetchone()[0],
        'show_more_requests':db.execute('SELECT COALESCE(SUM(json_array_length(requests_json)),0) FROM tour_category_expansions').fetchone()[0],
        'captured_expansion_window_responses':db.execute('SELECT COUNT(*) FROM tour_category_responses').fetchone()[0]}


async def follow_items(store,pages,pacer):
    """Fetch only discovered detail links missing from the existing page archive."""
    targets=[row[0] for row in store.db.execute('''SELECT DISTINCT c.item_url FROM tour_listing_catalog c
      JOIN tour_category_items i ON i.item_key=c.item_key
      JOIN tour_category_seeds s ON s.url=i.seed_url
      LEFT JOIN pages p ON p.url=c.item_url
      WHERE s.in_current_sitemap=1 AND s.status='complete' AND c.item_url IS NOT NULL AND p.url IS NULL''')
      if store.robots.can_fetch('*',row[0])]
    counts={'targets':len(targets),'saved':0,'not_found':0,'failed':0}
    queue=asyncio.Queue()
    for url in targets:
        queue.put_nowait(url)
    async def worker(page):
        if not targets:
            return
        await page.goto(ORIGIN+'/robots.txt',wait_until='domcontentloaded')
        while not queue.empty():
            url=queue.get_nowait()
            for attempt in range(3):
                try:
                    await pacer.wait()
                    response=await page.evaluate(FETCH_EXTRACT,url)
                    status=response['status']
                    if status==429 or status>=500:
                        if status==429:
                            pacer.next=max(pacer.next,time.monotonic()+60)
                        raise RuntimeError('HTTP '+str(status))
                    if 200<=status<300 and response.get('snapshot_gzip_b64'):
                        snapshot=json.loads(gzip.decompress(base64.b64decode(response['snapshot_gzip_b64'])))
                        snapshot['_html_gzip_b64']=response['html_gzip_b64']
                        snapshot['_html_sha256']=response['html_sha256']
                        store.save_page(url,response['url'],status,snapshot)
                        store.finish(url,'done',status);counts['saved']+=1
                    else:
                        store.finish(url,'not_found' if status in (404,410) else 'blocked' if status==403 else 'skipped',status)
                        counts['not_found']+=1
                    break
                except Exception as exc:  # noqa: BLE001 -- retain failed detail targets
                    if attempt==2:
                        store.finish(url,'failed',error=str(exc).splitlines()[0][:200]);counts['failed']+=1
                    else:
                        await asyncio.sleep(2)
            print(jsdump({'detail_progress':counts}),flush=True)
    await asyncio.gather(*(worker(p) for p in pages))
    store.meta('tour_category_details',counts)


async def crawl(args):
    if getattr(args, 'transport', 'http') == 'http':
        from .http_crawl import run
        return await run(args, categories=True)
    from neshan_transport import BrowserLane
    lane = BrowserLane(Path.home()/'.local/state/neshan-cdp', args.cdp_url)
    try:
        return await browser_crawl(args)
    finally:
        lane.close()


async def browser_crawl(args):
    store=Store(args.db)
    store.db.executescript(SCHEMA)
    store.db.execute("UPDATE tour_category_seeds SET status='pending' WHERE status='running'");store.db.commit()
    if args.retry_failed:
        store.db.execute("UPDATE tour_category_seeds SET status='pending',attempts=0,error=NULL WHERE status='failed'");store.db.commit()
    pacer=Pacer(args.delay);cache=StaticCache();pages=[];scheduled=0;processed=0
    initial_pages=[]
    try:
        async with async_playwright() as pw:
            browser=await pw.chromium.connect_over_cdp(args.cdp_url,timeout=15000)
            context=browser.contexts[0];initial_pages=list(context.pages)
            try:
                for _ in range(args.workers):
                    page=await context.new_page();pages.append(page)
                    await page.set_viewport_size({'width':1360,'height':1000})
                    await page.route('**/*',cache.route)
                count=await seed_categories(store,pages[0],args.refresh)
                print(jsdump({'sitemap_categories':count,'status':'started'}),flush=True)
                async def worker(page):
                    nonlocal scheduled,processed
                    while True:
                        if args.max_seeds and scheduled>=args.max_seeds:
                            return
                        row=store.db.execute("SELECT * FROM tour_category_seeds WHERE in_current_sitemap=1 AND status='pending' AND next_after<=? ORDER BY rowid LIMIT 1",(time.time(),)).fetchone()
                        if not row:
                            if store.db.execute("SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 AND status IN ('pending','running')").fetchone()[0]:
                                await asyncio.sleep(1);continue
                            return
                        url=row['url'];scheduled+=1
                        store.db.execute("UPDATE tour_category_seeds SET status='running',attempts=attempts+1 WHERE url=?",(url,));store.db.commit()
                        status=None
                        try:
                            if not store.robots.can_fetch('*',url):
                                store.db.execute("UPDATE tour_category_seeds SET status='blocked',completion_reason='robots_exclusion',observed_at=? WHERE url=?",(utc(),url));store.db.commit()
                                processed+=1
                                continue
                            await pacer.wait()
                            response=await page.goto(url,wait_until='domcontentloaded',timeout=45000)
                            status=response.status if response else 0
                            if status in (404,410,403):
                                terminal='not_found' if status in (404,410) else 'blocked'
                                store.db.execute('UPDATE tour_category_seeds SET status=?,http_status=?,observed_at=?,completion_reason=?,error=NULL WHERE url=?',(terminal,status,utc(),'http_'+str(status),url));store.db.commit()
                            elif status==429 or status>=500:
                                if status==429:
                                    retry=response.headers.get('retry-after','60')
                                    pacer.next=max(pacer.next,time.monotonic()+max(60,int(retry) if retry.isdigit() else 60))
                                raise RuntimeError('HTTP '+str(status))
                            elif not 200<=status<300:
                                raise RuntimeError('Unexpected HTTP '+str(status))
                            elif urlsplit(page.url).hostname not in HOSTS:
                                raise RuntimeError('Category redirected outside the public site')
                            else:
                                initial,final,cards,actions,recorder=await expand(page,url,store,args.max_more)
                                snapshot=await page.evaluate(EXTRACT,{'url':page.url,'rendered':True})
                                store.save_page(url,page.url,status,snapshot,'rendered_category_expanded')
                                store.finish(url,'done',status)
                                save_items(store,url,cards)
                                evidence={'before':initial,'after':final,'mode':AVAILABILITY_MODE,
                                    'all_dom_cards_retained':True,'response_capture_errors':recorder.errors,
                                    'exclusions':'each origin expanded before and after native upcoming filter; enabled action plus native result, future published schedule, or flexible booking; sold-out and past fixed departures excluded',
                                    'source_filters':[c['attributes'].get('data-pkg-source') for c in cards]}
                                reason='all_origins_checked' if cards else 'explicit_empty_listing'
                                store.db.execute('''UPDATE tour_category_seeds SET status='complete',http_status=?,title=?,category_id=?,card_count=?,
                                  eligible_count=?,visible_count=?,click_count=?,completion_reason=?,evidence_json=?,observed_at=?,error=NULL,next_after=0 WHERE url=?''',
                                  (status,snapshot['title'],final['category_id'],len(cards),final['offered_cards'],
                                   final['offered_cards'],len(actions),reason,jsdump(evidence),utc(),url));store.db.commit()
                            processed+=1
                            if processed%10==0:
                                print(jsdump({'processed_this_run':processed,**summary(store)}),flush=True)
                        except asyncio.CancelledError:
                            store.db.execute("UPDATE tour_category_seeds SET status='pending',error='interrupted' WHERE url=?",(url,));store.db.commit();raise
                        except Exception as exc:  # noqa: BLE001 -- persist per-seed failure and retry state
                            retry=row['attempts']<2
                            store.db.execute('UPDATE tour_category_seeds SET status=?,http_status=?,error=?,next_after=?,observed_at=? WHERE url=?',
                                ('pending' if retry else 'failed',status,str(exc).splitlines()[0][:300],time.time()+30,utc(),url));store.db.commit()
                            print(jsdump({'seed':url,'error':str(exc).splitlines()[0][:180],'retry':retry}),flush=True)
                await asyncio.gather(*(worker(p) for p in pages))
                if not args.no_follow_items:
                    await follow_items(store,pages,pacer)
            finally:
                for page in pages:
                    with suppress(Exception):
                        await page.close()
                preserved=all(not p.is_closed() for p in initial_pages)
                store.meta('tour_category_operator_tabs_preserved',preserved)
                # Exiting Playwright detaches; the operator owns Chrome.
    finally:
        reconcile_offers(store)
        result=summary(store);store.meta('tour_category_crawl',result)
        path=store.path.parent/'tour-categories-report.json';path.write_text(jsdump(result));os.chmod(path,0o600)
        print(jsdump(result),flush=True);store.close()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,default=DEFAULT_DB)
    parser.add_argument('--cdp-url',default=DEFAULT_CDP_URL, type=validate_cdp_url)
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--transport',choices=('http','browser'),default='http')
    parser.add_argument('--max-requests',type=int,default=10000)
    parser.add_argument('--delay',type=float,default=0.8)
    parser.add_argument('--max-seeds',type=int,default=0,help='0 exhausts all sitemap tour categories; otherwise caps navigation attempts')
    parser.add_argument('--max-more',type=int,default=1000,help='Safety limit per category; hitting it records a failure, never completion')
    parser.add_argument('--refresh',action='store_true',help='Revisit completed categories from the current sitemap')
    parser.add_argument('--retry-failed',action='store_true',help='Retry failed categories without revisiting completed seeds')
    parser.add_argument('--no-follow-items',action='store_true',help='Skip downloading discovered detail links missing from the existing archive')
    args=parser.parse_args(argv)
    if not 1<=args.workers<=4 or args.delay<0.5 or args.max_seeds<0 or args.max_more<1 or args.max_requests<1:
        parser.error('Use 1–4 workers, delay >= 0.5 seconds, max-seeds >= 0, max-more >= 1 and max-requests >= 1')
    validate_cdp_url(args.cdp_url)
    asyncio.run(crawl(args))


if __name__=='__main__':
    main()
