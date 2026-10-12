"""Bounded offline congruence replay and optional known-profile CDP observation.

Uses only explicit diagnostic archives; never launches Chrome or accesses deployed
credentials. Rendering fixtures are historical diagnostics, not eligible offers.
"""
import argparse
import asyncio
import hashlib
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from travel_crawlers.agencies.hipersia.config import ORIGIN
from travel_crawlers.agencies.hipersia.extract import parse_detail
from travel_crawlers.agencies.hipersia.provider import HipersiaCrawler
from travel_crawlers.agencies.hipersia.store import Store
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.catalog_verify import verify_catalog
from travel_crawlers.core.browser import validate_cdp_url
from travel_crawlers.core.serialization import utc, write_private
from travel_crawlers.domain import CrawlBudget, TourFilters
from travel_crawlers.miniapp import BrowseFilters, MiniAppTours, current_bundle, exact_location_matches, public_data, published_prices
from travel_crawlers.normalization import text_key
from travel_crawlers.service import TourQueryService


def capture_digest(path):
    h = hashlib.sha256()
    with sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True) as db:
        count = 0
        for row in db.execute('SELECT * FROM snapshots ORDER BY id'):
            h.update(json.dumps(row, ensure_ascii=False, separators=(',', ':')).encode())
            count += 1
    return {'rows': count, 'sha256': h.hexdigest()}


def compare_source(bundle, dom):
    """Compare independent rendered values with persisted normalized output."""
    rows = [o for o in bundle.offers if o.extra_attributes.get('source_member_key')]
    result = {'title_matches_saved':text_key(dom['title']) == text_key(bundle.product.title),
              'detail_prices_match_saved':[text_key(r[-1]) for r in dom['price_rows']] ==
                                          [text_key(o.advertised_price_text) for o in rows],
              'hotel_names_match_saved':all(text_key(h.name) in text_key(' '.join(dom['hotels']))
                                            for h in bundle.hotels) if bundle.hotels else None}
    assert result['title_matches_saved'] and result['detail_prices_match_saved']
    assert result['hotel_names_match_saved'] is not False
    return result


