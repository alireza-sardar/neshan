"""Local quote rendering check through operator CDP; fixtures or a public quote replay.

Uses only the synthetic test signing identity, never deployment credentials.
No live upstream request, deployed service restart or production API call occurs.
"""
import argparse
import asyncio
import copy
import json
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect
from neshan_transport import BrowserLane
from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed
from tests.test_telegram_tours import tour
from tests.test_tahagasht_quotes import CONFIG, inventory, rooms, request
from travel_crawlers.agencies.tahagasht.quotes import LiveQuotes
from travel_crawlers.catalog import TourCatalog


def plain(value):
    return value.translate(dict.fromkeys(map(ord, '\u2066\u2067\u2068\u2069')))


async def open_quote(context, base, start, end, errors):
    await context.route('https://telegram.org/**', lambda route: route.abort())
    assert (await context.request.post(base + '/api/session', data={'init_data': signed()})).status == 200
    page = await context.new_page()
    page.on('pageerror', lambda error: errors.append(str(error)))
    await page.goto(base + '#tours', wait_until='networkidle')
    await page.locator('.tour-card button').first.click()
    form = page.locator('.tour-quote-form')
    await form.wait_for()
    await form.locator('input[type=date]').nth(0).fill(start)
    await form.locator('input[type=date]').nth(1).fill(end)
    async with page.expect_response(lambda response: response.url.endswith('/quote')) as response:
        await form.locator('button[type=submit]').click()
    await expect(page.locator('#tour-detail')).to_contain_text('جمع نمایش')
    return page, form, await (await response.value).json()


def rendering_case(result):
    """Synthetic edge case; keep monetary values and distinct offers unchanged."""
    result = copy.deepcopy(result)
    result['quote']['expires_at'] = '2026-10-14T21:00:00Z'
    result['quote']['offers'] = result['quote']['offers'][:2]
    if len(result['quote']['offers']) == 1:
        second = copy.deepcopy(result['quote']['offers'][0])
        second['id'] += '-another-offer'
        result['quote']['offers'].append(second)
    flight = copy.deepcopy(result['flights'][0])
    flight['segments'][0].update(departure='2026-10-14T18:00:00', arrival='2026-10-14T20:25:00', flight_number='IR123')
    flight['segments'][1].update(departure='2026-10-17T00:00:00+03:00', arrival=None)
    # A segment with only partial facts must not print missing values or invalid ISO.
    flight['segments'].append({'direction':'inbound', 'origin':{'code':'IST'}, 'destination':{},
                               'departure':'2026-02-30T18:00:00', 'arrival':'undefined'})
    result['flights'] = [flight]
    for offer in result['quote']['offers']:
        live = offer['live_details']
        live['rooms'] = [{'name':'Room STANDARD (2 Beds)', 'meal_plan':'RO'},
                         {'name':'Room STANDARD (2 Beds)', 'meal_plan':'RO'}, {},
                         {'name':'Room STANDARD (2 Beds)', 'meal_plan':'BB'},
                         {'name':'undefined', 'meal_plan':'null'}]
        live['flight'] = flight
        live['rooms_count'] = 3
    return result


async def assert_rendering(page):
    choices = page.locator('.tour-choice:has(.tour-quote-flight)')
    assert await choices.count() == 2  # Never merge separate offers.
    first = choices.first
    assert await first.locator('ol').count() == 0
    assert await first.locator('.tour-quote-room-list li').count() == 2
    text = plain(await first.inner_text())
    assert '۲ اتاق' in text and '۳' in text
    assert '۲۲ مهر ۱۴۰۵، ساعت ۱۸:۰۰' in text and '۲۲ مهر ۱۴۰۵، ساعت ۲۰:۲۵' in text
    assert '۲۵ مهر ۱۴۰۵، ساعت ۰۰:۰۰ (UTC+۰۳:۰۰)' in text
    assert all(value not in text for value in ['undefined', 'null', '2026-', ' ·  · ', 'Invalid Date'])
    assert await first.locator('bdi').count() > 10
    options = await page.locator('.tour-quote-choices select').nth(1).locator('option').all_text_contents()
    assert len(options) == 1 and '\u2067' in options[0] and '\u2066' in options[0]
    option = plain(options[0])
    assert '۱۸:۰۰' in option and '۲۰:۲۵' in option and 'IR۱۲۳' in option
    assert all(value not in option for value in ['2026-', 'undefined', 'null', ' ·  · '])
    panel = plain(await page.locator('#tour-detail').inner_text())
    assert '۲۳ مهر ۱۴۰۵، ساعت ۰۰:۳۰ (تهران)' in panel
    assert 'منطقهٔ زمانی این موارد در منبع مشخص نشده' in panel
    css = await first.locator('.tour-quote-room-list').evaluate("e=>{const s=getComputedStyle(e);return [s.direction,s.listStyleType,s.paddingInlineStart,s.paddingInlineEnd]}")
    assert css == ['rtl', 'disc', '20px', '0px'], css
    # Both complete routes fit together and flow right (origin) to left (destination).
    route = first.locator('.tour-quote-route').first
    positions = await route.locator('.tour-quote-airport').evaluate_all('es=>es.map(e=>({x:e.getBoundingClientRect().x,y:e.getBoundingClientRect().y}))')
    assert positions[0]['x'] > positions[1]['x'] and abs(positions[0]['y'] - positions[1]['y']) < 2, positions
    return {'card':text, 'option':option}


