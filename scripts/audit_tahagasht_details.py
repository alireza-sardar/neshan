"""Read-only, resumable detail audit over the existing operator CDP session."""
import argparse
import asyncio
import json
import resource
import sqlite3
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

from neshan_transport import BrowserLane
from travel_crawlers.catalog import DEFAULT_CATALOG
from travel_crawlers.agencies.tahagasht.config import DEFAULT_DB, ORIGIN
from travel_crawlers.agencies.tahagasht.entities import EXTRACT
from travel_crawlers.core.robots import PublicRobots
from travel_crawlers.core.sitemap import parse_sitemap
from travel_crawlers.core.serialization import utc
from travel_crawlers.core.browser import validate_cdp_url


def individual(url):
    p = urlsplit(url)
    return p.scheme == 'https' and p.netloc == 'www.tahagasht.com' and p.path.startswith('/tours/item/') and not p.query and not p.fragment


def readonly(path):
    return sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)


DOM = r'''()=>{
 const root=document.querySelector('.tours-item-page,#tourCaptureRoot');
 const all=(s,e=root)=>e?[...e.querySelectorAll(s)]:[];
 const text=e=>(e?.textContent||'').replace(/\s+/g,' ').trim();
 return {root:!!root,title:text(document.querySelector('h1')),
 info:all('.tourInfoCon').map(e=>({label:text(e.querySelector('.tourInfoSub')),value:text(e.querySelector('.tourInfoTitle'))})),
 price_rows:all('.priceItem').map(e=>({label:text(e.querySelector('.priceItemTop,small')),text:text(e),hotel:e.closest('[data-hotel-name]')?.getAttribute('data-hotel-name')||null})),
 hotels:all('.pi-content,.hotelPrice .card[data-hotel-name]').map(e=>({name:text(e.querySelector('.pich-title,h6'))||e.getAttribute('data-hotel-name'),attributes:{...e.dataset}})),
 tables:all('table').map(e=>text(e)),
 flights:all('.tourFlightDetailsContent .tab-pane').map(e=>({id:e.id,text:text(e)})),
 services:all('.tourServiceTitle').map(text),
 controls:all('.online-book-btn,#tourSearchModal input[id*=angCal],#search_flight_hotel_form button',document).map(e=>({tag:e.tagName,id:e.id,cls:e.className,text:text(e).slice(0,200),data:Object.fromEntries(Object.entries(e.dataset).filter(([k])=>/origin|dest|tour|airline|tag|date/i.test(k)))})),
 forms:all('#search_flight_hotel_form,#search_group_tour_form',document).map(e=>({id:e.id,action:e.getAttribute('action')})),
 scripts:[...document.scripts].map(e=>e.src).filter(s=>s.startsWith(location.origin)).map(s=>new URL(s).pathname),
 links:all('a[href]').map(e=>e.href).filter(s=>s.includes('/tours/item/')),
 };}'''


