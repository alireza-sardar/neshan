"""Observe read-only dated flight/hotel UI searches; never reserve or pay."""

import argparse
import asyncio
import re
from pathlib import Path

from playwright.async_api import Error, async_playwright

from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.serialization import jsdump, safe_url, utc, write_private

from .audit import Recorder
from .config import DEFAULT_DB, ORIGIN
from .extract import EXTRACT


async def calendar(page, input_id, day):
    if not await page.locator('span[ng-click="selectThisDay(day,\'currentDates\')"]:visible').count():
        await page.locator('#'+input_id).click()
    target=page.locator('span[ng-click="selectThisDay(day,\'currentDates\')"]:visible:not(.disable)').filter(has_text=re.compile(r'^\s*'+day+r'(?:\s|$)'))
    await target.first.click(timeout=6000)
    return await page.locator('#'+input_id).input_value()


async def run(args):
    out = args.db.parent / "audit"
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    recorder=Recorder()
    cases=[]
    async with async_playwright() as pw:
        browser=await pw.chromium.connect_over_cdp(args.cdp_url)
        page=await browser.contexts[0].new_page()
        page.on('response',recorder.listen)
        try:
            for kind in ['flight','hotel']:
                case={'kind':kind,'observed_at':utc()}
                try:
                    await page.goto(ORIGIN+('/flight' if kind=='flight' else '/hotel/booking'),wait_until='domcontentloaded')
                    await page.wait_for_timeout(900)
                    if kind=='flight':
                        for section,query,match in [('departure','IKA','Imam Khomeini'),('arrival','IST','IST')]:
                            await page.locator('#SearchFlight'+('origin' if section=='departure' else 'destination')).click()
                            await page.locator('#flightAirportsAutofillInput_oneway_'+section).fill(query)
                            await page.wait_for_timeout(1600)
                            await page.locator('#flightAirportsModal_oneway_'+section+' li.my-2').filter(has_text=match).first.click()
                        case['route']='IKA → IST'
                        case['date_display']=await calendar(page,'angCalOwDepEl','۲۶')
                        form='#search_flight_form'
                    else:
                        await page.locator('#SearchHotelcity').click()
                        await page.locator('#hotelCitiesAutofillInput').fill('Istanbul')
                        await page.wait_for_timeout(1600)
                        options=page.locator('#hotelCitiesModal li.my-2')
                        if not await options.count():
                            options=page.locator('#hotelCitiesModal li').filter(has_text='Istanbul')
                        await options.first.click()
                        case['city']='Istanbul'
                        case['checkin_display']=await calendar(page,'angCalHtDepEl','۲۶')
                        case['checkout_display']=await calendar(page,'angCalHtArrEl','۲۹')
                        form='#search_hotel_form'
                    # This is the public search button, not any booking control.
                    await page.locator(form+' button:visible').filter(has_text='جستجو').first.click()
                    await page.wait_for_timeout(45000)
                    case['result_url']=safe_url(page.url)
                    snapshot=await page.evaluate(EXTRACT,{'url':page.url,'rendered':True})
                    write_private(out/(kind+'-search-result.json.gz'),{'name':kind+'_search_result','url':safe_url(page.url),'status':None,'observed_at':utc(),'snapshot':snapshot},True)
                    case['title']=snapshot['title']
                    case['headings']=[h['text'] for h in snapshot['headings'] if h['region']=='content'][:12]
                    case['text_preview']=snapshot['contentText'][:2500]
                except Error as exc:
                    case['error']=type(exc).__name__
                    case['message']=str(exc).splitlines()[0][:200]
                cases.append(case)
                await recorder.flush()
                print(jsdump(case),flush=True)
        finally:
            await page.close()
            await browser.close()
    write_private(out/'dated-searches.json',{'cases':cases,'scope':'Two read-only example searches; no booking/payment controls clicked'})
    write_private(out/'search-network.har.json.gz',{'log':{'version':'1.2','creator':{'name':'Tahagasht dated public search','version':'1'},'entries':recorder.entries}},True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=DEFAULT_DB, help='Archive database; captures are stored in its sibling audit directory')
    parser.add_argument('--cdp-url', default=DEFAULT_CDP_URL, type=validate_cdp_url)
    asyncio.run(run(parser.parse_args(argv)))


if __name__ == '__main__':
    main()
