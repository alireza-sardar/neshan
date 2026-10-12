"""Independent scoped operator-CDP comparison with an isolated Dalahoo catalog.

Only public source selectors are read. Anonymous owned context, no submissions,
no cookies/headers/private input values, no operator tabs closed.
"""
import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from playwright.async_api import async_playwright
from neshan_transport import BrowserLane
from travel_crawlers.catalog import TourCatalog, canonical_json
from travel_crawlers.core.browser import validate_cdp_url
from travel_crawlers.core.serialization import utc
from travel_crawlers.agencies.dalahoo.scope import browser_guard, public_link
from travel_crawlers.agencies.dalahoo.normalize import plain, program_description

async def verify(args):
    lane=BrowserLane(Path.home()/'.local/state/neshan-cdp',args.cdp)
    rows=[]
    try:
        with TourCatalog(args.catalog,readonly=True) as catalog:
            async with async_playwright() as pw:
                browser=await pw.chromium.connect_over_cdp(args.cdp)
                operator=list(browser.contexts[0].pages)
                context=await browser.new_context(viewport={'width':1280,'height':900},service_workers='block')
                try:
                    await context.route('**/*',browser_guard)
                    page=await context.new_page()
                    traffic=[]
                    def response(r):
                        if r.request.resource_type in {'document','xhr','fetch'} and len(traffic)<100:
                            link=public_link(r.url,r.url)
                            if link:traffic.append({'url':link,'status':r.status,'type':r.request.resource_type,'method':r.request.method})
                    page.on('response',response)
                    for type in (() if args.skip_listings else (1,2,3)):
                        traffic.clear();url=f'https://dalahoo.com/tourlist.cfm?type={type}'
                        await page.goto(url,wait_until='domcontentloaded',timeout=30000)
                        data=await page.locator('#moreInfo .trippack a[href]').evaluate_all('es=>es.map(e=>e.getAttribute("href"))')
                        urls=sorted({v for u in data if (v:=public_link(u,page.url)) and urlsplit(v).path=='/trip.cfm'})
                        rows.append({'observed_at':utc(),'url':url,'selector':'#moreInfo .trippack a[href]','candidate_urls':urls,'traffic':list(traffic)})
                    for id in args.id:
                        traffic.clear();b=catalog.get_tour('dalahoo:'+id)
                        if not b:raise ValueError('Missing isolated qualification bundle')
                        await page.goto(b.product.canonical_url,wait_until='domcontentloaded',timeout=30000)
                        await page.wait_for_timeout(300)
                        data=await page.evaluate('''()=>{
                          const tour=document.querySelector('article.tour');
                          const tx=e=>e?.textContent?.replace(/\\s+/g,' ').trim()||'';
                          const form=tour.querySelector('#information_form');
                          return {title:tx(tour.querySelector('.tripline h1')),primary:tx(tour.querySelector('.tripline')),
                            glance:Array.from(tour.querySelectorAll('.inaglance .right .row')).map(r=>Array.from(r.children).map(tx)),
                            program:Array.from(tour.querySelectorAll('.itinerary .eachday')).map(e=>Array.from(e.querySelectorAll('.dish')).map(tx).join(' ')),
                            hotels:Array.from(tour.querySelectorAll('#tb_hotel .tb_second tr')).slice(1).map(r=>Array.from(r.cells).map(tx)),
                            hotel_stars:Array.from(tour.querySelectorAll('#tb_hotel .tb_second tr')).slice(1).map(r=>r.querySelectorAll('.fa-star').length),
                            rates:Array.from(tour.querySelectorAll('#tb_hotel .tb_first > div')).map(r=>Array.from(r.children).filter(e=>e.tagName==='DIV').map(tx)).filter(r=>r.length===2),
                            per_person:tx(form?.querySelector('#cspan_show')),
                            booking_action:form?.getAttribute('action')||null,
                            choices:Array.from(form?.querySelectorAll('#p_select option')||[]).filter(o=>['1','3'].includes(o.value)).map(o=>({value:o.value,text:tx(o),enabled:!o.disabled&&!o.parentElement.disabled}))};
                        }''')
                        data['booking_action']=public_link(data['booking_action'],page.url,booking=True)
                        detail_source=next((source for source in b.sources if source.source_type=='detail_page'),None)
                        archived_program=detail_source.raw_payload.get('program',[]) if detail_source else []
                        expected_display=[program_description(day) for day in archived_program]
                        checks={'primary_title':plain(data['title'])==plain(b.product.title),
                                'program_count':len(data['program'])==len(b.product.itinerary),
                                'program_source_text':[plain(p) for p in data['program']]==[plain(p['text']) for p in archived_program],
                                'program_display_text':expected_display==[p.description for p in b.product.itinerary],
                                'hotel_count':len(data['hotels'])==len(b.hotels),
                                'hotel_names': [plain(r[0]) for r in data['hotels']]==[plain(h.name) for h in b.hotels] if data['hotels'] else True}
                        if b.offers[0].origin:
                            origins=[r[2] for r in data['glance'] if len(r)==3 and plain(r[1]) in {'محل حرکت','محل برگزاری'}]
                            if len(b.offers)>1:
                                actual=[plain(v) for v in origins[0].split('؛')] if len(origins)==1 else []
                                checks['exact_origin']=actual==[plain(o.origin.name) for o in b.offers]
                                checks['boarding_owned_departures']=all(len(o.departure_ids)==1 and
                                    next(d for d in b.departures if d.id==o.departure_ids[0]).extra_attributes['boarding_origin']['name']==o.origin.name for o in b.offers)
                            else:
                                checks['exact_origin']=(len(origins)==1 and (plain(origins[0].split('(')[0].split('؛')[0])==plain(b.offers[0].origin.name) if b.offers[0].origin.name=='خانه تاریخی صدراعظم' else plain(origins[0])==plain(b.offers[0].origin.name)))
                        if b.product.currently_offered:
                            checks['enabled_registration']=bool(data['booking_action'] and any(c['enabled'] for c in data['choices']))
                            rate=b.offers[0].price_lines[0].components[0]
                            checks['owned_fare']=rate.original_amount_text.replace(',','') in plain(data['rates'][0][1] if data['rates'] else data['per_person']).replace(',','')
                            checks['route_review']=bool(b.product.extra_attributes.get('route_rule'))
                        if data['rates']:
                            checks['all_owned_rate_rows']=[(plain(l.original_label),plain(l.components[0].conditions)) for l in b.offers[0].price_lines]==[
                                (plain(label),plain(label+' · '+value)) for label,value in data['rates']]
                        if data['hotels']:
                            a=next(a for a in b.accommodation_options if a.id==b.offers[0].accommodation_option_id)
                            checks['owned_hotel_locations']=[plain(h.location.name) for h in b.hotels]==[plain(r[1]) for r in data['hotels']]
                            checks['owned_stay_nights']=[s.nights for s in a.stay_items]==[int(plain(r[2])) for r in data['hotels']]
                            checks['owned_hotel_stars']=[h.star_rating for h in b.hotels]==data['hotel_stars']
                        # Domestic named hotel comes from the labelled meal/stay table, not tb_hotel.
                        if not data['hotels'] and b.hotels:
                            staytext=await page.locator('article.tour .tableres2').text_content()
                            checks['hotel_count']=all(plain(h.name) in plain(staytext) for h in b.hotels)
                        row={'id':id,'url':b.product.canonical_url,'observed_at':utc(),'selectors':'.tripline,.inaglance,.itinerary,#tb_hotel,#information_form',
                             'facts':data,'checks':checks,'currently_offered':b.product.currently_offered,'qualification':b.product.extra_attributes['qualification'],
                             'traffic':list(traffic)}
                        row['capture_sha256']=hashlib.sha256(canonical_json(row).encode()).hexdigest();rows.append(row)
                        await asyncio.sleep(.8)
                finally:await context.close()
                assert all(not p.is_closed() for p in operator)
        result={'observed_at':utc(),'rows':rows,'operator_tabs_preserved':True,'context':'Owned anonymous context attached to operator Chrome; no booking submissions',
                'checks_passed':all(all(r.get('checks',{}).values()) for r in rows)}
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({'checks_passed':result['checks_passed'],'navigations':len(rows),'operator_tabs_preserved':True}))
        return 0 if result['checks_passed'] else 2
    finally:lane.close()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--cdp',type=validate_cdp_url,default='http://127.0.0.1:9339')
    p.add_argument('--id',action='append',default=[])
    p.add_argument('--skip-listings',action='store_true',help='Targeted detail recheck after a captured listing audit')
    args=p.parse_args(argv)
    if not args.id:args.id=['33417','33670','33612','33617','33372','33375','33374','31359','19260']
    if len(args.id)>12 or any(not i.isdigit() for i in args.id):p.error('At most 12 numeric public IDs')
    return asyncio.run(verify(args))

if __name__=='__main__':raise SystemExit(main())