async def main(args):
    output = args.output
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    replay = json.loads(args.replay.read_text()) if args.replay else None
    started, cpu = time.monotonic(), time.process_time()
    lane = BrowserLane(Path.home() / '.local/state/neshan-cdp', 'http://127.0.0.1:9339')
    errors, queries = [], []

    class Client:
        async def post_json(self, path, body):
            if path.endswith('hotelrooms'):
                return rooms()
            queries.append(body)
            return inventory(request())

    class ReplayQuotes(LiveQuotes):
        async def quote(self, query):
            return copy.deepcopy(replay)

    try:
        with tempfile.TemporaryDirectory() as tmp, patch('travel_crawlers.agencies.tahagasht.quotes.configurations', return_value=[CONFIG]):
            catalog = Path(tmp) / 'catalog.sqlite3'
            with TourCatalog(catalog) as db:
                db.save_bundle(tour('quote'))
            engine = ReplayQuotes(persist=False) if replay else LiveQuotes(Path(tmp) / 'archive.db', client=Client(), persist=False)
            server = TestServer(create_app(token=TOKEN, state_dir=Path(tmp) / 'jobs', catalog_db=catalog,
                                          secure_cookies=False, tour_quote_service=engine))
            await server.start_server()
            try:
                async with async_playwright() as pw:
                    browser = await pw.chromium.connect_over_cdp('http://127.0.0.1:9339')
                    operator = list(browser.contexts[0].pages)
                    base = str(server.make_url('/')).rstrip('/')
                    context = await browser.new_context(viewport={'width':390, 'height':844}, timezone_id='Atlantic/Reykjavik')
                    try:
                        start = replay['quote']['request']['start_date'] if replay else (date.today() + timedelta(days=2)).isoformat()
                        end = replay['quote']['request']['end_date'] if replay else (date.today() + timedelta(days=5)).isoformat()
                        page, form, result = await open_quote(context, base, start, end, errors)
                        assert 'همهٔ مسافران' in await page.locator('#tour-detail').inner_text()
                        assert 'PRIVATE' not in await page.content()
                        if not replay:
                            assert 'Taxim Hill Hotel' in await page.locator('#tour-detail').inner_text()
                            assert queries[0]['hotelAvailRQ']['roomStayCandidates'] == [{'adults':2}]
                        # Retain unchanged result/selection/money semantics for the before/after sample.
                        for width in [390, 1280]:
                            await page.set_viewport_size({'width':width, 'height':844})
                            choice = page.locator('.tour-choice:has(.tour-quote-flight)').first
                            await choice.scroll_into_view_if_needed()
                            await page.screenshot(path=str(output / f'after-{width}.png'))
                            await choice.locator('.tour-quote-flight').first.scroll_into_view_if_needed()
                            await page.screenshot(path=str(output / f'after-{width}-flights.png'))
                            assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                        (output / 'after-dom.json').write_text(json.dumps(await page.locator('.tour-choice:has(.tour-quote-flight)').first.evaluate('e=>({text:e.innerText,html:e.outerHTML})'), ensure_ascii=False, indent=2))
                        if not replay:
                            await form.locator('.quote-ages').fill('۷')
                            await form.locator('button[type=submit]').click()
                            await expect(form.locator('button[type=submit]')).to_be_enabled()
                            assert queries[-1]['hotelAvailRQ']['roomStayCandidates'][0]['childAges'] == [7]
                        case = rendering_case(result)
                    finally:
                        await context.close()
                    comparisons = []
                    for zone in ['America/Los_Angeles', 'Pacific/Kiritimati']:
                        context = await browser.new_context(viewport={'width':390, 'height':844}, timezone_id=zone)
                        try:
                            await context.route('**/api/tours/*/quote', lambda route: route.fulfill(json=case))
                            page, _, _ = await open_quote(context, base, '2026-10-14', '2026-10-17', errors)
                            for width in [320, 390, 1280]:
                                await page.set_viewport_size({'width':width, 'height':844})
                                checked = await assert_rendering(page)
                                assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                            comparisons.append(checked)
                            if zone == 'America/Los_Angeles':
                                await page.set_viewport_size({'width':390, 'height':844})
                                await page.locator('.tour-quote-room-list').first.scroll_into_view_if_needed()
                                await page.screenshot(path=str(output / 'synthetic-repeated-rooms-390.png'))
                        finally:
                            await context.close()
                    assert comparisons[0] == comparisons[1]
                    assert not errors, errors
                    assert all(not page.is_closed() for page in operator)
                    metrics = {'passed':True, 'widths':[320,390,1280], 'replay':bool(replay), 'source_network_requests':0,
                               'operator_tabs_preserved':True, 'errors':errors, 'browser_zones':['Atlantic/Reykjavik','America/Los_Angeles','Pacific/Kiritimati'],
                               'elapsed_seconds':round(time.monotonic()-started,3), 'process_cpu_seconds':round(time.process_time()-cpu,3),
                               'process_vmhwm':next(line.strip() for line in Path('/proc/self/status').read_text().splitlines() if line.startswith('VmHWM')),
                               'memory_scope':'Python check process; excludes shared Chrome and Playwright driver'}
                    (output / 'ui.json').write_text(json.dumps(metrics, indent=2))
                    print(json.dumps(metrics))
            finally:
                await server.close()
    finally:
        lane.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path, help='Sanitized public provider quote result; no upstream calls')
    parser.add_argument('--output', type=Path, default=Path('var/health/quote-readability'))
    asyncio.run(main(parser.parse_args()))
