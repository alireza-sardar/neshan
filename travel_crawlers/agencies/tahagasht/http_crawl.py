"""Incremental public HTTP collection using observed native category filters."""

import asyncio
import gzip
import hashlib
import json
import time
import os
from datetime import date, datetime, timezone
import aiohttp
from urllib.parse import urlsplit

from travel_crawlers.core.serialization import jsdump, utc
from travel_crawlers.core.sitemap import parse_sitemap
from .availability import AVAILABILITY_MODE, availability_basis, offered_card, published_schedule
from .config import ORIGIN
from .html import category, snapshot
from .http import PublicHTTP, SourceError
from .scope import wire_url
from .store import Store


async def seed(store, client, *, categories=False, refresh=False):
    from .tours import category_url
    robots = await client.get('/robots.txt')
    if robots['status'] != 200:
        raise SourceError('robots_unavailable')
    store.meta('robots',robots['body']);store.robots.parse(robots['body'].splitlines())
    pending, seen, count = [ORIGIN+'/sitemap.xml'], set(), 0
    # Stage discovery so a failed sitemap cannot erase existing current membership.
    if categories:
        store.db.execute('CREATE TEMP TABLE IF NOT EXISTS discovered_categories(url TEXT PRIMARY KEY,source TEXT)')
        store.db.execute('DELETE FROM discovered_categories')
    while pending:
        url = pending.pop()
        if url in seen: continue
        if len(seen) >= 500 or len(pending) >= 500:
            raise SourceError('sitemap_budget_exhausted')
        seen.add(url)
        data = await client.get(url)
        if data['status'] != 200: raise SourceError('sitemap_unavailable')
        store.db.execute('INSERT OR REPLACE INTO assets VALUES(?,?,?,?,?,?)',
            (url,data['status'],data['type'],hashlib.sha256(data['body'].encode()).hexdigest(),gzip.compress(data['body'].encode()),utc()))
        index, urls = parse_sitemap(data['body'])
        if index:
            pending.extend(u for u in urls if urlsplit(u).hostname in {'www.tahagasht.com','tahagasht.com'})
        else:
            for u in urls:
                if categories:
                    target = category_url(u)
                    if target:
                        store.db.execute('INSERT OR IGNORE INTO discovered_categories VALUES(?,?)',(target,url));count+=1
                else:
                    store.enqueue(u,'sitemap');count+=1
        store.db.commit()
    if categories:
        if not count: raise SourceError('empty_category_sitemap')
        with store.db:
            store.db.execute('UPDATE tour_category_seeds SET in_current_sitemap=0')
            for row in store.db.execute('SELECT * FROM discovered_categories'):
                store.db.execute('''INSERT INTO tour_category_seeds(url,source_sitemap,seeded_at) VALUES(?,?,?)
                    ON CONFLICT(url) DO UPDATE SET in_current_sitemap=1,source_sitemap=excluded.source_sitemap,seeded_at=excluded.seeded_at''',(row[0],row[1],utc()))
                store.enqueue(row[0],'tour_category_sitemap')
            if refresh:
                store.db.execute("UPDATE tour_category_seeds SET status='pending',attempts=0,next_after=0,error=NULL WHERE in_current_sitemap=1")
    else:
        for url in (ORIGIN,ORIGIN+'/weblog',ORIGIN+'/flight',ORIGIN+'/hotel/booking',ORIGIN+'/contact',ORIGIN+'/visas/item/schengen-visa'):
            store.enqueue(url,'seed')
    store.db.commit();store.meta('seeded_at',utc())
    return count