async def run(args):
    args.out.mkdir(parents=True, exist_ok=True, mode=0o700)
    observations = args.out / 'pages.jsonl'
    done = {}
    if observations.exists():
        for line in observations.read_text().splitlines():
            row = json.loads(line)
            if row.get('status') not in (None, 429, 500, 502, 503, 504):
                done[row['url']] = row
    archive, catalog = readonly(DEFAULT_DB), readonly(DEFAULT_CATALOG)
    urls = {r[0] for r in archive.execute("SELECT url FROM pages WHERE url LIKE '%/tours/item/%'") if individual(r[0])}
    catalog_urls = {r[0] for r in catalog.execute("SELECT canonical_url FROM products WHERE agency_id='tahagasht'") if individual(r[0])}
    urls |= catalog_urls
    if (args.out / 'inventory.json').exists():
        urls.update(u for u in json.loads((args.out / 'inventory.json').read_text())['urls'] if individual(u))
    lane = BrowserLane(Path.home() / '.local/state/neshan-cdp', args.cdp_url)
    started = time.monotonic()
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(args.cdp_url)
            context = browser.contexts[0]
            operator_tabs = list(context.pages)
            page = await context.new_page()
            try:
                robots_response = await context.request.get(ORIGIN + '/robots.txt')
                if robots_response.status != 200:
                    raise RuntimeError('robots unavailable')
                robots = PublicRobots()
                robots.parse((await robots_response.text()).splitlines())
                await robots_response.dispose()
                pending, seen, sitemap_urls = [ORIGIN + '/sitemap.xml'], set(), set()
                while pending:
                    url = pending.pop()
                    if url in seen:
                        continue
                    seen.add(url)
                    if not robots.can_fetch('*', url):
                        raise RuntimeError('sitemap blocked')
                    response = await context.request.get(url, timeout=30000)
                    if response.status != 200:
                        raise RuntimeError('sitemap unavailable')
                    index, found = parse_sitemap(await response.text())
                    await response.dispose()
                    if index:
                        pending.extend(s for s in found if urlsplit(s).netloc == urlsplit(ORIGIN).netloc)
                    else:
                        sitemap_urls.update(s for s in found if individual(s))
                    await asyncio.sleep(args.pause)
                urls |= sitemap_urls
                inventory = {'observed_at': utc(), 'catalog': len(catalog_urls), 'sitemap': len(sitemap_urls), 'urls': sorted(urls)}
                (args.out / 'inventory.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2))
                print(json.dumps({'inventory': len(urls), 'sitemap': len(sitemap_urls), 'already_done': len(done)}), flush=True)
                queue = sorted(urls - done.keys())
                with observations.open('a') as output:
                    while queue:
                        url = queue.pop(0)
                        row = {'url': url, 'observed_at': utc(), 'in_sitemap': url in sitemap_urls}
                        if not robots.can_fetch('*', url):
                            row.update(status='robots_blocked')
                        else:
                            try:
                                response = await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                                row['status'] = response.status if response else None
                                row['final_path'] = urlsplit(page.url).path
                                await page.wait_for_timeout(350)
                                row['dom'] = await page.evaluate(DOM)
                                html = await page.evaluate("()=>document.documentElement.outerHTML")
                                tour = (await page.evaluate(EXTRACT, {'html': html, 'url': url, 'jsonld': []}))['tour']
                                del html
                                row['parsed'] = tour
                                old = archive.execute('SELECT title,itinerary,info_json,inclusions_json,conditions FROM tour_details WHERE page_url=?', (url,)).fetchone()
                                row['saved_counts'] = {table: archive.execute(f'SELECT count(*) FROM {table} WHERE page_url=?', (url,)).fetchone()[0] for table in ('tour_prices', 'tour_hotels', 'tour_flight_segments')}
                                if old and tour:
                                    row['saved_changed'] = [name for name, previous, current in zip(('title','itinerary','info','inclusions','conditions'), (old[0],old[1],json.loads(old[2]),json.loads(old[3]),old[4]), (tour['title'],tour['itinerary'],tour['info'],tour['inclusions'],tour['conditions'])) if previous != current]
                                    previous_prices = [(label,json.loads(components),text) for label,components,text in archive.execute('SELECT traveler_room_label,components_json,original_text FROM tour_prices WHERE page_url=? ORDER BY ordinal',(url,))]
                                    current_prices = [(x['label'],x['components'],x['text']) for x in tour['prices']]
                                    # Saved components add decimal/unit fields; compare source fields only.
                                    comparable = [(label,[{k:v for k,v in c.items() if k not in ('amount_decimal','currency_or_unit')} for c in cs],text) for label,cs,text in previous_prices]
                                    row['saved_price_changed'] = comparable != current_prices
                                for link in row['dom'].pop('links'):
                                    if individual(link) and link not in urls:
                                        urls.add(link)
                                        if link not in done:
                                            queue.append(link)
                                inventory['urls'] = sorted(urls)
                                (args.out / 'inventory.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2))
                            except Exception as exc:
                                row['error'] = type(exc).__name__
                        output.write(json.dumps(row, ensure_ascii=False) + '\n')
                        output.flush()
                        done[url] = row
                        if len(done) % 10 == 0 or not queue:
                            print(json.dumps({'visited': len(done), 'remaining': len(queue), 'last_status': row.get('status'), 'python_max_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), flush=True)
                        await asyncio.sleep(args.pause)
                inventory['urls'] = sorted(urls)
                (args.out / 'inventory.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2))
            finally:
                await page.close()
                preserved = all(not p.is_closed() for p in operator_tabs)
                (args.out / 'run.json').write_text(json.dumps({'observed_at':utc(),'operator_tabs_preserved':preserved,'seconds':round(time.monotonic()-started,2),'python_max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'statuses':dict(Counter(str(r.get('status')) for r in done.values()))},indent=2))
    finally:
        lane.close()
        archive.close()
        catalog.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cdp-url', default='http://127.0.0.1:9339', type=validate_cdp_url)
    parser.add_argument('--out', type=Path, default=Path('var/health/tahagasht-all-details'))
    parser.add_argument('--pause', type=float, default=2)
    asyncio.run(run(parser.parse_args()))
