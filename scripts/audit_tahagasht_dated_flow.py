"""Trace public tour searches in an owned anonymous CDP context; never book."""
import asyncio
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

from neshan_transport import BrowserLane
from travel_crawlers.core.serialization import SECRET, utc

OUT = Path('var/health/tahagasht-all-details')
BODY_LIMIT = 8_000_000
OPAQUE = re.compile(r'^(?:id)$|unique|transaction|client|requestId|responseId|searchId|resultId|tracking|bookingData|hotelCodeContext|signature|hash|key$|url$|uri$', re.I)


def safe(value):
    if isinstance(value, dict):
        return {k: '<redacted>' if SECRET.search(k) or OPAQUE.search(k) else safe(v) for k,v in value.items()}
    if isinstance(value, list):
        return [safe(v) for v in value[:3]]
    return value if not isinstance(value, str) or len(value) < 300 else '<long text omitted>'


def shape(value, path='$', out=None, depth=0):
    out = {} if out is None else out
    if depth > 8:
        return out
    out[path] = {'type': type(value).__name__, **({'count':len(value)} if isinstance(value,list) else {})}
    if isinstance(value,dict):
        for k,v in value.items():
            shape(v,path+'.'+k,out,depth+1)
    elif isinstance(value,list) and value:
        shape(value[0],path+'[]',out,depth+1)
    return out


async def bounded_body(response):
    body = bytearray()
    async for chunk in response.content.iter_chunked(65536):
        if len(body) + len(chunk) > BODY_LIMIT:
            return None
        body.extend(chunk)
    return bytes(body)


async def calendar(page, input_id, day):
    if not await page.locator('span[ng-click="selectThisDay(day,\'currentDates\')"]:visible').count():
        await page.locator('#'+input_id).click()
    target = page.locator('span[ng-click="selectThisDay(day,\'currentDates\')"]:visible:not(.disable)').filter(has_text=re.compile(r'^\s*'+day+r'(?:\s|$)'))
    await target.first.click(timeout=6000)
    return await page.locator('#'+input_id).input_value()


