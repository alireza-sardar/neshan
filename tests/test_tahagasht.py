import asyncio
import gzip
import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from playwright.async_api import async_playwright

from travel_crawlers.agencies.tahagasht.config import ORIGIN
from travel_crawlers.agencies.tahagasht.entities import EXTRACT as ENTITY_EXTRACT
from travel_crawlers.agencies.tahagasht.entities import SCHEMA as ENTITY_SCHEMA
from travel_crawlers.agencies.tahagasht.entities import amount, save
from travel_crawlers.agencies.tahagasht.extract import EXTRACT
from travel_crawlers.agencies.tahagasht.scope import normalize_url, wire_url
from travel_crawlers.agencies.tahagasht.search_entities import (
    normalize as normalize_search,
)
from travel_crawlers.agencies.tahagasht.store import Store
from travel_crawlers.agencies.tahagasht.tours import SCHEMA as CATEGORY_SCHEMA
from travel_crawlers.agencies.tahagasht.tours import (
    category_url,
    fingerprint,
    needs_expansion,
    save_items,
)
from travel_crawlers.core.robots import PublicRobots
from travel_crawlers.core.serialization import json_body, redact
from travel_crawlers.core.sitemap import parse_sitemap


class TourCategoryTests(unittest.TestCase):
    def test_sitemap_category_scope_and_exhaustion(self):
        self.assertEqual(category_url(ORIGIN+'/tours/outboard-tours'),ORIGIN+'/tours/outboard-tours')
        for url in [ORIGIN+'/tours/item/a',ORIGIN+'/weblog/tour',ORIGIN+'/tours/item','https://external.example/tours/a']:
            self.assertIsNone(category_url(url))
        # A pagination button must be exercised even when all currently loaded
        # cards are visible. A reveal button becomes "show less" when finished.
        section={'eligible':6,'visible':6,'button':{'text':'نمایش بیشتر','visible':True,'disabled':False}}
        self.assertEqual(len(needs_expansion({'sections':[section]})),1)
        section['button']['text']='نمایش کمتر'
        self.assertEqual(needs_expansion({'sections':[section]}),[])
        section['eligible']=10
        self.assertEqual(len(needs_expansion({'sections':[section]})),1)

    def test_memberships_keep_excluded_cards_and_stable_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'category.db')
            store.robots.parse(['User-agent: *'])
            store.db.executescript(CATEGORY_SCHEMA)
            seeds=[ORIGIN+'/tours/a',ORIGIN+'/tours/b']
            for seed in seeds:
                store.db.execute('INSERT INTO tour_category_seeds(url) VALUES(?)',(seed,))
            card={'title':'تور استانبول','subtitle':'سه شب','attributes':{'data-pkg-source':'IKA'},
                'links':[{'url':ORIGIN+'/tours/item/a','text':'جزئیات'}],
                'controls':[{'attributes':{'data-tag-ids':'19','data-origin-code':'IKA','data-dest-code':'IST'}}],
                'excluded':False,'visible':True,'prices':[{'display':'100 EUR'}]}
            key=fingerprint(card)[0]
            save_items(store,seeds[0],[card])
            card['excluded']=True;card['visible']=False;card['prices']=[{'display':'200 EUR'}]
            self.assertEqual(fingerprint(card)[0],key)
            save_items(store,seeds[1],[card]);store.db.commit()
            self.assertEqual(store.db.execute('SELECT COUNT(*) FROM tour_listing_catalog').fetchone()[0],1)
            self.assertEqual(store.db.execute('SELECT COUNT(*) FROM tour_category_items').fetchone()[0],2)
            self.assertEqual(store.db.execute('SELECT COUNT(*) FROM tour_category_items WHERE excluded_by_page=1').fetchone()[0],1)
            self.assertEqual(store.db.execute('PRAGMA foreign_key_check').fetchall(),[])
            save_items(store,seeds[1],[card]);store.db.commit()
            self.assertEqual(store.db.execute('SELECT COUNT(*) FROM tour_category_items').fetchone()[0],2)
            store.close()


