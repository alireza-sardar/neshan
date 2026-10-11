"""Mixed-text safety and explainable hotel rates using saved compact projections."""

import asyncio
import copy
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect
from check_telegram_tour_date_duration_ui import ROOT, saved_detail
from telegram_app import create_app
from tests.test_telegram_app import TOKEN, signed

TEXT = 'هتل PINE BAY HOLIDAY RESORT (BB) برای 2 نفر؛ اتاق Standard Room 2 Adults، نرخ USD 100 و 200 EUR؛ تاریخ 1405/07/22 و نرخ 69,090,000 تومان، کودک 4/990/000 تومان. پیش‌پرداخت 50٪، تغییر -25؛ https://example.test/hotel/2 و info@example.test <img src=x onerror=alert(1)>'


async def main():
    real = saved_detail()
    mixed = copy.deepcopy(real)
    mixed['hotels'][0]['description'] = TEXT
    mixed['product']['services'] = [{'description': TEXT, 'inclusion_status': 'included'}]
    mixed['product']['itinerary'] = [{'day_number': 1, 'title': 'روز اول', 'description': TEXT, 'activities': []}]
    next(o for o in mixed['offers'] if o.get('accommodation_option_id'))['price_lines'][0]['charge_basis'] = 'per_room'
    details = {'saved': real, 'mixed': mixed}
    cards = [{'id': key, 'title': 'تور کوش آداسی' if key == 'saved' else 'آزمون متن و نرخ',
              'duration': {}, 'prices': [], 'origins': [], 'destinations': []} for key in details]
    output = ROOT / 'var/health/telegram-tours/rtl-rates'
    output.mkdir(parents=True, exist_ok=True)
    errors = []
    with tempfile.TemporaryDirectory() as temp:
        server = TestServer(create_app(token=TOKEN, state_dir=temp, secure_cookies=False,
                                      catalog_db=Path(temp) / 'unused.sqlite3'))
        await server.start_server()
        try:
            async with async_playwright() as pw:
                browser = await pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                                                   args=['--disable-dev-shm-usage'])
                context = await browser.new_context(viewport={'width': 390, 'height': 844})
                await context.route('https://telegram.org/**', lambda route: route.abort())

                async def fixtures(route):
                    key = route.request.url.split('/api/tours/', 1)[1]
                    data = {'record_count': 2} if key == 'meta' else {'total': 2, 'results': cards} if key == 'search' else details[key]
                    await route.fulfill(json=data)

                await context.route('**/api/tours/**', fixtures)
                base = str(server.make_url('/')).rstrip('/')
                assert (await context.request.post(base + '/api/session', data={'init_data': signed()})).status == 200
                page = await context.new_page()
                page.on('pageerror', lambda error: errors.append(str(error)))
                await page.goto(base + '#tours', wait_until='networkidle')
                for key, data in details.items():
                    await page.locator(f'.tour-card[data-id="{key}"] button').click()
                    await page.locator('#tour-detail .tour-rate-table').first.wait_for()
                    offers = page.locator('#tour-detail .tour-offer')
                    await expect(offers).to_have_count(len(data['offers']))
                    stays = {a['id']: a for a in data['accommodation_options']}
                    hotels = {h['id']: h for h in data['hotels']}
                    bound_count = 0
                    for offer in data['offers']:
                        box = page.locator(f'.tour-offer[data-offer-id="{offer["id"]}"]')
                        stay = stays.get(offer.get('accommodation_option_id'))
                        if stay:
                            bound_count += 1
                            for item in stay['stay_items']:
                                assert hotels[item['hotel_id']]['name'] in await box.locator('h4').inner_text()
                                assert str(item['nights']).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹')) + ' شب اقامت' in await box.inner_text()
                            assert 'برای هر نفر' in await box.inner_text()
                            assert 'اتاق ۲ نفره' in await box.inner_text()
                            assert 'تخت اضافه' in await box.inner_text()
                            assert 'نرخ اعلام نشده؛ استعلام از آژانس' in await box.inner_text()
                            await expect(box.locator('.tour-rate-source')).to_have_count(1)
                        else:
                            assert 'بدون هتل مشخص' in await box.locator('h4').inner_text()
                            if offer.get('pricing_conditions'):
                                assert 'آگهی این پکیج در فهرست تورها' in await box.inner_text()
                                assert offer['pricing_conditions'] in await box.inner_text()
                                assert offer['booking_url'] in await box.locator('a').evaluate_all('(links)=>links.map(a=>a.href)')
                            if offer.get('price_kind') == 'from':
                                assert 'شروع قیمت از:' in await box.inner_text()
                                assert 'تومان' in await box.inner_text()
                            if key == 'saved':
                                await page.set_viewport_size({'width':320,'height':900})
                                await box.scroll_into_view_if_needed()
                                assert await box.evaluate('e=>e.scrollWidth<=e.clientWidth')
                                await box.screenshot(path=str(output / ('advertisement-' + offer['booking_url'].rsplit('/',1)[-1] + '.png')))
                                await page.set_viewport_size({'width':390,'height':844})
                    assert bound_count == 10
                    first_offer = next(o for o in data['offers'] if o.get('accommodation_option_id'))
                    first = page.locator(f'.tour-offer[data-offer-id="{first_offer["id"]}"]')
                    await first.scroll_into_view_if_needed()
                    await first.screenshot(path=str(output / (key + '-rate.png')))
                    if key == 'mixed':
                        assert 'برای هر اتاق' in await first.inner_text()
                        intro = page.locator('#tour-detail .tour-choice details').filter(has=page.get_by_text('معرفی هتل', exact=True)).first
                        await intro.locator('summary').click()
                        await expect(intro.locator('p')).to_have_text(TEXT)
                        await expect(intro.locator('img')).to_have_count(0)
                        runs = await intro.locator('.bidi-run').all_text_contents()
                        for expected in ['PINE BAY HOLIDAY RESORT','BB','Standard Room 2 Adults','USD 100','200 EUR','1405/07/22','69,090,000','4/990/000','50٪','-25','https://example.test/hotel/2','info@example.test']:
                            assert expected in runs, runs
                        service = page.locator('#tour-detail section').filter(has=page.get_by_role('heading', name='خدمات سفر', exact=True))
                        itinerary = page.locator('#tour-detail section').filter(has=page.get_by_role('heading', name='برنامهٔ سفر', exact=True))
                        await expect(service.locator('ul li')).to_have_count(1)
                        await expect(itinerary.locator('ol li')).to_have_count(1)
                        for li in [service.locator('li'),itinerary.locator('li')]:
                            assert TEXT in await li.text_content()
                            assert await li.evaluate("e=>getComputedStyle(e).direction==='rtl'")
                        for theme in ['light','dark']:
                            await page.emulate_media(color_scheme=theme)
                            for width in [320,390,1280]:
                                await page.set_viewport_size({'width':width,'height':900})
                                assert await page.locator('#tour-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth')
                                assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
                                assert await intro.locator('.bidi-run').evaluate_all("""runs=>runs.every(r=>{
                                    if(!/^\\d/.test(r.textContent))return true;
                                    const range=document.createRange();range.selectNodeContents(r);
                                    const rects=[...range.getClientRects()];
                                    if(rects.some(rect=>rect.width>=250))return false;
                                    range.setStart(r.firstChild,0);range.setEnd(r.firstChild,1);const first=range.getBoundingClientRect();
                                    range.setStart(r.firstChild,r.textContent.length-1);range.setEnd(r.firstChild,r.textContent.length);const last=range.getBoundingClientRect();
                                    return getComputedStyle(r).direction==='ltr' && (Math.abs(first.top-last.top)>1 || first.left<=last.left);
                                })""")
                            await page.set_viewport_size({'width':320,'height':900})
                            await intro.screenshot(path=str(output / ('intro-320-'+theme+'.png')))
                        await service.screenshot(path=str(output / 'unordered-list.png'))
                        await itinerary.screenshot(path=str(output / 'ordered-list.png'))
                        await page.emulate_media(color_scheme='light')
                        await first.screenshot(path=str(output / 'rate-320.png'))
                    await page.locator('#tour-close').click()
                assert (await (await context.request.get(base+'/api/me')).json())['search_count'] == 0
                await browser.close()
        finally:
            await server.close()
    assert not errors, errors
    report = {'passed':True,'hotel_bound_offers':10,'unbound_advertisements':3,'console_errors':errors,
              'checks':['real saved rate/hotel associations','room/bed/age/basis context','original source text access',
                        'unpriced rows explicit','shared safe bidi text','ordered/unordered RTL lists',
                        '320/390/1280 light/dark without overflow','literal markup safety','no Maps quota used']}
    (output/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