async def category_cards(client, body, url, max_more):
    from .tours import fingerprint
    _, initial, state = category(body,url)
    if state['explicit_empty'] and not initial:
        return [], {'before':state,'after':{'offered_cards':0},'mode':AVAILABILITY_MODE,'transport':'http','native_filter_checked':True}, []
    if not state['category_id'] or not state['origins'] or len(state['origins']) > 32:
        raise SourceError('category_filter_drift')
    merged, actions = {}, []
    for origin in state['origins']:
        for phase in ['baseline','upcoming']:
            if len(actions) >= max_more:
                raise SourceError('category_filter_budget')
            params = {'categoryId':state['category_id'],'name':'','price_min':'','price_max':'',
                      'sort_by':'newest','selected_source_text':origin['source_text']}
            if phase == 'upcoming': params['upcomingTours']='on'
            response = await client.request('POST','/inc/blocks/tours2_filter_handler.php',data=params)
            if response['status'] != 200: raise SourceError('category_filter_http')
            _, found, result = category(response['body'],url,fragment=True)
            actions.append({'origin':origin,'phase':phase,'request':params,'status':200,'count':len(found),
                            'explicit_empty':result['explicit_empty'],'observed_at':utc(),
                            'sha256':hashlib.sha256(response['body'].encode()).hexdigest()})
            for card in found:
                source = card['attributes'].get('data-pkg-source','')
                # Native responses may still contain DOM cards hidden for other origins.
                card['visible'] = not source or source == origin['source_text']
                card['upcoming_filter_applied'] = phase == 'upcoming'
                card['availability_basis'] = availability_basis(card)
                card['offered_now'] = bool(card['availability_basis'])
                card['observed_origins'] = [origin['code']] if card['offered_now'] else []
                key = (fingerprint(card)[0],card.get('package_id') or card['ordinal'])
                previous = merged.get(key)
                if previous:
                    if previous['offered_now'] and not card['offered_now']:
                        schedule,dates=published_schedule(card)
                        explicitly_closed = card['visible'] and (not offered_card(card) or
                            schedule=='fixed' and dates and all(date.fromisoformat(d.iso_date)<datetime.now(timezone.utc).date() for d in dates))
                        if not explicitly_closed: continue
                    card['observed_origins'] = sorted(set(previous['observed_origins']+card['observed_origins']))
                merged[key] = card
    values = list(merged.values())
    for card in values:
        card.update(excluded=not card['offered_now'],native_filter_checked=True)
    evidence = {'before':state,'after':{'offered_cards':sum(c['offered_now'] for c in values),
                'origin_options_checked':state['origins'],'unique_cards':len(values)}, 'mode':AVAILABILITY_MODE,
                'transport':'http','all_dom_cards_retained':True,'native_filter_checked':True,
                'source_filters':[c['attributes'].get('data-pkg-source') for c in values],
                'exclusions':'exact origins; complete native baseline/upcoming bodies; independent availability and sold-out/past override'}
    return values,evidence,actions


def save_html(store, response, url):
    if not 200 <= response['status'] < 300 or 'html' not in response['type']:
        return False
    data = snapshot(response['body'],response['url'])
    if not data['title'] or not data['contentText']:
        raise SourceError('page_markup_drift')
    store.save_page(url,response['url'],response['status'],data,'anonymous_http_parser')
    store.finish(url,'done',response['status'])
    return True


