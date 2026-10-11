"""Verify real migrated program/hotel projections in the existing RTL app UI."""
import asyncio
import json
import sqlite3
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright, expect
from telegram_app import create_app
from tests.test_telegram_app import TOKEN,signed
from travel_crawlers.catalog import DEFAULT_CATALOG
from travel_crawlers.miniapp import public_data

async def main():
    source='https://www.tahagasht.com/tours/item/vietnam-12nights13days-10azar-1405'
    with sqlite3.connect(DEFAULT_CATALOG.resolve().as_uri()+'?mode=ro',uri=True) as db:
        key,encoded=db.execute('SELECT id,data_json FROM products WHERE canonical_url=?',(source,)).fetchone()
        data={'product':public_data(json.loads(encoded)),'matching_offer_ids':[]}
        for table in ['variants','departures','hotels','accommodation_options','transport_options','offers']:
            data[table]=[public_data(json.loads(r[0])) for r in db.execute('SELECT data_json FROM '+table+' WHERE tour_id=?',(key,))]
    days=data['product']['itinerary'];assert len(days)==13 and len(data['hotels'])==5
    output=Path('var/health/tahagasht-all-details');errors=[]
    with tempfile.TemporaryDirectory() as temp:
        server=TestServer(create_app(token=TOKEN,state_dir=temp,secure_cookies=False,catalog_db=Path(temp)/'unused.sqlite3'))
        await server.start_server()
        try:
            async with async_playwright() as pw:
                browser=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
                try:
                    page=await browser.new_page(viewport={'width':390,'height':844})
                    page.on('pageerror',lambda e:errors.append(str(e)))
                    await page.route('https://telegram.org/**',lambda r:r.abort())
                    async def fixture(route):
                        endpoint=route.request.url.split('/api/tours/',1)[1]
                        payload={'record_count':1} if endpoint=='meta' else {'total':1,'results':[{'id':'audited','title':data['product']['title'],'duration':{},'prices':[],'origins':[],'destinations':[]}]} if endpoint=='search' else data
                        await route.fulfill(json=payload)
                    await page.route('**/api/tours/**',fixture)
                    base=str(server.make_url('/')).rstrip('/')
                    assert (await page.request.post(base+'/api/session',data={'init_data':signed()})).status==200
                    await page.goto(base+'#tours',wait_until='networkidle')
                    await page.locator('.tour-card[data-id="audited"] button').click()
                    section=page.locator('#tour-detail section').filter(has=page.get_by_role('heading',name='برنامهٔ سفر',exact=True))
                    await expect(section.locator('ol li')).to_have_count(len(days))
                    texts=await section.locator('ol li').all_text_contents()
                    assert all(day['title'] in text and day['description'] in text for day,text in zip(days,texts))
                    hotels=page.locator('#tour-detail section').filter(has=page.get_by_role('heading',name='هتل‌ها و اقامت',exact=True))
                    await expect(hotels.locator('h4')).to_have_count(len(data['hotels']))
                    hotel_text=await hotels.inner_text()
                    assert not any(day['title'] in hotel_text for day in days)
                    for width in [320,390,1280]:
                        await page.set_viewport_size({'width':width,'height':900})
                        assert await section.locator('li').evaluate_all("es=>es.every(e=>getComputedStyle(e).direction==='rtl')")
                        assert await page.locator('#tour-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth')
                    await page.set_viewport_size({'width':390,'height':844})
                    await section.locator('li').first.scroll_into_view_if_needed()
                    await page.screenshot(path=str(output/'program-ui.png'))
                    assert (await (await page.request.get(base+'/api/me')).json())['search_count']==0
                finally:await browser.close()
        finally:await server.close()
    assert not errors,errors
    report={'passed':True,'source':source,'program_entries':len(days),'hotel_entities':len(data['hotels']),'source_order_preserved':True,'rtl_320_390_1280':True,'console_errors':errors,'scope':'isolated real catalog fixture; no deployment authentication or source booking'}
    (output/'program-ui.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':asyncio.run(main())