async def run():
    OUT.mkdir(parents=True, exist_ok=True, mode=0o700)
    lane = BrowserLane(Path.home()/'.local/state/neshan-cdp','http://127.0.0.1:9339')
    entries, cases, tasks, payloads = [], [], set(), {}
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp('http://127.0.0.1:9339')
            operator_tabs = list(browser.contexts[0].pages)
            context = await browser.new_context()
            async def guard(route):
                path = urlsplit(route.request.url).path
                if route.request.resource_type in ('xhr','fetch') and re.search(r'auth|/users?/|reserve|book$|payment',path,re.I):
                    await route.abort()
                else:
                    await route.continue_()
            await context.route('**/*',guard)
            async def capture(response,case):
                path = urlsplit(response.url).path
                if not re.search(r'/api/.*(?:search|HotelRooms|activegrouptour)|results_custom_tags',path,re.I):
                    return
                entry={'case':case,'path':path,'method':response.request.method,'status':response.status,'observed_at':utc()}
                request = response.request.post_data
                if request:
                    try:
                        data=json.loads(request)
                        entry['request']=safe(data)
                        # Only in-memory initiation payloads for anonymous replay.
                        if path.endswith('/airhotelsearch'):
                            payloads.setdefault(case,data)
                        elif path.endswith('/hotelrooms'):
                            payloads[case+'-rooms'] = data
                    except ValueError:
                        entry['request']='non-JSON body'
                try:
                    if int(response.headers.get('content-length','0')) > BODY_LIMIT:
                        entry['omitted']='declared body over 8MB'
                        entries.append(entry)
                        return
                    body=await response.body()
                    entry['bytes']=len(body)
                    if len(body)<=BODY_LIMIT:
                        data=json.loads(body)
                        entry['schema']=shape(data)
                        entry['sample']=safe(data)
                        items=data.get('items',{})
                        hotels=items.get('hotelAvailRS',{}).get('hotelStays',[])
                        flights=items.get('airLowFareSearchRS',{}).get('pricedItineraries',[])
                        if hotels or flights:
                            entry['inventory_counts']={'hotels':len(hotels),'flights':len(flights),
                                'hotel_statuses':sorted(set(str(h.get('status')) for h in hotels)),
                                'hotel_tag_fields':sorted(set(k for h in hotels for k in h if 'tag' in k.lower()))}
                    else:entry['omitted']='over 8MB'
                except Exception as exc:entry['body_error']=type(exc).__name__
                entries.append(entry)
            try:
                for name,url,selector in [
                    ('hotel-specific','https://www.tahagasht.com/tours/item/istanbul-online-taxim-hill-hotel','.online-book-btn'),
                    ('domestic','https://www.tahagasht.com/tours/inboard-tours','.online-book-btn[data-origin-code="THR"][data-dest-code="KIH"]'),
                    ('airline-specific','https://www.tahagasht.com/tours/inboard-tours','.online-book-btn[data-origin-code="THR"][data-expected-airline-codes="W5"]'),
                ]:
                    case={'name':name,'source_url':url,'observed_at':utc(),'party':'2 adults, 1 room, Economy'}
                    page=await context.new_page()
                    def listen(response,case_name=name):
                        task=asyncio.create_task(capture(response,case_name));tasks.add(task);task.add_done_callback(tasks.discard)
                    context.on('response',listen)
                    owned=[]
                    try:
                        for attempt in range(2):
                            try:
                                await page.goto(url,wait_until='domcontentloaded',timeout=30000)
                                break
                            except Exception:
                                if attempt:raise
                                await asyncio.sleep(2)
                        await page.wait_for_timeout(1800)
                        button=page.locator(selector).first
                        if not await button.count():
                            case['error']='matching public search button absent'
                            continue
                        case['tour']=await button.inner_text()
                        case['constraints']=await button.evaluate('(e)=>Object.fromEntries(Object.entries(e.dataset).filter(([k])=>/origin|dest|tour|airline|tag/i.test(k)))')
                        # Native category origin filter can hide buttons; use its source city first.
                        if not await button.is_visible():
                            city=page.locator('.js-source-city-btn[data-code="THR"]').first
                            if await city.count():await city.click()
                            more=page.locator('#show-more-btn:visible')
                            if await more.count():await more.click()
                        await button.click(timeout=10000)
                        await page.locator('#tourSearchModal').wait_for(state='visible',timeout=10000)
                        await page.wait_for_timeout(400)
                        # The site's search component reads these DOM attributes directly.
                        # Set explicit public inputs in the owned anonymous context; the
                        # earlier trace separately verified native calendar selection.
                        dates=[['angCalTrDepEl','1405-07-21',int(datetime(2026,10,13,tzinfo=timezone.utc).timestamp())],
                               ['angCalTrArrEl','1405-07-24',int(datetime(2026,10,16,tzinfo=timezone.utc).timestamp())]]
                        await page.evaluate('''dates=>{for(const [id,value,unix] of dates){const e=document.querySelector('#tourSearchModal #'+id);e.value=value;e.setAttribute('data-unix',String(unix));e.dispatchEvent(new Event('change',{bubbles:true}));}}''',dates)
                        case['date_selection']='explicit DOM values read by source SearchFlightHotel; native calendar verified in earlier trace'
                        case['dates_unix']=await page.locator('#tourSearchModal input[id*=angCal]').evaluate_all('(es)=>es.map(e=>({id:e.id,value:e.value,date:e.getAttribute("data-unix")}))')
                        search=page.locator('#search_flight_hotel_form button').filter(has_text=re.compile(r'^\s*جستجو\s*$')).first
                        case['source_final_path']=urlsplit(page.url).path
                        if await page.evaluate("typeof _defines!=='undefined' && _defines.page==='tours'"):
                            async with page.expect_popup(timeout=15000) as pending:
                                await search.click()
                            result=await pending.value;owned.append(result)
                        else:
                            await search.click();result=page
                        await result.wait_for_timeout(55000)
                        # Do not save the opaque search identifier in its URL.
                        parts=urlsplit(result.url).path.split('/')
                        case['result_route']='/'.join('<search-id>' if i==3 else x for i,x in enumerate(parts))
                        case['result_dom']=await result.evaluate('''()=>({title:document.title,headings:[...document.querySelectorAll('h1,h2,h3')].map(e=>e.textContent.trim()),text:document.querySelector('.asys-main,main,.t-content')?.innerText.slice(0,6000),scripts:[...document.scripts].map(e=>e.src).filter(s=>s.startsWith(location.origin)).map(s=>new URL(s).pathname)})''')
                        room_button=result.locator('button[id^="showHotelRoomsBtn"]:visible').first
                        case['visible_room_buttons']=await result.locator('button[id^="showHotelRoomsBtn"]:visible').count()
                        if await room_button.count():
                            await room_button.click(timeout=10000)
                            await result.wait_for_timeout(15000)
                            case['room_text']=await result.locator('body').inner_text()
                            case['room_text']=case['room_text'][-6000:]
                        print(json.dumps({'case':name,'requests':len([e for e in entries if e['case']==name]),'result_route':case['result_route']},ensure_ascii=False),flush=True)
                    except Exception as exc:
                        case['error']=type(exc).__name__
                        case['error_detail']=str(exc)[:400]
                    finally:
                        context.remove_listener('response',listen)
                        for child in owned:
                            if not child.is_closed():await child.close()
                        await page.close()
                        cases.append(case)
                        if tasks:await asyncio.gather(*list(tasks),return_exceptions=True)
                        (OUT/'dated-flow.json').write_text(json.dumps({'cases':cases,'entries':entries},ensure_ascii=False,indent=2))
                    await asyncio.sleep(3)
                # Requests-only replay, with a fresh client and no browser cookies/headers.
                import aiohttp
                async with aiohttp.ClientSession() as client:
                    for name,data in payloads.items():
                        endpoint='/api/rest/hotelrooms' if name.endswith('-rooms') else '/api/rest/airhotelsearch'
                        async with client.post('https://www.tahagasht.com'+endpoint,json=data,timeout=aiohttp.ClientTimeout(total=60)) as response:
                            body=await bounded_body(response)
                            entry={'case':name+'-anonymous-http','path':endpoint,'method':'POST','status':response.status}
                            if body is None:
                                entry['omitted']='body over 8MB';entries.append(entry)
                                continue
                            entry['bytes']=len(body)
                            try:
                                data=json.loads(body);entry.update(schema=shape(data),sample=safe(data))
                            except ValueError:entry['omitted']='non-JSON body'
                            entries.append(entry)
                        await asyncio.sleep(3)
            finally:
                await context.close()
                (OUT/'dated-flow.json').write_text(json.dumps({'observed_at':utc(),'cases':cases,'entries':entries,'operator_tabs_preserved':all(not p.is_closed() for p in operator_tabs)},ensure_ascii=False,indent=2))
    finally:lane.close()


if __name__=='__main__':
    asyncio.run(run())