async def run(args, *, categories=False):
    from .tours import SCHEMA, reconcile_offers, save_items, summary
    store = Store(args.db)
    store.db.executescript(SCHEMA)
    table = 'tour_category_seeds' if categories else 'frontier'
    store.db.execute(f"UPDATE {table} SET status='pending' WHERE status='running'")
    if getattr(args,'retry_failed',False):
        store.db.execute(f"UPDATE {table} SET status='pending',attempts=0,next_after=0,error=NULL WHERE status='failed'")
    store.db.commit()
    scheduled = 0
    cap = getattr(args,'max_seeds',0) if categories else getattr(args,'max_pages',0)
    try:
        async with PublicHTTP(workers=min(args.workers,2),delay=max(args.delay,.8),max_requests=getattr(args,'max_requests',10000)) as client:
            try:
                await seed(store,client,categories=categories,refresh=getattr(args,'refresh',False))
                async def worker():
                    nonlocal scheduled
                    while not cap or scheduled < cap:
                        scope = 'in_current_sitemap=1 AND ' if categories else ''
                        row = store.db.execute(f"SELECT * FROM {table} WHERE {scope}status='pending' AND next_after<=? ORDER BY rowid LIMIT 1",(time.time(),)).fetchone()
                        if not row: return
                        url = row['url']; scheduled += 1
                        store.db.execute(f"UPDATE {table} SET status='running',attempts=attempts+1 WHERE url=?",(url,));store.db.commit()
                        try:
                            if not store.robots.can_fetch('*',url): raise SourceError('robots_exclusion')
                            response = await client.get(wire_url(url))
                            status = response['status']
                            if status in {404,410,403}:
                                terminal = 'not_found' if status in {404,410} else 'blocked'
                                store.db.execute(f'UPDATE {table} SET status=?,http_status=? WHERE url=?',(terminal,status,url));store.db.commit();continue
                            if status != 200: raise SourceError('upstream_http_'+str(status))
                            if categories:
                                found,evidence,actions = await category_cards(client,response['body'],url,getattr(args,'max_more',1000))
                                # Validate every native view before replacing memberships.
                                data = snapshot(response['body'],response['url'])
                                store.save_page(url,response['url'],status,data,'anonymous_http_category')
                                with store.db:
                                    save_items(store,url,found)
                                    store.db.execute('DELETE FROM tour_category_expansions WHERE seed_url=?',(url,))
                                    store.db.execute('DELETE FROM tour_category_responses WHERE seed_url=?',(url,))
                                    for i,a in enumerate(actions):
                                        store.db.execute('INSERT INTO tour_category_expansions VALUES(?,?,?,?,?,?,?)',(url,i,a['observed_at'],a['phase'],jsdump(a['origin']),jsdump({'count':a['count']}),jsdump([a])))
                                    store.db.execute("UPDATE tour_category_seeds SET status='complete',http_status=200,title=?,category_id=?,card_count=?,eligible_count=?,visible_count=?,click_count=?,completion_reason=?,evidence_json=?,observed_at=?,error=NULL,next_after=0 WHERE url=?",
                                        (data['title'],evidence['before']['category_id'],len(found),evidence['after']['offered_cards'],evidence['after']['offered_cards'],len(actions),'all_origins_checked' if found else 'explicit_empty_listing',jsdump(evidence),utc(),url))
                            elif not save_html(store,response,url):
                                store.finish(url,'skipped',status,'not_public_html')
                        except asyncio.CancelledError:
                            store.db.execute(f"UPDATE {table} SET status='pending',error='interrupted' WHERE url=?",(url,));store.db.commit();raise
                        except (SourceError,ValueError,TimeoutError,OSError,aiohttp.ClientError) as exc:
                            reason = str(exc) if isinstance(exc,SourceError) else type(exc).__name__
                            retry = row['attempts'] < 2 and reason not in {'category_markup_drift','category_filter_drift','robots_exclusion'}
                            retry = retry or reason == 'request_budget_exhausted'
                            store.db.execute(f'UPDATE {table} SET status=?,error=?,next_after=? WHERE url=?',('pending' if retry else 'failed',reason,0 if reason == 'request_budget_exhausted' else time.time()+30,url));store.db.commit()
                            store.event('http_extract_error',url,{'reason':reason})
                            if reason == 'request_budget_exhausted': return
                await asyncio.gather(*(worker() for _ in range(min(args.workers,2))))
                if categories and not getattr(args,'no_follow_items',False):
                    # SQLite cursor streams targets; never enqueue an entire archive in memory.
                    rows = store.db.execute('''SELECT DISTINCT c.item_url FROM tour_listing_catalog c JOIN tour_category_items i ON i.item_key=c.item_key
                        JOIN tour_category_seeds s ON s.url=i.seed_url LEFT JOIN pages p ON p.url=c.item_url
                        WHERE s.in_current_sitemap=1 AND s.status='complete' AND c.item_url IS NOT NULL AND p.url IS NULL''')
                    for row in rows:
                        if not store.robots.can_fetch('*',row[0]): continue
                        try:
                            response=await client.get(row[0])
                            if not save_html(store,response,row[0]): store.finish(row[0],'not_found' if response['status'] in {404,410} else 'failed',response['status'])
                        except (SourceError,ValueError,TimeoutError,OSError,aiohttp.ClientError) as exc:
                            store.finish(row[0],'pending',error=type(exc).__name__)
                            if isinstance(exc,SourceError) and str(exc)=='request_budget_exhausted': break
            finally:
                store.meta('http_collection_metrics',client.metrics())
    finally:
        if categories: reconcile_offers(store)
        result = summary(store) if categories else store.report()
        if categories:
            row=store.db.execute("SELECT value FROM meta WHERE key='http_collection_metrics'").fetchone()
            result['http_metrics']=json.loads(row[0]) if row else None
        store.meta('tour_category_crawl' if categories else 'http_crawl',result)
        output=store.path.parent/('tour-categories-report.json' if categories else 'crawl-report.json')
        output.write_text(jsdump(result));os.chmod(output,0o600)
        print(jsdump(result),flush=True)
        store.close()