class DatedSearchTests(unittest.TestCase):
    def test_poll_chunks_and_full_hotel_records(self):
        db=sqlite3.connect(':memory:')
        db.execute('PRAGMA foreign_keys=ON')
        db.executescript('''CREATE TABLE network_observations(id INTEGER PRIMARY KEY,url TEXT,response_body_gzip BLOB,observed_at TEXT);
          CREATE TABLE dated_search_examples(kind TEXT PRIMARY KEY);
          INSERT INTO dated_search_examples VALUES('flight'),('hotel');''')
        # Different suppliers can both send sequenceNumber=1.
        for id_,amount_ in [(1,214225000),(2,256122000)]:
            payload={'items':{'pricedItineraries':[{'sequenceNumber':1,'pricingInfo':{'itinTotalFare':{'totalFare':{'amount':amount_,'currency':'IRR'}}},'originDestinationOptions':[{'flightSegments':[{'departureAirport':{'code':'IKA'},'arrivalAirport':{'code':'IST'}}]}]}]}}
            db.execute('INSERT INTO network_observations VALUES(?,?,?,?)',(id_,ORIGIN+'/api/rest/airlowfaresearchasyncresult',gzip.compress(json.dumps(payload).encode()),'2026-10-11'))
        payload={'items':{'hotelStays':[{'basicPropertyInfo':{'hotelCode':'42','hotelName':'Sample','position':{'latitude':'41.0','longitude':'28.9'}},'minPrice':{'finalAmount':94984522544000,'currency':'IRR'},'roomTypes':[{'roomTitles':[{'title':'Penthouse'}]}]}]}}
        db.execute('INSERT INTO network_observations VALUES(?,?,?,?)',(3,ORIGIN+'/api/rest/hotelsearch',gzip.compress(json.dumps(payload).encode()),'2026-10-11'))
        normalize_search(db)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM dated_flight_offers').fetchone()[0],2)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM dated_flight_segments').fetchone()[0],2)
        value,raw=db.execute('SELECT final_amount_decimal,data_json FROM dated_hotel_offers').fetchone()
        self.assertEqual(value,'94984522544000')
        self.assertEqual(json.loads(raw)['roomTypes'][0]['roomTitles'][0]['title'],'Penthouse')
        normalize_search(db)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM dated_flight_offers').fetchone()[0],2)
        db.execute('DELETE FROM network_observations WHERE id=1')
        self.assertEqual(db.execute('SELECT COUNT(*) FROM dated_flight_segments').fetchone()[0],1)
        self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
        db.close()


class ScopeTests(unittest.TestCase):
    def test_canonical_scope_and_tracking(self):
        self.assertEqual(normalize_url('http://tahagasht.com/weblog/a/?page=2&utm_source=x#section'), ORIGIN + '/weblog/a?page=2')
        self.assertEqual(normalize_url('/visas/آلمان'), ORIGIN + '/visas/%D8%A2%D9%84%D9%85%D8%A7%D9%86')
        for url in ['/web_api/config.php', '/api/airbook', '/profile/a', '/flights/reservation', '/a.pdf', '//evil.example/x', 'javascript:alert(1)', 'https://user@www.tahagasht.com/a']:
            self.assertIsNone(normalize_url(url), url)

    def test_wildcard_robots_and_longest_rule(self):
        robots = PublicRobots()
        self.assertFalse(robots.can_fetch('*', ORIGIN))
        robots.parse(['User-agent: *', 'Disallow: /flights/*/*', 'Disallow: /*.pdf$', 'Disallow: /web_api', 'Allow: /web_api/public', 'Disallow: /same', 'Allow: /same'])
        for path in ['/flights/result/abc', '/folder/a.pdf', '/web_api/config.php']:
            self.assertFalse(robots.can_fetch('*', ORIGIN + path), path)
        for path in ['/flights/tehran-dubai', '/web_api/public/x', '/same', '/tour']:
            self.assertTrue(robots.can_fetch('*', ORIGIN + path), path)

    def test_old_and_index_sitemaps(self):
        index, urls = parse_sitemap('<urlset xmlns="http://www.google.com/schemas/sitemap/0.84"><url><loc>https://www.tahagasht.com/a</loc></url></urlset>')
        self.assertFalse(index)
        self.assertEqual(urls, [ORIGIN + '/a'])
        self.assertTrue(parse_sitemap('<sitemapindex><sitemap><loc>https://www.tahagasht.com/b.xml</loc></sitemap></sitemapindex>')[0])
        self.assertEqual(parse_sitemap('\n\n<?xml version="1.0"?><urlset><url><loc>https://www.tahagasht.com/a</loc></url></urlset>')[1], [ORIGIN+'/a'])

    def test_wordpress_wire_permalink(self):
        self.assertEqual(wire_url(ORIGIN + '/weblog/article'), ORIGIN + '/weblog/article/')
        self.assertEqual(wire_url(ORIGIN + '/weblog/wp-json/wp/v2/posts?page=2'), ORIGIN + '/weblog/wp-json/wp/v2/posts?page=2')
        self.assertEqual(wire_url(ORIGIN + '/tours/europe-tour'), ORIGIN + '/tours/europe-tour')

    def test_monetary_values_preserve_unknowns(self):
        self.assertEqual(amount('۱,۵۹۰'), '1590')
        self.assertEqual(amount('12.50'), '12.50')
        for value in ['نرخ پرواز', '', '۳/۰۰۰/۰۰۰', '1.590.000']:
            self.assertIsNone(amount(value))

    def test_network_redaction(self):
        self.assertEqual(json_body('city=Tehran&token=secret'), {'city': 'Tehran', 'token': '<redacted>'})
        self.assertEqual(redact({'items': [{'password': 'secret', 'title': 'تهران'}]}), {'items': [{'password': '<redacted>', 'title': 'تهران'}]})