async def offline(args):
    args.output.mkdir(parents=True, exist_ok=True, mode=0o700)
    copy = args.output / 'archive-copy.sqlite3'
    if copy.exists():
        raise ValueError('Use a new diagnostic output directory')
    with sqlite3.connect(args.archive.resolve().as_uri() + '?mode=ro', uri=True) as source, sqlite3.connect(copy) as target:
        source.backup(target)
    copy.chmod(0o600)
    before = capture_digest(copy)
    started, cpu = time.monotonic(), time.process_time()
    crawler = HipersiaCrawler(archive_db=copy)
    samples, bundles = [], []
    catalog_path = args.output / 'catalog.sqlite3'
    with patch('aiohttp.ClientSession', side_effect=AssertionError('Offline replay must not open HTTP')):
        with TourCatalog(catalog_path) as catalog:
            events = [e async for e in crawler.crawl(catalog, budget=CrawlBudget(max_tours=12))]
            for row in catalog.db.execute('SELECT id FROM products ORDER BY id LIMIT 20'):
                b = catalog.get_tour(row[0])
                bundles.append(b)
                parts = ('product','variants','departures','hotels','accommodation_options','transport_options','offers')
                compact = SimpleNamespace(**{key: getattr(b, key) for key in parts})
                compact.search_text = text_key(' '.join([b.product.title,b.product.summary or '',b.product.description or '',
                                                       *[h.name for h in b.hotels]]))
                browser = MiniAppTours(catalog_path)
                browser.records = [compact]
                actual = len(browser._matches(BrowseFilters()))
                # Report explicitly what a hypothetical eligibility gate bypass
                # exposes, while leaving normalized facts and production untouched.
                with patch('travel_crawlers.miniapp.current_bundle', return_value=True):
                    probes = {key: len(browser._matches(BrowseFilters(**value))) for key,value in {
                        'no_filters': {}, 'title_query': {'query': b.product.title},
                        'hotel_unknown': {'hotel_name':'UNPUBLISHED HOTEL'},
                        'price_IRR': {'currency':'IRR'}, 'price_USD': {'currency':'USD'}, 'price_EUR': {'currency':'EUR'},
                        'min_zero_toman': {'price_min':'0'}, 'max_toman': {'price_max':'1000000000'},
                    }.items()}
                    probes['sorts'] = {order: len(browser._matches(BrowseFilters(sort=order))) for order in
                                     ('title','newest','departure','price_asc','price_desc','stars')}
                service = TourQueryService(None)
                shared = {key: sum(service._offer_matches(o,b,TourFilters(**value)) for o in b.offers) for key,value in {
                    'nights_8': {'nights':8}, 'stars_4': {'hotel_stars_min':4}, 'meal_BB': {'meal_plan':'BB'},
                    'flight': {'transport_mode':'flight'}, 'exact_future': {'start_date':'2027-02-20'},
                }.items()}
                samples.append({'record_id': b.product.source_tour_id, 'tour_id': b.product.id, 'title':b.product.title,
                    'observed_at':b.product.observed_at, 'listing_checked_at':b.product.listing_checked_at,
                    'publication_listing':b.product.extra_attributes.get('publication_listing'),
                    'currently_offered':b.product.currently_offered, 'current_gate':current_bundle(b), 'actual_app_matches':actual,
                    'origins':[public_data(l) for l in b.product.origin_options],
                    'destinations':[public_data(l) for l in b.product.destination_stops],
                    'exact_self_location_matches':all(exact_location_matches(l,l.name) for l in b.product.destination_stops),
                    'duration':public_data(b.product.duration), 'comparable_prices':published_prices(b.offers),
                    'hotel_count':len(b.hotels), 'bound_hotel_offers':sum(o.accommodation_option_id is not None for o in b.offers),
                    'bound_transport_offers':sum(o.transport_option_id is not None for o in b.offers),
                    'specified_departure_offers':sum(o.departure_scope=='specified' for o in b.offers),
                    'shared_offer_filters':shared, 'TEST_ONLY_gate_bypass_probes':probes})
            catalog.export(args.output / 'normalized.jsonl')
            integrity = verify_catalog(catalog)
    with Store(copy, readonly=True) as store:
        archive_ok = store.verify()
    elapsed, process_cpu = time.monotonic()-started, time.process_time()-cpu
    peak = next(line.strip() for line in Path('/proc/self/status').read_text().splitlines() if line.startswith('VmHWM:'))
    report = {'observed_at':utc(), 'scope':'saved diagnostic archive; no new crawl; twelve saved tours expected',
              'normalizer':crawler.normalizer_version, 'events':events[-1].model_dump(mode='json'),
              'catalog_passed':integrity['passed'], 'archive_passed':archive_ok['passed'],
              'immutable_captures_before':before, 'immutable_captures_after':capture_digest(copy),
              'resource_measurement':{'elapsed_seconds':elapsed,'process_cpu_seconds':process_cpu,'peak_proc_status':peak,
                                    'http_requests':0,'http_clients':0,'normalization_concurrency':1,
                                    'scope':'offline replay and audit process only; Chrome and deployed service excluded'},
              'samples':samples}
    assert report['catalog_passed'] and report['archive_passed'] and before == report['immutable_captures_after']
    assert len(samples)==12 and events[-1].failed==0
    write_private(args.output/'offline.json',report)
    return report, bundles


