"""Observe public tour filtering and enumerate the advertised WordPress REST catalog."""

import argparse
import asyncio
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.serialization import jsdump, utc, write_private
from travel_crawlers.core.sitemap import parse_sitemap

from .audit import Recorder
from .config import DEFAULT_DB, ORIGIN


async def run(args):
    out = args.db.parent / "audit"
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    recorder = Recorder()
    items = {}
    sitemaps = {}
    errors = []
    async with async_playwright() as pw:
        browser = await pw.chromium.connect_over_cdp(args.cdp_url)
        page = await browser.contexts[0].new_page()
        page.on('response', recorder.listen)
        try:
            await page.goto(ORIGIN + '/tours/europe-tour', wait_until='domcontentloaded')
            await page.locator('#filter-name').fill('اسپانیا')
            await page.locator('#apply-filters').click()
            await page.wait_for_timeout(2500)
            await recorder.flush()
            await page.goto(ORIGIN + '/weblog/', wait_until='domcontentloaded')
            # Same-origin requests avoid relying on cross-host CORS for XML.
            for path in ['/weblog/sitemap_index.xml', '/weblog/wp-sitemap.xml']:
                response = await navigate_read(page, ORIGIN + path)
                print(jsdump({'sitemap': path, 'status': response['status']}), flush=True)
                if response['status'] == 200 and '<loc>' in response['body']:
                    sitemaps[ORIGIN + path] = response['body']
            for parent, xml in list(sitemaps.items()):
                index, urls = parse_sitemap(xml)
                if index:
                    for url in urls:
                        if urlsplit(url).hostname in ('tahagasht.com', 'www.tahagasht.com'):
                            response = await navigate_read(page, url)
                            if response['status'] == 200 and '<loc>' in response['body']:
                                sitemaps[url] = response['body']
                            await asyncio.sleep(0.6)
            await page.goto(ORIGIN + '/weblog/', wait_until='domcontentloaded')
            api_origin = 'https://' + urlsplit(page.url).netloc
            fields = {'posts': 'id,date,date_gmt,modified,modified_gmt,slug,type,status,link,title,excerpt,author,featured_media,categories,tags',
                      'pages': 'id,date,modified,slug,type,status,link,title,excerpt,author,featured_media,parent',
                      'categories': 'id,count,description,link,name,slug,taxonomy,parent',
                      'tags': 'id,count,description,link,name,slug,taxonomy'}
            for kind, fields_ in fields.items():
                items[kind] = []
                n = 1
                while True:
                    url = api_origin + f'/weblog/wp-json/wp/v2/{kind}?per_page=100&page={n}&_fields={fields_}'
                    response = await fetch(page, url)
                    try:
                        data = json.loads(response['body'])
                    except ValueError:
                        errors.append({'kind': kind, 'page': n, 'status': response['status'], 'error': 'not_json'})
                        break
                    if response['status'] != 200 or not isinstance(data, list):
                        errors.append({'kind': kind, 'page': n, 'status': response['status'], 'error': 'unexpected_response'})
                        break
                    items[kind].extend(data)
                    print(jsdump({'kind': kind, 'page': n, 'items': len(items[kind]), 'total': response['total']}), flush=True)
                    if n >= int(response['pages'] or 1):
                        break
                    n += 1
                    await asyncio.sleep(0.6)
            await recorder.flush()
        finally:
            await page.close()
            await browser.close()
    write_private(out / 'wordpress-catalog.json.gz', {'observed_at': utc(), 'items': items, 'errors': errors}, True)
    write_private(out / 'extra-sitemaps.json.gz', sitemaps, True)
    write_private(out / 'discovery-network.har.json.gz', {'log': {'version': '1.2', 'creator': {'name': 'Tahagasht public discovery', 'version': '1'}, 'entries': recorder.entries}}, True)
    for path, xml in sitemaps.items():
        write_private(out / ('wordpress-' + path.rsplit('/', 1)[-1]), xml)


async def fetch(page, url):
    return await page.evaluate('''async url=>{const controller=new AbortController();const t=setTimeout(()=>controller.abort(),45000);try{const r=await fetch(url,{credentials:'same-origin',signal:controller.signal});return {status:r.status,body:await r.text(),total:r.headers.get('x-wp-total'),pages:r.headers.get('x-wp-totalpages')}}finally{clearTimeout(t)}}''', url)


async def navigate_read(page, url):
    response = await page.goto(url, wait_until='domcontentloaded', timeout=60000)
    return {'status': response.status, 'body': await response.text()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=DEFAULT_DB, help='Archive database; captures are stored in its sibling audit directory')
    parser.add_argument('--cdp-url', default=DEFAULT_CDP_URL, type=validate_cdp_url)
    asyncio.run(run(parser.parse_args(argv)))


if __name__ == '__main__':
    main()
