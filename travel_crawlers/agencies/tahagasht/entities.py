"""Derive tour, hotel, article and contact tables from archived DOM (no network reads)."""

import argparse
import asyncio
import gzip
import json
import re
import sqlite3
from pathlib import Path

from playwright.async_api import async_playwright

from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.serialization import jsdump, safe_url, utc

from .config import DEFAULT_DB
from .prices import PRICE_UNIT_JS

ENTITY_VERSION = 8

SCHEMA = '''
CREATE TABLE IF NOT EXISTS entity_extractions(page_url TEXT PRIMARY KEY REFERENCES pages(url),html_sha256 TEXT,version INTEGER,extracted_at TEXT);
CREATE TABLE IF NOT EXISTS tour_details(page_url TEXT PRIMARY KEY REFERENCES pages(url),title TEXT,itinerary TEXT,info_json TEXT,inclusions_json TEXT,conditions TEXT,pdf_links_json TEXT);
CREATE TABLE IF NOT EXISTS tour_prices(page_url TEXT REFERENCES pages(url),ordinal INTEGER,traveler_room_label TEXT,components_json TEXT,original_text TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS tour_hotels(page_url TEXT REFERENCES pages(url),ordinal INTEGER,name TEXT,description TEXT,links_json TEXT,images_json TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS tour_hotel_attributes(page_url TEXT REFERENCES pages(url),hotel_ordinal INTEGER,attributes_json TEXT,PRIMARY KEY(page_url,hotel_ordinal));
CREATE TABLE IF NOT EXISTS tour_flight_segments(page_url TEXT REFERENCES pages(url),ordinal INTEGER,tab_id TEXT,label TEXT,text TEXT,airlines_json TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS tour_itinerary_days(page_url TEXT REFERENCES pages(url),ordinal INTEGER,title TEXT,description TEXT,PRIMARY KEY(page_url,ordinal));
CREATE TABLE IF NOT EXISTS articles(page_url TEXT PRIMARY KEY REFERENCES pages(url),wordpress_id INTEGER,title TEXT,author_json TEXT,published_at TEXT,modified_at TEXT,body_text TEXT,body_html_gzip BLOB,metadata_json TEXT);
CREATE TABLE IF NOT EXISTS contact_points(page_url TEXT REFERENCES pages(url),kind TEXT,value TEXT,label TEXT,PRIMARY KEY(page_url,kind,value));
'''