def sample(title='اول'):
    return {'title': title, 'canonical': ORIGIN + '/x', 'language': 'fa', 'metas': [], 'contentText': 'متن ' + title,
                'domStats': {}, 'html': '<h1>' + title + '</h1>', 'headings': [{'level': 1,'text': title,'selector': 'h1','region': 'content'}],
                'sections': [],'links': [],'images': [],'forms': [],'tables': [],'faqs': [],'microdata': [],'jsonld': [],'tourPackages': [],'scripts': [],'endpointRefs': []}


class StoreTests(unittest.TestCase):
    def test_article_and_price_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/'data.db')
            url=ORIGIN+'/weblog/a'
            store.save_page(url,url,200,sample())
            store.db.executescript(ENTITY_SCHEMA)
            data={'contacts':[], 'tour':None,'article':{'wordpress_id':12,'title':'الف','author':None,'published_at':None,'modified_at':None,'body_text':'متن','body_html':'<p>متن</p>','metadata':{}}}
            save(store.db,url,'checksum',data)
            self.assertEqual(tuple(store.db.execute('SELECT wordpress_id,body_text FROM articles').fetchone()),(12,'متن'))
            self.assertEqual(store.db.execute('PRAGMA foreign_key_check').fetchall(),[])
            store.close()

    def test_resume_versions_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'data.db'
            store = Store(path)
            store.robots.parse(['User-agent: *', 'Disallow: /private'])
            store.meta('robots', 'User-agent: *\nDisallow: /private')
            store.enqueue('/x', 'test')
            row = store.claim()
            self.assertEqual(row['url'], ORIGIN + '/x')
            store.save_page(row['url'], row['url'], 200, sample())
            store.save_page(row['url'], row['url'], 200, sample())
            self.assertEqual(store.db.execute('select count(*) from page_versions').fetchone()[0], 1)
            store.save_page(row['url'], row['url'], 200, sample('دوم'))
            self.assertEqual(store.db.execute('select count(*) from page_versions').fetchone()[0], 2)
            self.assertEqual(store.db.execute('select count(*) from headings').fetchone()[0], 1)
            self.assertEqual(store.db.execute("select count(*) from page_search where page_search match 'دوم'").fetchone()[0], 1)
            self.assertEqual(store.db.execute('pragma integrity_check').fetchone()[0], 'ok')
            self.assertEqual(store.db.execute('pragma foreign_key_check').fetchall(), [])
            with self.assertRaises(RuntimeError):
                Store(path)
            store.close()
            store = Store(path)
            self.assertEqual(store.claim()['attempts'], 1)
            self.assertFalse(store.enqueue('/private', 'test'))
            store.close()


