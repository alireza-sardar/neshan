"""Source-shaped, bounded regression checks for the Arand provider."""
import hashlib
import asyncio
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from travel_crawlers.agencies.arand import normalize as normalizer
from travel_crawlers.agencies.arand.extract import _price_groups, _program, detail, listing
from travel_crawlers.agencies.arand.http import Client
from travel_crawlers.agencies.arand.scope import link, tour_id
from travel_crawlers.agencies.arand.sitemap import Inventory, url_family, parse_xml
from travel_crawlers.agencies.arand.store import Store
from travel_crawlers.core.html import Document
from travel_crawlers.domain import RawTourObservation, TourReference
from travel_crawlers.registry import create_crawler, get_agency, tours_agencies


FIXTURES = Path(__file__).parent / 'fixtures' / 'arand'
URL = 'https://arandtour.com/tour.cfm?id=9999'
NOW = datetime(2026, 10, 13, 10, tzinfo=timezone.utc)


def observation(*, page=None, card=None):
    page = page or detail((FIXTURES / 'detail-dom.html').read_text(), URL)
    card = card or listing((FIXTURES / 'listing-dom.html').read_text(),
        'https://arandtour.com/tourlist.cfm?type=3', 3)[0]
    card = {**card, 'categories': card.get('categories', [3]),
        'listing_urls': card.get('listing_urls', ['https://arandtour.com/tourlist.cfm?type=3'])}
    return RawTourObservation(reference=TourReference(id='arand:9999', agency_id='arand',
        source_url=URL, source_kind='detail_page', source_key='9999'),
        observed_at=NOW.isoformat(), payload={'detail': page, 'listing': card,
            'listing_at': NOW.isoformat()})