EXTRACT = r'''({html,url,jsonld})=>{
 const doc=new DOMParser().parseFromString(html,'text/html');
 const all=(q,e=doc)=>[...e.querySelectorAll(q)];
 const text=e=>(e?.textContent||'').replace(/\s+/g,' ').trim();
 const abs=s=>{try{return new URL(s,url).href}catch{return s||''}};
 const links=e=>all('a[href]',e).map(a=>({url:abs(a.getAttribute('href')),text:text(a)}));
 const tour=doc.querySelector('#tourCaptureRoot,.tours-item-page');
 const info=tour?all('.tourInfoCon',tour).map(e=>({label:text(e.querySelector('.tourInfoSub')),value:text(e.querySelector('.tourInfoTitle'))})):[];
 const cards=tour?all('.hotelPrice .card[data-hotel-name]',tour):[];
 const sections=tour?all('#tourHotels',tour):[];
 const packageHotels=sections.length===1?all('.pi-content',sections[0]):[];
 const boxes=tour?all('.pricesBoxes',tour):[],priceNodes=tour?all('.priceItem',tour):[];
 const fixedPackage=tour?.id==='tourCaptureRoot'&&!cards.length&&sections.length===1&&
  text(sections[0].querySelector('h2')).replace(/\u200c/g,' ')==='هتل های محل اقامت'&&
  packageHotels.length&&packageHotels.every(h=>text(h.querySelector('.pich-title'))&&!/(?:^|\s)(?:یا|OR)(?:\s|$)/i.test(text(h.querySelector('.pich-title'))))&&
  boxes.length===1&&priceNodes.length&&priceNodes.every(p=>p.closest('.pricesBoxes')===boxes[0]);
 const prices=tour?all('.priceItem',tour).map(e=>{
  let components=all('.priceItemDollar,.priceItemToman',e).map(c=>({amount_text:text(c.querySelector('span')),text:text(c),...priceUnit(c)}));
  const hotel=e.closest('.card[data-hotel-name]');
  if(!components.length&&e.querySelector('.price'))components=[{amount_text:text(e.querySelector('.price')),text:text(e.querySelector('.price')),hotel_name:hotel?.getAttribute('data-hotel-name'),...priceUnit(e)}];
  if(cards.includes(hotel))components.forEach(c=>Object.assign(c,{hotel_name:hotel.getAttribute('data-hotel-name'),hotel_group_ordinal:cards.indexOf(hotel)}));
  else if(fixedPackage)components.forEach(c=>Object.assign(c,{hotel_group_ordinal:0,hotel_group_scope:'fixed_package'}));
  return {label:text(e.querySelector('.priceItemTop,small')),text:text(e),components}
 }):[];
 const hotels=tour?all('#tourHotels .pi-content,.hotelPrice .card[data-hotel-name]',tour).map(e=>{
  const attributes={...e.dataset};
  if(fixedPackage&&packageHotels.includes(e))Object.assign(attributes,{priceGroupOrdinal:0,priceGroupScope:'fixed_package',priceGroupExpectedCount:packageHotels.length,priceGroupMemberCount:1});
  if(cards.includes(e)){
   attributes.priceGroupOrdinal=cards.indexOf(e);
   const headings=all('.rightM h6',e);
   attributes.priceGroupMemberCount=headings.length||1;
   if(headings.length>1){
    const members=headings.map(h=>{
     const row=h.closest('.row');if(!row||all('h6',row).length!==1)return null;
     const body=row.cloneNode(true);all('.prices',body).forEach(n=>n.remove());
     const stars=text(row.querySelector('.starHotelTheme2')).match(/([۰-۹٠-٩\d]+)\s*ستاره/);
     return {name:text(h),description:text(body),attributes:{city:text(row.querySelector('.city')),stars:stars?stars[1]:null,roomService:text(row.querySelector('.badge'))},links:links(row),images:all('img',row).map(i=>({url:abs(i.getAttribute('data-src')||i.getAttribute('src')),alt:i.alt}))};
    });
    if(members.every(Boolean))attributes.priceGroupMembers=members;
   }
  }
  return {name:text(e.querySelector('.pich-title,h6'))||e.getAttribute('data-hotel-name'),description:text(e),links:links(e),attributes,images:all('img',e).map(i=>({url:abs(i.getAttribute('data-src')||i.getAttribute('src')),alt:i.alt}))};
 }):[];
 const program=tour?all('#tourPlans .pi-content',tour).map(e=>{
   const body=e.cloneNode(true);all('.pich-title',body).forEach(x=>x.remove());
   return {title:text(e.querySelector('.pich-title')),description:text(body)};
 }):[];
 const segments=tour?all('.tourFlightDetailsContent .tab-pane',tour).map(e=>({id:e.id,label:text(doc.getElementById(e.getAttribute('aria-labelledby'))),text:text(e),airlines:all('img',e).map(i=>({name:i.alt,url:abs(i.getAttribute('src'))}))})):[];
 const tourData=tour?{title:text(tour.querySelector('h1')),itinerary:text(tour.querySelector('.tourHeader h2')),info,inclusions:all('.tourServiceTitle',tour).map(text),conditions:text(tour.querySelector('.tourPackageDesc')),pdf_links:links(tour).filter(l=>/pdf|دانلود/.test(l.url+' '+l.text)),prices,hotels,segments,program}:null;
 const nodes=[];
 function scan(x){if(Array.isArray(x)){x.forEach(scan)}else if(x&&typeof x==='object'){nodes.push(x);if(x['@graph'])scan(x['@graph'])}}
 jsonld.forEach(scan);
 const schema=nodes.find(x=>[x['@type']].flat().some(t=>['Article','BlogPosting','NewsArticle'].includes(t)))||nodes.find(x=>x['@type']==='WebPage');
 const wpRef=doc.querySelector('link[rel="alternate"][type="application/json"]')?.getAttribute('href')||'';
 const wpMatch=wpRef.match(/\/wp\/v2\/(posts|pages)\/(\d+)/);
 const entry=doc.querySelector('#post,.entry-content,.post-content,.elementor-widget-theme-post-content')||
   (wpMatch?doc.querySelector('.asys-main,.t-content'):null);
 const isPost=/\bsingle-post\b/.test(doc.body?.className||'');
 const isWPPage=/\bpage-id-\d+\b/.test(doc.body?.className||'');
 const article=(isPost||isWPPage||wpMatch)&&entry?{wordpress_id:+(wpMatch?.[2]||(doc.body.className.match(/\b(?:postid|page-id)-(\d+)/)||[])[1])||null,title:schema?.headline||text(doc.querySelector('h1'))||schema?.name,author:schema?.author||null,published_at:schema?.datePublished||doc.querySelector('meta[property="article:published_time"]')?.content,modified_at:schema?.dateModified||doc.querySelector('meta[property="article:modified_time"]')?.content,body_text:text(entry),body_html:entry.innerHTML,metadata:{...schema,_wordpress_type:wpMatch?.[1]||(isPost?'posts':'pages'),_body_selector:entry.id?'#'+entry.id:entry.className}}:null;
 const contacts=all('a[href^="tel:"],a[href^="mailto:"]').map(e=>({kind:e.getAttribute('href').startsWith('tel:')?'phone':'email',value:e.getAttribute('href').replace(/^(tel|mailto):/,'').split('?')[0],label:text(e)}));
 return {tour:tourData,article,contacts};
}'''
EXTRACT = EXTRACT.replace(" const tour=doc.querySelector", PRICE_UNIT_JS + " const tour=doc.querySelector")


def amount(value):
    translated = value.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')).strip()
    if re.fullmatch(r'\d{1,3}(?:[,٬]\d{3})+|\d+(?:\.\d{1,2})?', translated):
        return translated.replace(',', '').replace('٬', '')
    return None