@unittest.skipUnless(os.environ.get('TAHAGASHT_TEST_CDP'), 'Set TAHAGASHT_TEST_CDP for attached-Chrome DOM verification')
class DOMTests(unittest.TestCase):
    def test_actual_browser_parser(self):
        asyncio.run(self.run_parser())

    async def run_parser(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(os.environ['TAHAGASHT_TEST_CDP'])
            page = await browser.contexts[0].new_page()
            try:
                html = '''<html lang="fa"><head><title>نمونه</title><script>window.token="secret"</script></head><body>
                <input name="token" value="secret"><div class="faql-item"><div class="faqli-title">سوال</div><div class="faqli-content">پاسخ</div></div>
                <table><tr><td colspan="2"><a href="/visas/a">الف</a></td></tr></table>
                <div class="tourPackageItem" data-pkg-source="THR"><div class="packageInfoList"><h3 class="customTitle">تور</h3><span class="subTitlePackage">هفت شب</span></div>
                <div class="lmsttl-price"><span class="customTitle">یورو</span><div class="value"><strong>1590</strong> یورو</div></div><a href="/tours/item/a">پکیج</a></div></body></html>'''
                data = await page.evaluate(EXTRACT, {'html': html, 'url': ORIGIN + '/tours/a'})
                self.assertEqual(data['faqs'], [{'question': 'سوال', 'answer': 'پاسخ'}])
                self.assertEqual(data['tables'][0]['rows'][0][0]['colspan'], 2)
                self.assertEqual(data['tourPackages'][0]['prices'][0]['amount_text'], '1590')
                self.assertEqual(data['tourPackages'][0]['links'][0]['url'], ORIGIN + '/tours/item/a')
                self.assertNotIn('secret', data['html'])
                self.assertEqual(data['language'], 'fa')
                entity_html='''<html><body class="single-post postid-12"><div class="toursItem">sidebar</div><section id="tourCaptureRoot" class="tours-item-page"><h1>تور</h1><div class="tourHeader"><h2>هفت شب</h2></div><div class="tourInfoCon"><div class="tourInfoSub">ایرلاین</div><div class="tourInfoTitle">Mahan</div></div><div class="priceItem"><div class="priceItemTop">دو تخته</div><div class="priceItemDollar"><span>1,590</span><p>یورو</p></div></div><div class="hotelPrice"><div class="card" data-hotel-name="Test" data-stars="5"><h6>Test</h6><div class="priceItem"><small>دو تخته</small><div class="price"><i class="icon-toman"></i>339,030,000</div></div></div></div></section><div class="entry-content">متن مقاله</div></body></html>'''
                entities=await page.evaluate(ENTITY_EXTRACT, {'html':entity_html,'url':ORIGIN+'/weblog/a','jsonld':[]})
                self.assertEqual(entities['tour']['info'][0]['value'],'Mahan')
                self.assertEqual(entities['tour']['prices'][0]['components'][0]['amount_text'],'1,590')
                self.assertEqual(entities['tour']['prices'][1]['components'][0]['unit'],'تومان')
                self.assertEqual(entities['tour']['hotels'][0]['attributes']['stars'],'5')
                self.assertEqual(entities['article']['wordpress_id'],12)
                self.assertEqual(entities['article']['body_text'],'متن مقاله')
                custom='<html><head><link rel="alternate" type="application/json" href="https://tahagasht.com/weblog/wp-json/wp/v2/pages/5982"></head><body><h1>استانبول</h1><div id="post" class="post-parent">متن اصلی</div><aside>متن جانبی</aside></body></html>'
                entity=await page.evaluate(ENTITY_EXTRACT,{'html':custom,'url':ORIGIN+'/weblog/sights-of-istanbul','jsonld':[]})
                self.assertEqual(entity['article']['wordpress_id'],5982)
                self.assertEqual(entity['article']['body_text'],'متن اصلی')
            finally:
                await page.close()
                await browser.close()
