"""Capture all public REST fields for published content and its referenced media."""

import argparse
import asyncio
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.serialization import jsdump, redact, utc, write_private

from .audit import Recorder
from .config import DEFAULT_DB, ORIGIN


async def run(args):
    out = args.db.parent / "audit"
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    recorder=Recorder()
    items={}
    errors=[]
    async with async_playwright() as pw:
        browser=await pw.chromium.connect_over_cdp(args.cdp_url)
        page=await browser.contexts[0].new_page()
        page.on('response',recorder.listen)
        try:
            await page.goto(ORIGIN+'/weblog/',wait_until='domcontentloaded')
            origin='https://'+urlsplit(page.url).netloc
            for kind in ['posts','pages','categories','tags']:
                items[kind]=[]
                n=1
                while True:
                    r=await fetch(page,origin+f'/weblog/wp-json/wp/v2/{kind}?context=view&per_page=25&page={n}')
                    data=json.loads(r['body'])
                    if r['status']!=200 or not isinstance(data,list):
                        errors.append({'kind':kind,'page':n,'status':r['status']})
                        break
                    items[kind].extend(redact(data))
                    print(jsdump({'kind':kind,'page':n,'captured':len(items[kind]),'total':r['total']}),flush=True)
                    if n>=int(r['pages'] or 1):
                        break
                    n+=1
                    await asyncio.sleep(0.6)
            media=set()
            for entity in items.get('posts',[])+items.get('pages',[]):
                if entity.get('featured_media'):
                    media.add(entity['featured_media'])
                media.update(int(s) for s in re.findall(r'wp-image-(\d+)',entity.get('content',{}).get('rendered','')))
            items['media']=[]
            media=sorted(media)
            for offset in range(0,len(media),50):
                ids=','.join(map(str,media[offset:offset+50]))
                r=await fetch(page,origin+f'/weblog/wp-json/wp/v2/media?context=view&per_page=100&include={ids}')
                data=json.loads(r['body'])
                if r['status']==200 and isinstance(data,list):
                    items['media'].extend(redact(data))
                else:
                    errors.append({'kind':'media','offset':offset,'status':r['status']})
                print(jsdump({'kind':'referenced_media','captured':len(items['media']),'referenced_ids':len(media)}),flush=True)
                await asyncio.sleep(0.6)
            await recorder.flush()
        finally:
            await page.close()
            await browser.close()
    write_private(out/'wordpress-catalog.json.gz',{'observed_at':utc(),'items':items,'errors':errors,'scope':'Anonymous context=view; media referenced by published posts/pages'},True)
    write_private(out/'wordpress-full-network.har.json.gz',{'log':{'version':'1.2','creator':{'name':'Tahagasht public WordPress fields','version':'1'},'entries':recorder.entries}},True)


async def fetch(page,url):
    return await page.evaluate('''async url=>{const controller=new AbortController();const t=setTimeout(()=>controller.abort(),45000);try{const r=await fetch(url,{credentials:'omit',signal:controller.signal});return {status:r.status,body:await r.text(),total:r.headers.get('x-wp-total'),pages:r.headers.get('x-wp-totalpages')}}finally{clearTimeout(t)}}''',url)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=DEFAULT_DB, help='Archive database; captures are stored in its sibling audit directory')
    parser.add_argument('--cdp-url', default=DEFAULT_CDP_URL, type=validate_cdp_url)
    asyncio.run(run(parser.parse_args(argv)))


if __name__ == '__main__':
    main()
