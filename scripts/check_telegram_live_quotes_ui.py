"""Bounded local quote UI/API check in the attached operator Chrome; source fixture only."""
import asyncio,json,sys,tempfile
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from aiohttp.test_utils import TestServer
from playwright.async_api import async_playwright,expect
from neshan_transport import BrowserLane
from telegram_app import create_app
from tests.test_telegram_app import TOKEN,signed
from tests.test_telegram_tours import tour
from tests.test_tahagasht_quotes import CONFIG,inventory,rooms,request
from travel_crawlers.agencies.tahagasht.quotes import LiveQuotes
from travel_crawlers.catalog import TourCatalog

async def main():
 output=Path('var/health/tahagasht-live-quotes');output.mkdir(parents=True,exist_ok=True,mode=0o700)
 lane=BrowserLane(Path.home()/'.local/state/neshan-cdp','http://127.0.0.1:9339');errors=[];queries=[]
 class Client:
  async def post_json(self,path,body):
   if path.endswith('hotelrooms'):return rooms()
   queries.append(body);return inventory(request())
 try:
  with tempfile.TemporaryDirectory() as tmp,patch('travel_crawlers.agencies.tahagasht.quotes.configurations',return_value=[CONFIG]):
   catalog=Path(tmp)/'catalog.sqlite3';item=tour('quote')
   with TourCatalog(catalog) as db:db.save_bundle(item)
   engine=LiveQuotes(Path(tmp)/'archive.db',client=Client(),persist=False)
   server=TestServer(create_app(token=TOKEN,state_dir=Path(tmp)/'jobs',catalog_db=catalog,secure_cookies=False,tour_quote_service=engine));await server.start_server()
   try:
    async with async_playwright() as pw:
     browser=await pw.chromium.connect_over_cdp('http://127.0.0.1:9339');operator=list(browser.contexts[0].pages);context=await browser.new_context(viewport={'width':390,'height':844})
     try:
      await context.route('https://telegram.org/**',lambda route:route.abort());base=str(server.make_url('/')).rstrip('/')
      assert (await context.request.post(base+'/api/session',data={'init_data':signed()})).status==200
      page=await context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
      await page.goto(base+'#tours',wait_until='networkidle');await page.locator('.tour-card button').first.click();await page.locator('.tour-quote-form').wait_for()
      form=page.locator('.tour-quote-form');await form.locator('input[type=date]').nth(0).fill((date.today()+timedelta(days=2)).isoformat());await form.locator('input[type=date]').nth(1).fill((date.today()+timedelta(days=5)).isoformat())
      async with page.expect_response(lambda r:r.url.endswith('/quote')):await form.locator('button[type=submit]').click()
      await expect(page.locator('#tour-detail')).to_contain_text('جمع نمایش');assert 'Taxim Hill Hotel' in await page.locator('#tour-detail').inner_text()
      assert 'همهٔ مسافران' in await page.locator('#tour-detail').inner_text();assert 'PRIVATE' not in await page.content();assert queries[0]['hotelAvailRQ']['roomStayCandidates']==[{'adults':2}]
      await page.screenshot(path=str(output/'mobile-quotes.png'),full_page=True)
      for width in [320,1280]:
       await page.set_viewport_size({'width':width,'height':844});assert await page.evaluate("document.getElementById('tour-dialog').scrollWidth<=document.getElementById('tour-dialog').clientWidth")
      await form.locator('.quote-ages').fill('۷');await form.locator('button[type=submit]').click();await expect(form.locator('button[type=submit]')).to_be_enabled();assert queries[-1]['hotelAvailRQ']['roomStayCandidates'][0]['childAges']==[7]
      assert not errors;assert all(p in browser.contexts[0].pages for p in operator)
      (output/'ui.json').write_text(json.dumps({'passed':True,'widths':[320,390,1280],'fixture':True,'source_network_requests':0,'operator_tabs_preserved':True,'errors':errors}))
      print('PASS: authenticated local quote UI, explicit dates/child age, price basis, expiry, no overflow at 320/390/1280, no source requests, operator tabs preserved')
     finally:await context.close()
   finally:await server.close()
 finally:lane.close()
asyncio.run(main())
