"""Category units, starting prices and provenance without fabricated hotel context."""

import asyncio
import json
import sqlite3
import unittest

from playwright.async_api import async_playwright

from tests import test_travel_catalog
from travel_crawlers.agencies.tahagasht.extract import EXTRACT
from travel_crawlers.agencies.tahagasht.entities import EXTRACT as DETAIL_EXTRACT, SCHEMA, save as save_entities
from travel_crawlers.normalization import money_component
from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
from travel_crawlers.agencies.tahagasht.tours import CARDS
from travel_crawlers.miniapp import public_data


class CardPriceTests(unittest.TestCase):
    def test_icon_units_zero_unknown_and_conflicts(self):
        asyncio.run(self.check_dom())

    async def check_dom(self):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                                               args=['--disable-dev-shm-usage'])
            try:
                page = await browser.new_page()
                cases = [('69,090,000<i class="icon-toman"></i>', 'تومان', False),
                         ('0<i class="icon-toman"></i>', 'تومان', False),
                         ('890 یورو', 'یورو', False), ('100', None, False),
                         ('100 یورو<i class="icon-toman"></i>', None, True)]
                for value, unit, conflict in cases:
                    amount = value.split('<')[0].split()[0]
                    html = '<div id="tour-list-container"><div class="tourPackageItem"><div class="packageInfoList"><h3 class="customTitle">تور</h3></div><div class="lmsttl-price"><span class="customTitle">شروع قیمت از</span><div class="value"><strong>' + amount + '</strong>' + value[len(amount):] + '</div></div><a href="https://www.tahagasht.com/tours/item/a">پکیج</a></div></div>'
                    await page.set_content(html)
                    rendered = (await page.evaluate(CARDS))[0]['prices'][0]
                    archived = (await page.evaluate(EXTRACT, {'html': html, 'url': 'https://www.tahagasht.com/tours/a'}))['tourPackages'][0]['prices'][0]
                    self.assertEqual(rendered, archived)
                    self.assertEqual((rendered['unit'], rendered['unit_conflict']), (unit, conflict))
                    self.assertEqual(rendered['label'], 'شروع قیمت از')
                    if 'icon-toman' in value:
                        self.assertIn({'kind': 'icon', 'value': 'icon-toman', 'unit': 'تومان'}, rendered['unit_evidence'])
                    detail_html = '<div class="tours-item-page"><h1>تور</h1><div class="priceItem"><small>هر نفر در اتاق ۲ تخته</small><div class="priceItemToman"><span>' + amount + '</span>' + value[len(amount):] + '</div></div></div>'
                    detail = (await page.evaluate(DETAIL_EXTRACT, {'html':detail_html,'url':'https://www.tahagasht.com/tours/item/a','jsonld':[]}))['tour']['prices'][0]['components'][0]
                    self.assertEqual((detail['unit'], detail['unit_conflict']), (unit, conflict))
                    self.assertEqual(detail['amount_text'], amount)
                    normalized = money_component('price',detail,source_ids=['source'])
                    self.assertEqual(normalized.currency_code, 'IRR' if unit == 'تومان' else 'EUR' if unit == 'یورو' else None)
                    if amount == '0':
                        self.assertEqual(normalized.amount_decimal, '0')
                        self.assertEqual(normalized.amount_status, 'known')
                legacy_html = '<div class="tours-item-page"><div class="hotelPrice"><div class="card" data-hotel-name="Hotel A"><div class="priceItem"><small>هر نفر</small><span class="price">100</span><i class="icon-toman"></i></div></div></div></div>'
                legacy = (await page.evaluate(DETAIL_EXTRACT, {'html':legacy_html,'url':'https://www.tahagasht.com/tours/item/a','jsonld':[]}))['tour']['prices'][0]['components'][0]
                self.assertEqual((legacy['hotel_name'], legacy['unit']), ('Hotel A','تومان'))
                program_html = '''<div class="tours-item-page"><div id="tourHotels"><div class="pi-content"><h3 class="pich-title">Hotel A</h3><p>۴ ستاره</p></div></div><div id="tourPlans"><div class="pi-content"><h3 class="pich-title">روز اول: Hanoi</h3><div class="pi-desc"></div><p>ورود ساعت ۱۰</p></div><div class="pi-content"><h3 class="pich-title">روز دوم</h3><p>گشت شهر</p></div></div></div>'''
                parsed = await page.evaluate(DETAIL_EXTRACT, {'html':program_html,'url':'https://www.tahagasht.com/tours/item/a','jsonld':[]})
                self.assertEqual([h['name'] for h in parsed['tour']['hotels']], ['Hotel A'])
                self.assertEqual(parsed['tour']['program'], [{'title':'روز اول: Hanoi','description':'ورود ساعت ۱۰'}, {'title':'روز دوم','description':'گشت شهر'}])
                db = sqlite3.connect(':memory:')
                try:
                    db.execute('CREATE TABLE pages(url TEXT PRIMARY KEY)')
                    db.executescript(SCHEMA)
                    save_entities(db,'https://www.tahagasht.com/tours/item/a','sha',parsed)
                    self.assertEqual(db.execute('SELECT ordinal,title,description FROM tour_itinerary_days ORDER BY ordinal').fetchall(), [(0,'روز اول: Hanoi','ورود ساعت ۱۰'),(1,'روز دوم','گشت شهر')])
                    self.assertEqual(db.execute('SELECT name FROM tour_hotels').fetchall(), [('Hotel A',)])
                finally:
                    db.close()
            finally:
                await browser.close()

    def test_normalized_category_price_keeps_unknown_traveler_and_public_source(self):
        observation = test_travel_catalog.TahagashtMappingTests().observation()
        observation.payload['memberships'] = []
        for i, (amount, unit, conflict) in enumerate([('69,090,000', 'تومان', False),
                                                    ('0', 'تومان', False), ('100', None, True)]):
            observation.payload['memberships'].append({
                'seed_url': 'https://www.tahagasht.com/tours/category-' + str(i),
                'ordinal': i, 'item_key': 'card', 'excluded_by_page': 0,
                'observed_at': observation.observed_at, 'category_title': 'فهرست تور',
                'data_json': json.dumps({'prices': [{'label': 'شروع قیمت از', 'amount_text': amount,
                    'display': amount, 'unit': unit, 'unit_conflict': conflict,
                    'unit_evidence': [{'kind': 'icon', 'value': 'icon-toman', 'unit': 'تومان'}]}]})})
        mapped = TahagashtCrawler().normalize_tour(observation)
        cards = [o for o in mapped.offers if o.price_components]
        self.assertEqual(len(cards), 3)
        self.assertEqual([o.price_components[0].amount_decimal for o in cards], ['690900000', '0', '100'])
        self.assertEqual([o.price_kind for o in cards], ['from', 'from', 'quote_required'])
        for offer in cards:
            self.assertIsNone(offer.accommodation_option_id)
            self.assertEqual(offer.price_components[0].charge_basis, 'unknown')
            self.assertIn('شروع قیمت از', offer.pricing_conditions)
            self.assertEqual(offer.extra_attributes['price_labels'], ['شروع قیمت از'])
            public = public_data(offer)
            self.assertEqual(public['booking_url'], offer.extra_attributes['source_category'])
            self.assertNotIn('extra_attributes', public)
        self.assertEqual(cards[0].price_components[0].original_unit, 'تومان')
        self.assertIsNone(cards[2].price_components[0].currency_code)

    def test_program_order_and_evidence_without_invented_stops(self):
        observation = test_travel_catalog.TahagashtMappingTests().observation()
        observation.payload['tour_itinerary_days'] = [{'ordinal':0,'title':'روز اول: Hanoi','description':'ورود ساعت ۱۰'}, {'ordinal':1,'title':'روز دوم','description':'گشت شهر'}]
        mapped = TahagashtCrawler().normalize_tour(observation)
        self.assertEqual([d.title for d in mapped.product.itinerary], ['روز اول: Hanoi','روز دوم'])
        self.assertEqual([d.sequence for d in mapped.product.itinerary], [0,1])
        self.assertTrue(all(d.date is None and d.location is None for d in mapped.product.itinerary))
        self.assertTrue(any(e.field_path == 'itinerary[0]' and e.json_path == '$.tour_itinerary_days[0]' for e in mapped.evidence))
        self.assertNotIn('روز اول: Hanoi', [h.name for h in mapped.hotels])
