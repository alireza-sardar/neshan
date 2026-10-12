"""Bounded origin ownership check in an isolated app through operator CDP.

Reads one public Tahagasht listing, then uses a synthetic catalog/test identity.
Never reads operator cookies, deployment secrets or user data; no service restart.
"""
import argparse
import asyncio
import json
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect
from neshan_transport import BrowserLane
from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed
from tests.test_offer_origin_filters import multi_origin
from travel_crawlers.catalog import TourCatalog


async def main(args):
    output = args.output
    output.mkdir(parents=True,exist_ok=True,mode=0o700)
    started, cpu = time.monotonic(), time.process_time()
    lane = BrowserLane(Path.home()/'.local/state/neshan-cdp','http://127.0.0.1:9339')
    errors, source_responses = [], []
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp('http://127.0.0.1:9339')
            operator = list(browser.contexts[0].pages)
            context = await browser.new_context(viewport={'width':390,'height':844})
            context.set_default_timeout(30000)
            try:
                page = await context.new_page()
                # Paths/status only: no headers, queries, bodies or operator state.
                def response(r):
                    parsed = urlsplit(r.url)
                    if parsed.hostname == 'www.tahagasht.com' and r.request.resource_type in {'document','xhr','fetch'}:
                        source_responses.append({'path':parsed.path,'status':r.status})
                page.on('response',response)
                await page.goto('https://www.tahagasht.com/tours/inboard-tours',wait_until='domcontentloaded',timeout=30000)
                await page.locator('#tour-list-container .tourPackageItem').first.wait_for()
                source = await page.evaluate("""()=>({origin_buttons:[...document.querySelectorAll('.js-source-city-btn')].map(e=>({code:e.dataset.code,title:e.dataset.title})),card_count:document.querySelectorAll('#tour-list-container .tourPackageItem').length,card_origins:[...new Set([...document.querySelectorAll('#tour-list-container .tourPackageItem')].map(e=>e.dataset.pkgSource))],online_origins:[...new Set([...document.querySelectorAll('#tour-list-container .online-book-btn')].map(e=>e.dataset.originCode))]})""")
                assert source['card_count'] > 0 and source['online_origins']
                button = page.locator('.js-source-city-btn[data-code=TBZ]')
                if await button.count():
                    await button.click()
                    await expect(button).to_have_class(__import__('re').compile('active'))
                    source['tabriz_visible_cards'] = await page.locator('#tour-list-container .tourPackageItem:visible').count()
                source['responses'] = source_responses
                (output/'source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2))
                await page.close()
                with tempfile.TemporaryDirectory() as tmp:
                    catalog = Path(tmp)/'catalog.sqlite3'
                    with TourCatalog(catalog) as db:
                        item = multi_origin()
                        db.save_bundle(item)
                    server = TestServer(create_app(token=TOKEN,state_dir=Path(tmp)/'jobs',catalog_db=catalog,secure_cookies=False))
                    await server.start_server()
                    try:
                        base = str(server.make_url('/')).rstrip('/')
                        await context.route('https://telegram.org/**',lambda route:route.abort())
                        assert (await context.request.post(base+'/api/session',data={'init_data':signed()})).status == 200
                        page = await context.new_page()
                        page.on('pageerror',lambda error:errors.append(str(error)))
                        await page.goto(base+'#tours',wait_until='networkidle')
                        await expect(page.locator('.tour-card')).to_have_count(1)
                        await page.locator('#tour-origin').select_option('تهران')
                        await page.locator('.tour-advanced').evaluate('e=>e.open=true')
                        await page.locator('#tour-currency').select_option('USD')
                        async with page.expect_response(lambda r:r.url.endswith('/api/tours/search')) as response:
                            await page.locator('#tour-submit').click()
                        result = await (await response.value).json()
                        row = result['results'][0]
                        assert row['origins'] == ['تهران'] and row['offer_count'] == 1
                        assert row['prices'][0]['components'] == {'USD':'100'}
                        assert row['exact_departure_dates'] == ['2099-01-01']
                        card = page.locator('.tour-card')
                        await expect(card).not_to_contain_text('تبریز')
                        await card.screenshot(path=str(output/'origin-card-390.png'))
                        await card.locator('button').click()
                        detail = page.locator('#tour-detail')
                        await expect(detail).to_contain_text('Tehran Hotel')
                        await expect(detail).not_to_contain_text('Tabriz Hotel')
                        await expect(detail).not_to_contain_text('تبریز')
                        for width in [390,1280]:
                            await page.set_viewport_size({'width':width,'height':844})
                            await page.screenshot(path=str(output/f'origin-detail-{width}.png'))
                            assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
                        await page.locator('#tour-close').click()
                        await page.set_viewport_size({'width':390,'height':844})
                        await page.locator('#tour-transport').select_option('bus')
                        await page.locator('#tour-nights').select_option('9')
                        async with page.expect_response(lambda r:r.url.endswith('/api/tours/search')) as response:
                            await page.locator('#tour-submit').click()
                        assert (await (await response.value).json())['total'] == 0
                        await expect(page.locator('#tour-empty')).to_be_visible()
                        await page.locator('#tour-origin').select_option('تبریز')
                        async with page.expect_response(lambda r:r.url.endswith('/api/tours/search')) as response:
                            await page.locator('#tour-submit').click()
                        result = await (await response.value).json()
                        assert result['results'][0]['prices'][0]['components'] == {'USD':'300'}
                        await expect(page.locator('.tour-card')).to_have_count(1)
                        await expect(page.locator('.tour-card')).to_contain_text('تبریز')
                        await expect(page.locator('.tour-card')).not_to_contain_text('تهران')
                        await page.locator('.tour-card').screenshot(path=str(output/'tabriz-card-390.png'))
                        assert not errors,errors
                    finally:
                        await server.close()
            finally:
                await context.close()
            assert all(not p.is_closed() for p in operator)
            metrics = {'passed':True,'widths':[390,1280],'source_navigation_count':1,
                       'source_document_xhr_responses':source_responses,'concurrency':1,
                       'synthetic_ui':True,'operator_tabs_preserved':True,'errors':errors,
                       'elapsed_seconds':round(time.monotonic()-started,3),'process_cpu_seconds':round(time.process_time()-cpu,3),
                       'process_vmhwm':next(line.strip() for line in Path('/proc/self/status').read_text().splitlines() if line.startswith('VmHWM')),
                       'memory_scope':'Python check process; excludes shared Chrome and Playwright driver'}
            (output/'ui.json').write_text(json.dumps(metrics,indent=2))
            print(json.dumps(metrics))
    finally:
        lane.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('var/health/offer-origin-filter'))
    asyncio.run(main(parser.parse_args()))