async def live(args, bundles):
    from aiohttp.test_utils import TestServer
    from playwright.async_api import async_playwright
    from neshan_transport import BrowserLane, TransportError
    from telegram_app import create_app
    from tests.test_telegram_app import TOKEN, signed

    report = {'observed_at':utc(),'scope':'two public Hipersia details and isolated local Tours UI; saved historical rendering fixtures',
              'traffic':[],'source':[], 'limitations':['No deployed app, live quotes, full crawl or inventory certification']}
    try:
        lane = BrowserLane(Path.home()/'.local/state/neshan-cdp',args.cdp_url)
    except TransportError:
        report.update(pending='shared CDP lane occupied')
        write_private(args.output/'cdp.json',report)
        return report
    try:
        with tempfile.TemporaryDirectory() as temp:
            server = TestServer(create_app(token=TOKEN,state_dir=Path(temp)/'jobs',secure_cookies=False,
                                          catalog_db=args.output/'catalog.sqlite3'))
            await server.start_server()
            try:
                async with async_playwright() as pw:
                    browser = await pw.chromium.connect_over_cdp(args.cdp_url, timeout=15000)
                    context = browser.contexts[0]
                    originals = list(context.pages)
                    page = await context.new_page()
                    await page.set_viewport_size({'width':390,'height':844})
                    def response(res):
                        p = urlsplit(res.url)
                        if p.hostname in ('hipersia.com','www.hipersia.com') and res.request.resource_type in ('document','xhr','fetch'):
                            if len(report['traffic']) < 50:
                                report['traffic'].append({'path':p.path,'method':res.request.method,
                                    'status':res.status,'resource_type':res.request.resource_type})
                    page.on('response',response)
                    try:
                        for sid in ('90907','109102'):
                            await asyncio.sleep(.8)
                            await page.goto(ORIGIN+'/service/'+sid,wait_until='domcontentloaded',timeout=45000)
                            dom = await page.locator('#serviceContent').evaluate("""root=>({
                                title:root.querySelector('h1').innerText,
                                price_rows:[...root.querySelectorAll('tr.servicePriceRow')].map(r=>[...r.cells].map(c=>c.innerText.trim())),
                                hotels:[...root.querySelectorAll('li')].filter(e=>/شب اقامت در/.test(e.innerText)).map(e=>e.innerText),
                                conditions:[...root.querySelectorAll('section.mt-5 p')].map(e=>e.innerText).filter(t=>/محل حرکت|زمان حرکت|وسیله نقلیه|مدت:/.test(t))})""")
                            facts,_ = parse_detail(await page.content(),sid)
                            report['source'].append({'record_id':sid,'dom':dom,
                                'saved_normalized_comparison':compare_source(next(b for b in bundles if b.product.source_tour_id==sid),dom),
                                'parsed_price_rows':[[r['label'],r['price']] for r in facts['prices']],
                                'authored_groups':len(facts['relationships']['authored_groups']),
                                'parsed_hotel_members':sum(g['recognized_members'] for g in facts['relationships']['accommodation_groups'])})
                        base = str(server.make_url('/')).rstrip('/')
                        await page.route('https://telegram.org/**',lambda route:route.abort())
                        # Isolated test identity, never production secrets/account state.
                        login = await page.request.post(base+'/api/session',data={'init_data':signed()})
                        assert login.status==200
                        await page.goto(base+'/#tours',wait_until='networkidle')
                        await page.locator('#tour-empty').wait_for(state='visible')
                        await page.locator('.tour-advanced summary').click()
                        report['ui'] = await page.evaluate("""()=>({
                            filters:[...document.querySelectorAll('#tour-form input,#tour-form select')].map(e=>({id:e.id,type:e.type,label:e.closest('label')?.innerText||document.querySelector(`label[for="${e.id}"]`)?.innerText||'',options:e.tagName==='SELECT'?[...e.options].map(o=>({value:o.value,label:o.text})):[]})),
                            sorts:[...document.querySelector('#tour-sort').options].map(o=>({value:o.value,label:o.text})),
                            archive_controls:document.querySelectorAll('#tour-scope,#tour-expired,#tour-excluded').length,
                            overflow:document.documentElement.scrollWidth>innerWidth,
                            actual_public_card_count:document.querySelectorAll('.tour-card').length})""")
                        await page.screenshot(path=str(args.output/'ui-filters.png'),full_page=True)
                        chosen = [next(b for b in bundles if b.product.source_tour_id==sid) for sid in ('90907','109102')]
                        details, records = {}, []
                        for b in chosen:
                            details[b.product.id] = {key: public_data(getattr(b,key)) for key in
                                ('product','variants','departures','hotels','accommodation_options','transport_options','offers')}
                            details[b.product.id].update(matching_offer_ids=[],source_link={'url':b.product.canonical_url,'kind':'detail'},
                                live_quote={'supported':False,'reason':'hipersia_quote_unsupported'},requires_confirmation=True)
                            records.append({'id':b.product.id,'title':b.product.title,'duration':public_data(b.product.duration),
                                'origins':[l.name for l in b.product.origin_options],'destinations':[l.name for l in b.product.destination_stops],
                                'route_order_known':b.product.route_order_known,'prices':[], 'hotels':[{'name':h.name,'stars':h.star_rating} for h in b.hotels]})
                        async def fixtures(route):
                            path=unquote(urlsplit(route.request.url).path.rsplit('/',1)[-1])
                            if path=='meta':
                                data={'record_count':2,'origins':['فرودگاه امام خمینی'],'destinations':['پکن','شانگهای'],
                                      'nights':[8],'meal_plans':[],'transport_modes':['flight'],'current_only':True}
                            elif path=='search':
                                data={'total':2,'results':records}
                            else:
                                data=details[path]
                            await route.fulfill(json=data)
                        await page.route('**/api/tours/**',fixtures)
                        await page.reload(wait_until='networkidle')
                        await page.locator('.tour-card').first.wait_for()
                        report['historical_fixture_details'] = []
                        for b in chosen:
                            await page.locator(f'.tour-card[data-id="{b.product.id}"] button').click()
                            await page.locator('#tour-dialog').wait_for(state='visible')
                            text = await page.locator('#tour-detail').inner_text()
                            report['historical_fixture_details'].append({'record_id':b.product.source_tour_id,
                                'hotel_names_present':all(h.name in text for h in b.hotels),
                                'itinerary_description_present':bool(b.product.itinerary and b.product.itinerary[0].description in text),
                                'detail_text':text, 'scope':'historical public-data response fixture; not production eligibility'})
                            await page.screenshot(path=str(args.output/f'ui-detail-{b.product.source_tour_id}.png'))
                            await page.locator('#tour-close').click()
                        report['operator_tabs_preserved']=all(old in context.pages for old in originals)
                        assert report['operator_tabs_preserved'] and report['ui']['archive_controls']==0
                    finally:
                        report['operator_tabs_preserved']=all(old in context.pages for old in originals)
                        page.remove_listener('response',response)
                        await page.close()
            finally:
                await server.close()
    except Exception as exc:
        report['pending']='CDP/UI observation incomplete: '+type(exc).__name__
    finally:
        lane.close()
        write_private(args.output/'cdp.json',report)
    return report


async def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--cdp-url',type=validate_cdp_url,default='http://127.0.0.1:9339')
    parser.add_argument('--observe',action='store_true')
    args=parser.parse_args()
    report,bundles=await offline(args)
    print(json.dumps({'saved_records':len(report['samples']),'resources':report['resource_measurement'],
                      'immutable_captures':report['immutable_captures_after'],'passed':report['catalog_passed']}))
    if args.observe:
        observed=await live(args,bundles)
        print(json.dumps({'cdp_pending':observed.get('pending'),'source_pages':len(observed['source']),
                          'ui_checked':'ui' in observed,'operator_tabs_preserved':observed.get('operator_tabs_preserved')}))


if __name__=='__main__':
    asyncio.run(main())