class ArandProviderTest(unittest.TestCase):
    def test_half_day_keeps_original_label_and_one_calendar_day(self):
        duration = normalizer.duration_for({}, 'موجود 0.5 روزه از 21 مهر 1405')
        self.assertEqual((duration.days, duration.nights), (1, 0))
        self.assertIn('0.5 روزه', duration.original_text)

    def test_listing_and_narrative_are_source_owned(self):
        card = listing((FIXTURES / 'listing-dom.html').read_text(),
            'https://arandtour.com/tourlist.cfm?type=3', 3)[0]
        page = detail((FIXTURES / 'detail-dom.html').read_text(), URL)
        self.assertEqual(card['id'], '9999')
        self.assertEqual(page['program'][0]['day'], '1')
        self.assertIn('شیرگاه', page['program'][0]['text'])
        self.assertEqual([part['kind'] for part in page['program'][0]['parts']],
                         ['narrative', 'walking_note'])
        self.assertEqual(page['program'][0]['meals_and_stay'], [])
        self.assertTrue(page['booking']['enabled'])
        self.assertEqual(page['booking']['per_person'], '3,700,000 تومان')

    def test_title_date_range_uses_first_day(self):
        first = normalizer.date_spec('تور خلخال ۶ تا ۸ آبان ۱۴۰۵')
        self.assertEqual((first.original_day, first.original_month), (6, 8))
        self.assertEqual(first.iso_date, normalizer.date_spec('1405/08/06').iso_date)
        self.assertNotEqual(first.iso_date, normalizer.date_spec('1405/08/08').iso_date)

    def test_multiday_narrative_and_stay_are_distinct_day_parts(self):
        html = '''<section class="itinerary"><div class="eachday"><div class="circleon"><i>1</i></div>
          <div class="daily"><span class="whichDay">1405/08/01</span>
          <p>به روستای خور می‌رسیم، سپس راهی روستای گرمه می‌شویم.</p>
          <span id="dred">حدود دو ساعت پیاده‌روی</span></div>
          <div class="dish">اقامت در اقامتگاه بوم‌گردی (خور)</div></div></section>'''
        day = _program(Document(html).root)[0]
        self.assertEqual([part['kind'] for part in day['parts']], ['narrative', 'walking_note'])
        self.assertIn('روستای گرمه', day['text'])
        self.assertNotIn('اقامتگاه', day['text'])
        self.assertIn('اقامتگاه', day['meals_and_stay'][0]['text'])

    def test_waitlist_or_settlement_only_is_not_booking(self):
        html = (FIXTURES / 'detail-dom.html').read_text().replace(
            '<option value="1">خرید</option><option value="3">رزرو موقت</option>',
            '<option value="4">تسویه</option><option value="5">لیست انتظار</option>')
        self.assertFalse(detail(html, URL)['booking']['enabled'])

    def test_reviewed_day_trip_has_ordered_route_exact_price_and_future_date(self):
        obs = observation()
        digest = hashlib.sha256(obs.payload['detail']['program'][0]['text'].encode()).hexdigest()
        review = {digest: {'stops': [{'day': 1, 'name': 'شیرگاه', 'selector': '.itinerary .eachday[0] .daily'},
                                     {'day': 1, 'name': 'جنگل و دریاچه برنجستانک'}],
                           'return': 'تهران', 'stays': [], 'origin_city': 'تهران',
                           'onsite': False}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'reviews.json'
            path.write_text(json.dumps(review, ensure_ascii=False))
            with patch.object(normalizer, 'REVIEW_PATH', path):
                bundle = normalizer.normalize(obs, now=NOW)
        self.assertTrue(bundle.product.currently_offered)
        self.assertEqual([s.name for s in bundle.product.destination_stops],
                         ['شیرگاه', 'جنگل و دریاچه برنجستانک'])
        self.assertEqual(bundle.product.return_destination.name, 'تهران')
        self.assertIn('شیرگاه', bundle.product.itinerary[0].description)
        self.assertEqual(bundle.departures[0].start.iso_date, '2026-10-23')
        self.assertEqual(bundle.offers[0].price_lines[0].components[0].amount_decimal,
                         '37000000')
        self.assertEqual(bundle.offers[0].booking_method, 'source_registration')
        self.assertIn('.itinerary .eachday[0] .daily',
                      [e.selector for e in bundle.evidence if e.field_path == 'destination_stops[0]'])

    def test_mixed_or_from_price_not_published_as_complete_irr(self):
        page = detail((FIXTURES / 'detail-dom.html').read_text(), URL)
        for row in page['glance']:
            if row['label'] == 'قیمت':
                row['value'] = 'از 3,700,000 تومان + 490 دلار'
        with patch.object(normalizer, 'REVIEW_PATH', Path('/nonexistent/arand-review.json')):
            bundle = normalizer.normalize(observation(page=page), now=NOW)
        self.assertFalse(bundle.product.currently_offered)
        self.assertIn('incomplete_or_unqualified_price',
                      bundle.product.extra_attributes['qualification'])
        self.assertEqual(bundle.offers[0].price_completeness, 'partial')

    def test_mixed_foreign_price_keeps_original_currencies_and_visa(self):
        parts = normalizer.mixed_money('از 40,000,000 تومان + 490 دلار',
            'موجود 5 روزه از 1 آبان 1405 از 40,000,000 تومان + 490 دلار + 45 دلار ویزا',
            'arand:9999:offer', 'source:1')
        self.assertEqual([(part.currency_code, part.amount_decimal) for part in parts],
                         [('IRR', '400000000'), ('USD', '490'), ('USD', '45')])
        self.assertFalse(parts[0].included_in_displayed_total)
        self.assertFalse(parts[1].included_in_displayed_total)
        self.assertFalse(parts[-1].included_in_displayed_total)
        self.assertEqual(normalizer.mixed_money('از 40,000,000 تومان + نرخ پرواز', '',
                                                'arand:9999:offer', 'source:1'), [])

    def test_source_price_groups_keep_table_ownership_and_discard_link_targets(self):
        groups = _price_groups(Document((FIXTURES / 'foreign-hotel-groups.html').read_text()).root)
        self.assertEqual([g['label'] for g in groups], ['سفر گروهی کنیا 5 ستاره', 'ECO'])
        self.assertEqual([s['name'] for s in groups[0]['stays']],
                         ['هتل Kingfisher', 'هتل endeem mara resort', 'هتل blooming suites naivasha'])
        self.assertEqual([s['nights'] for s in groups[0]['stays']], ['2', '2', '2'])
        self.assertEqual([s['name'] for s in groups[1]['stays']],
                         ['kije place', 'rhino tourist camp', 'sweet lake resort'])
        self.assertTrue(all(s['city'] is None and s['nights'] is None for s in groups[1]['stays']))
        self.assertIn('205,000,000 تومان', groups[0]['airfare_note'])
        self.assertNotIn('example.test', json.dumps(groups, ensure_ascii=False))

    def test_foreign_reviewed_offer_is_from_price_with_grouped_stays(self):
        obs = observation()
        page = obs.payload['detail']
        page['top_status'] = 'موجود 8 روزه از 1 آبان 1405 از 205,000,000 تومان + 1295 دلار + 45 دلار ویزا'
        page['glance'].append({'label': 'مدت', 'value': '8 روزه از 1 آبان (7 روز و 6 شب)'})
        page['glance'].append({'label': 'اقامت', 'value': '6 شب هتل'})
        page['glance'][2]['value'] = 'هواپیما'
        page['glance'][3]['value'] = 'از 205,000,000 تومان + 1295 دلار'
        page['booking']['per_person'] = 'از 205,000,000 تومان + 1295 دلار'
        page['price_groups'] = _price_groups(Document((FIXTURES / 'foreign-hotel-groups.html').read_text()).root)
        page['program'] = [{**page['program'][0], 'day': str(day),
                            'date': f'1405/08/{day:02d}'} for day in range(1, 9)]
        card = {**obs.payload['listing'], 'categories': [1]}
        obs = observation(page=page, card=card)
        digest = hashlib.sha256('\n'.join(x['text'] for x in page['program']).encode()).hexdigest()
        reviews = {digest: {'stops': [{'day': 1, 'name': 'مسقط'}], 'return': 'تهران',
            'stays': [{'name': f'هتل ({city})', 'type': 'hotel', 'city': city,
                       'nights': 2, 'selector': '.itinerary .eachday[0] .dish'}
                      for city in ('نایروبی', 'ماسایی مارا', 'نایواشا')],
            'origin_city': 'تهران', 'onsite': False}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'reviews.json'; path.write_text(json.dumps(reviews, ensure_ascii=False))
            with patch.object(normalizer, 'REVIEW_PATH', path):
                bundle = normalizer.normalize(obs, now=NOW)
                self.assertTrue(bundle.product.currently_offered)
                self.assertEqual(bundle.product.duration.days, 8)
                self.assertEqual(bundle.product.duration.nights, 6)
                self.assertEqual([stay.nights for stay in bundle.accommodation_options[0].stay_items], [2, 2, 2])
                self.assertEqual(len(bundle.offers), 2)
                self.assertEqual([h.name for h in bundle.hotels[:3]],
                    ['هتل Kingfisher', 'هتل endeem mara resort', 'هتل blooming suites naivasha'])
                self.assertEqual([h.name for h in bundle.hotels[3:]],
                    ['kije place', 'rhino tourist camp', 'sweet lake resort'])
                self.assertTrue(all(s.nights is None for s in bundle.accommodation_options[1].stay_items))
                self.assertEqual([o.price_lines[0].components[0].amount_decimal for o in bundle.offers],
                                 ['1550', '1295'])
                self.assertEqual([line.components[0].amount_decimal for line in bundle.offers[0].price_lines],
                                 ['1550', '2050', '1500', '1350'])
                self.assertEqual(bundle.offers[0].price_lines[-1].traveler_category, 'child')
                self.assertEqual([(part.component_type, part.amount_decimal, part.currency_code)
                                  for part in bundle.offers[0].price_components],
                                 [('flight', '2050000000', 'IRR'), ('visa', '45', 'USD')])
                self.assertEqual(bundle.offers[0].extra_attributes['display_label'], 'سفر گروهی کنیا 5 ستاره')
                self.assertEqual(bundle.offers[1].extra_attributes['display_label'], 'ECO')
                self.assertTrue(all(o.price_kind == 'from' and o.price_completeness == 'partial'
                                    for o in bundle.offers))
                page['price_groups'][0]['stays'][0]['nights'] = '3'
                conflicted = normalizer.normalize(obs, now=NOW)
                self.assertIn('accommodation_night_conflict', conflicted.product.extra_attributes['qualification'])

    def test_unpriced_child_choice_and_missing_foreign_table_do_not_invent_rates(self):
        groups=_price_groups(Document((FIXTURES/'oman-hotel-groups.html').read_text()).root)
        self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]['stays'][0]['name'],'هتل Best Western Premier Muscat')
        line=normalizer.table_rate(groups[0]['rates'][3]['label'],groups[0]['rates'][3]['value'],
                                    'arand:x:offer:primary:0',3,'source:1')
        self.assertEqual(line.traveler_category,'child')
        self.assertEqual(line.bed_requirement,'without_bed')
        self.assertEqual(line.components[0].amount_status,'unavailable')
        self.assertIsNone(line.components[0].amount_decimal)
        self.assertEqual(line.components[0].original_amount_text,'امکان ثبت نام نیست')
        obs=observation();obs.payload['listing']['categories']=[1]
        with patch.object(normalizer,'REVIEW_PATH',Path('/nonexistent/arand-review.json')):
            bundle=normalizer.normalize(obs,now=NOW)
        self.assertIn('uncaptured_price_groups',bundle.product.extra_attributes['qualification'])
        self.assertFalse(bundle.product.currently_offered)

    def test_foreign_visa_in_source_prose_is_kept_when_header_omits_it(self):
        costs=normalizer.source_extra_costs('موجود از 220,000,000 تومان + 1,295 دلار',
            [{'airfare_note':'قیمت بلیط هواپیما برای این سفر حدود 220,000,000 تومان می‌باشد.'}],
            'arand:9208:offer:primary:0','source:1',
            [{'selector':'.some[0]','text':'حداقل 300 دلار همراه داشته باشید. مبلغ 45 دلار ویزای کنیا به عهده مسافر می باشد.'}])
        self.assertEqual([(x.component_type,x.amount_decimal,x.currency_code) for x in costs],
                         [('flight','2200000000','IRR'),('visa','45','USD')])
        self.assertIn('به عهده مسافر',costs[1].conditions)

    def test_booking_disabled_and_conflicting_date_are_noncurrent(self):
        page = detail((FIXTURES / 'detail-dom.html').read_text(), URL)
        page['booking']['enabled'] = False
        page['page_title'] = 'تور برنجستانک 2 آبان 1405'
        with patch.object(normalizer, 'REVIEW_PATH', Path('/nonexistent/arand-review.json')):
            bundle = normalizer.normalize(observation(page=page), now=NOW)
        self.assertIn('no_enabled_purchase_or_reservation',
                      bundle.product.extra_attributes['qualification'])
        self.assertIn('conflicting_departure_date',
                      bundle.product.extra_attributes['qualification'])

    def test_sitemap_family_and_scope(self):
        xml = '<rss><channel><item><link>https://arandtour.com/tour.cfm?id=9999</link></item></channel></rss>'
        self.assertEqual(parse_xml(xml), ('rss', [URL]))
        self.assertEqual(url_family(URL), 'tour')
        self.assertEqual(url_family('https://arandtour.com/news.cfm?id=1'), 'blog')
        self.assertEqual(url_family('https://arandtour.com/destination.cfm?loc=1&amp;id=2'), 'destination')
        self.assertEqual(url_family('https://evil.test/tour.cfm?id=9999'), 'external_or_invalid')
        self.assertIsNone(link('https://evil.test/tour.cfm?id=9999', URL))
        self.assertIsNone(tour_id('https://arandtour.com/tour.cfm?id=9999&token=x'))

    def test_sitemap_graph_is_resumable_and_refreshes_after_ttl(self):
        root = 'https://arandtour.com/sitemap.xml'
        child = 'https://arandtour.com/sitemap_tour.xml'
        pages = {
            'https://arandtour.com/robots.txt': 'User-agent: *\nAllow: /\nSitemap: '+root,
            root: '<sitemapindex><sitemap><loc>'+child+'</loc></sitemap></sitemapindex>',
            child: '<urlset><url><loc>'+URL+'</loc></url></urlset>',
        }
        class FakeClient:
            def __init__(self):
                self.calls = []
            async def get(self, url):
                self.calls.append(url)
                return pages[url], url
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'inventory.sqlite3')
            try:
                client = FakeClient()
                first = asyncio.run(Inventory(store).refresh(client))
                self.assertEqual(client.calls, ['https://arandtour.com/robots.txt', root, child])
                self.assertEqual(first['indexed_tours'], 1)
                self.assertEqual(first['url_families'], {'tour': 1})
                client.calls.clear()
                asyncio.run(Inventory(store).refresh(client))
                self.assertEqual(client.calls, ['https://arandtour.com/robots.txt'])
                store.db.execute("UPDATE maps SET checked_at='2020-01-01T00:00:00+00:00' WHERE url=?", (child,))
                client.calls.clear()
                asyncio.run(Inventory(store).refresh(client))
                self.assertEqual(client.calls, ['https://arandtour.com/robots.txt', child])
            finally:
                store.close()

    def test_private_archive_bounds_and_registry_disabled_for_app(self):
        with self.assertRaisesRegex(ValueError, 'invalid_arand_transport_bounds'):
            Client(max_requests=0)
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'arand.sqlite3')
            try:
                store.add_url('9999', URL)
                store.save('9999', {'public': 'ok'}, NOW.isoformat())
                self.assertEqual(Store.raw(store.get('9999')), {'public': 'ok'})
                with self.assertRaisesRegex(ValueError, 'raw_group_size_limit'):
                    store.save('9999', {'large': 'x' * 600000}, NOW.isoformat())
            finally:
                store.close()
        self.assertFalse(get_agency('arand').tours_enabled)
        self.assertNotIn('arand', {agency.slug for agency in tours_agencies()})
        crawler = create_crawler('arand', db=Path(tmp) / 'new.sqlite3')
        self.assertEqual(crawler.agency.id, 'arand')


if __name__ == '__main__':
    unittest.main()