def save(db, url, sha, data):
    with db:
        for table in ('tour_details', 'tour_prices', 'tour_hotels', 'tour_hotel_attributes', 'tour_flight_segments', 'tour_itinerary_days', 'articles', 'contact_points'):
            db.execute(f'DELETE FROM {table} WHERE page_url=?', (url,))
        tour = data['tour']
        if tour:
            db.execute('INSERT INTO tour_details VALUES(?,?,?,?,?,?,?)', (url,tour['title'],tour['itinerary'],jsdump(tour['info']),jsdump(tour['inclusions']),tour['conditions'],jsdump(tour['pdf_links'])))
            for i, price in enumerate(tour['prices']):
                for component in price['components']:
                    component['amount_decimal'] = amount(component['amount_text'])
                    component['currency_or_unit'] = {'یورو':'EUR','دلار':'USD','تومان':'toman','ریال':'IRR'}.get(component['unit'], component['unit'] or None)
                db.execute('INSERT INTO tour_prices VALUES(?,?,?,?,?)', (url,i,price['label'],jsdump(price['components']),price['text']))
            for i, hotel in enumerate(tour['hotels']):
                for link in hotel['links']:
                    link['url'] = safe_url(link['url'])
                for member in hotel['attributes'].get('priceGroupMembers', []):
                    for link in member['links']:
                        link['url'] = safe_url(link['url'])
                db.execute('INSERT INTO tour_hotels VALUES(?,?,?,?,?,?)', (url,i,hotel['name'],hotel['description'],jsdump(hotel['links']),jsdump(hotel['images'])))
                db.execute('INSERT INTO tour_hotel_attributes VALUES(?,?,?)', (url,i,jsdump(hotel['attributes'])))
            for i, segment in enumerate(tour['segments']):
                db.execute('INSERT INTO tour_flight_segments VALUES(?,?,?,?,?,?)', (url,i,segment['id'],segment['label'],segment['text'],jsdump(segment['airlines'])))
            for i, day in enumerate(tour.get('program', [])):
                db.execute('INSERT INTO tour_itinerary_days VALUES(?,?,?,?)', (url,i,day['title'],day['description']))
        article = data['article']
        if article:
            catalog = db.execute('SELECT data_json FROM wordpress_entities WHERE wordpress_id=? AND kind IN (\'posts\',\'pages\')', (article['wordpress_id'],)).fetchone() if db.execute("SELECT 1 FROM sqlite_master WHERE name='wordpress_entities'").fetchone() else None
            if catalog:
                item = json.loads(catalog[0])
                article['metadata']['wordpress_catalog'] = item
                if not article.get('published_at') and item.get('date_gmt'):
                    article['published_at'] = item['date_gmt'] + 'Z'
                if not article.get('modified_at') and item.get('modified_gmt'):
                    article['modified_at'] = item['modified_gmt'] + 'Z'
                if not article.get('author') and item.get('author'):
                    article['author'] = {'wordpress_author_id': item['author']}
            db.execute('INSERT INTO articles VALUES(?,?,?,?,?,?,?,?,?)', (url,article['wordpress_id'],article['title'],jsdump(article['author']),article.get('published_at'),article.get('modified_at'),article['body_text'],gzip.compress(article['body_html'].encode()),jsdump(article['metadata'])))
        for contact in data['contacts']:
            db.execute('INSERT OR IGNORE INTO contact_points VALUES(?,?,?,?)', (url,contact['kind'],contact['value'],contact['label']))
        db.execute('INSERT OR REPLACE INTO entity_extractions VALUES(?,?,?,?)', (url,sha,ENTITY_VERSION,utc()))


async def run(args):
    db = sqlite3.connect(args.db, timeout=30)
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(SCHEMA)
    # Derived tables can be updated alongside the crawler: its page writes never
    # modify these tables. Queue claiming remains owned solely by the crawler.
    rows = db.execute('''SELECT p.url,v.sha256,v.html_gzip,v.snapshot_json_gzip FROM pages p
      JOIN page_versions v ON v.id=(SELECT id FROM page_versions WHERE url=p.url ORDER BY observed_at DESC,id DESC LIMIT 1)
      LEFT JOIN entity_extractions e ON e.page_url=p.url
      WHERE e.html_sha256 IS NULL OR e.html_sha256!=v.sha256 OR e.version!=?''', (ENTITY_VERSION,))
    processed = 0
    from .html import entities as parse_entities
    try:
        for url, sha, html, snapshot in rows:
            data = parse_entities(gzip.decompress(html).decode(),url,json.loads(gzip.decompress(snapshot))['jsonld'])
            save(db,url,sha,data)
            processed += 1
            if processed % 100 == 0:
                print(jsdump({'normalized':processed}),flush=True)
            await asyncio.sleep(0)
    finally:
        db.close()
    print(jsdump({'normalized':processed}),flush=True)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,default=DEFAULT_DB)
    parser.add_argument('--cdp-url',default=DEFAULT_CDP_URL, type=validate_cdp_url)
    asyncio.run(run(parser.parse_args(argv)))


if __name__ == '__main__':
    main()
