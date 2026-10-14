"""Semantic source readings must survive storage, changes and eligibility gates."""
import hashlib
import json
import tempfile
import unittest
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch

from travel_crawlers.agencies.dalahoo.narratives import fingerprint, review_for, reviews
from travel_crawlers.agencies.dalahoo.normalize import normalize
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.domain import RawTourObservation, TourReference, TourFilters
from travel_crawlers.service import TourQueryService

ROOT=Path(__file__).parent/'fixtures/dalahoo'

def observation(id):
    d=json.loads((ROOT/'narratives'/f'{id}.json').read_text())
    return RawTourObservation(reference=TourReference(id=f'dalahoo:{id}',agency_id='dalahoo',source_key=str(id),
        source_url=d['source_url'],source_kind='detail_page'),observed_at=d['observed_at'],
        payload={'detail':d['payload'],'listing':d['listing'],'listing_at':d['listing_at']})

def bundle(id):
    r=observation(id);return normalize(r,now=datetime.fromisoformat(r.observed_at))

class NarrativeTests(unittest.TestCase):
    def test_traceable_review_manifest_covers_every_distinct_fixture(self):
        manifest=json.loads((ROOT/'narrative-manifest.json').read_text())
        self.assertEqual(len(manifest),38)
        for m in manifest:
            with self.subTest(id=m['id']):
                file=ROOT/m['file'];self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),m['fixture_sha256'])
                data=json.loads(file.read_text());self.assertEqual(data['payload']['source_sha256'],m['source_sha256'])
                self.assertEqual(fingerprint(data['payload']),m['program_sha256'])
                b=bundle(m['id']);self.assertTrue(b.product.route_order_known)
                self.assertEqual(b.product.extra_attributes['normalization_status'],'reviewed')
                self.assertTrue(any(e.field_path=='destination_stops' and e.derivation==m['review_id'] for e in b.evidence))

    def test_marivan_eco_lodge_and_exact_origin_are_owned(self):
        b=bundle(33675)
        self.assertTrue(b.product.currently_offered)
        self.assertEqual(b.offers[0].origin.name,'میدان آرژانتین، جنب پایانه بیهقی')
        self.assertEqual(b.departures[0].start_datetime,'2026-10-13T23:00:00+03:30')
        self.assertEqual(b.hotels[0].name,'نشینگه بنار مریوان')
        self.assertEqual(b.hotels[0].property_type,'eco_lodge')
        self.assertEqual(b.hotels[0].location.name,'مریوان')
        self.assertIsNone(b.hotels[0].star_rating)
        self.assertEqual(b.accommodation_options[0].stay_items[0].nights,2)
        self.assertEqual(b.product.duration.nights,3)
        self.assertEqual(b.product.extra_attributes['fractional_days'],'3.5')
        names=[s.name for s in b.product.destination_stops]
        self.assertNotIn('سلین',names);self.assertNotIn('ژیوار',names);self.assertNotIn('گردنه تته',names)
        self.assertEqual(names[-3:],['مجموعه نگل','پل معلق شیشه ای نگل','سنندج'])
        self.assertEqual(names.count('مریوان'),2)
        self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'169500000')

    def test_vietnam_explicit_returns_alias_and_partial_owned_base_rate(self):
        b=bundle(33374);self.assertTrue(b.product.currently_offered)
        names=[s.name for s in b.product.destination_stops]
        self.assertEqual(names.count('هوشی مین'),3)
        self.assertLess(names.index('روستای عود'),names.index('نین بین'))
        self.assertIn('سایگون',b.product.destination_stops[0].aliases)
        self.assertEqual([s.nights for s in b.accommodation_options[0].stay_items],[2,2,2,1])
        self.assertEqual(b.hotels[-1].property_type,'cruise')
        self.assertEqual(b.offers[0].price_completeness,'partial')
        self.assertEqual(b.offers[0].price_kind,'indicative')
        self.assertEqual(b.offers[0].price_lines[0].charge_basis,'per_person')
        self.assertEqual(b.offers[0].price_lines[0].components[0].currency_code,'USD')
        self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'1750')
        self.assertFalse(b.offers[0].price_components[0].included_in_displayed_total)
        self.assertIsNone(b.departures[0].start_datetime)
        self.assertTrue(b.offers[0].requires_confirmation)

    def test_changed_narrative_is_pending_not_source_unavailability(self):
        r=observation(33675)
        r.payload['detail']['program'][2]['text']+=' سپس به مقصد جدید سفر می کنیم.'
        b=normalize(r,now=datetime.fromisoformat(r.observed_at))
        self.assertFalse(b.product.currently_offered)
        self.assertEqual(b.product.extra_attributes['normalization_status'],'needs_semantic_review')
        self.assertIn('needs_semantic_review',b.product.extra_attributes['qualification'])
        self.assertIn('pending_semantic_review',b.offers[0].quality_flags)
        self.assertNotIn('excluded_by_source_page',b.offers[0].quality_flags)
        self.assertIn('مقصد جدید',b.product.itinerary[2].description)

    def test_same_program_different_execution_never_inherits_values(self):
        r=observation(33675);r.reference.source_key='90000';r.reference.id='dalahoo:90000'
        r.reference.source_url='https://dalahoo.com/trip.cfm?id=90000';r.payload['detail']['source_id']='90000'
        r.payload['detail']['booking']['per_person']='25,000,000 تومان'
        r.payload['detail']['booking']['action']='https://dalahoo.com/trip_order.cfm?id=90000'
        r.payload['listing']['id']='90000';r.payload['listing']['url']=r.reference.source_url
        for day in r.payload['detail']['program']:day['date']=day['date'].replace('1405/07/','1405/08/')
        for g in r.payload['detail']['glance']:
            if g['label']=='محل حرکت':g['value']='میدان آزمایش، ورودی اصلی'
            if g['label']=='زمان حرکت':g['value']='1405/08/21 - ساعت 21:00'
        r.payload['detail']['program'][0]['date']='1405/08/21'
        b=normalize(r,now=datetime.fromisoformat(r.observed_at))
        self.assertTrue(b.product.currently_offered)
        self.assertEqual(b.offers[0].origin.name,'میدان آزمایش، ورودی اصلی')
        self.assertEqual(b.departures[0].start.original_text,'1405/08/21')
        self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'250000000')
        self.assertEqual(b.product.source_tour_id,'90000')

    def test_stay_drift_or_unpriced_fare_is_not_repaired_by_another_record(self):
        for kind in ['stay','price','capacity','booking','airfare']:
            r=observation(33374 if kind=='airfare' else 33675)
            if kind=='stay':
                for section in r.payload['detail']['sections']:
                    if section['selector'].startswith('.tableres2'):section['text']=section['text'].replace('نشینگه بنار مریوان','نام جدید')
            if kind=='price':r.payload['detail']['booking']['per_person']='هزینه سفر به زودی اعلام می گردد'
            if kind=='capacity':r.payload['detail']['primary']+=' تکمیل ظرفیت'
            if kind=='booking':r.payload['detail']['booking']['enabled']=False
            if kind=='airfare':r.payload['detail']['hotel_group']['additional_fare']='اطلاعاتی موجود نیست'
            b=normalize(r,now=datetime.fromisoformat(r.observed_at))
            self.assertFalse(b.product.currently_offered,kind)
            if kind=='stay':
                self.assertFalse(b.hotels)
                self.assertEqual(b.product.extra_attributes['normalization_status'],'needs_semantic_review')
                self.assertNotIn('excluded_by_source_page',b.offers[0].quality_flags)

    def test_partial_responsive_or_additional_stay_member_never_borrows_nights(self):
        for kind in ['one_changed','extra_hotel','other_category']:
            r=observation(33675)
            for section in r.payload['detail']['sections']:
                if section['selector'].startswith('.tableres2'):
                    if kind=='one_changed':section['text']=section['text'].replace('نشینگه بنار مریوان','اقامتگاه دیگر',1)
                    else:section['text']+=' هتل (اقامتگاه دیگر)' if kind=='extra_hotel' else ' کلبه روستایی (مریوان)'
            b=normalize(r,now=datetime.fromisoformat(r.observed_at))
            self.assertFalse(b.product.currently_offered,kind)
            self.assertFalse(b.accommodation_options,kind)
            self.assertFalse(b.hotels,kind)
            self.assertIn('needs_accommodation_review',b.product.extra_attributes['qualification'])
            self.assertIn('نشینگه بنار مریوان',b.product.description)

    def test_category_camp_and_bus_only_nights_do_not_invent_hotels(self):
        b=bundle(33558)
        self.assertTrue(b.product.currently_offered)
        self.assertEqual(b.accommodation_options[0].selection_mode,'category')
        self.assertEqual(b.hotels[0].property_type,'camp')
        self.assertEqual(b.accommodation_options[0].stay_items[0].nights,1)
        self.assertEqual(b.product.duration.nights,2)
        b=bundle(33651)
        self.assertTrue(b.product.currently_offered)
        self.assertEqual(b.product.duration.nights,1)
        self.assertFalse(b.hotels)
        self.assertFalse(b.accommodation_options)

    def test_real_conflict_and_model_only_transport_remain_unqualified(self):
        b=bundle(33385)
        self.assertFalse(b.product.currently_offered)
        self.assertIn('source_conflict_accommodation_city',b.product.extra_attributes['qualification'])
        self.assertEqual(b.hotels[0].location.name,'سیاهکل')
        self.assertIn('لاهیجان',b.product.itinerary[1].description)
        b=bundle(33586)
        self.assertFalse(b.product.currently_offered)
        self.assertIn('unknown_included_mode',b.product.extra_attributes['qualification'])
        mixed=bundle(33564).transport_options[0].segments[-1]
        self.assertEqual(mixed.mode,'unknown')
        self.assertIn('جیپ',mixed.original_text)
        self.assertIn('مینی',mixed.original_text)
        b=bundle(33547)
        self.assertTrue(b.product.currently_offered)
        self.assertEqual(b.transport_options[0].segments[0].mode,'bus')

    def test_repeated_program_hotel_variant_is_reviewed_independently(self):
        b=bundle(33667)
        self.assertTrue(b.product.currently_offered)
        self.assertEqual(b.hotels[0].name,'صفاییه یزد')
        self.assertEqual(b.hotels[0].star_rating,5)
        self.assertEqual(b.accommodation_options[0].stay_items[0].nights,1)
        self.assertNotEqual(review_for(observation(33396).payload['detail'])['id'],b.product.extra_attributes['route_rule'])

    def test_persisted_offers_filter_against_exact_source_locations(self):
        with tempfile.TemporaryDirectory() as tmp,TourCatalog(Path(tmp)/'catalog.sqlite3') as c:
            for id in [33675,33612,33374,33375]:c.save_bundle(bundle(id))
            service=TourQueryService(c)
            with patch('travel_crawlers.service.datetime',wraps=datetime) as clock:
                clock.now.return_value=datetime(2026,10,12,12,tzinfo=timezone.utc)
                self.assertEqual(service.search_tours(TourFilters(agency_id='dalahoo'))['total'],4)
                rows=service.search_tours(TourFilters(agency_id='dalahoo',destination='فارالیا'))['results']
                self.assertEqual([r['tour_id'] for r in rows],['dalahoo:33375'])
                self.assertEqual(service.search_tours(TourFilters(agency_id='dalahoo',destination='سلین'))['total'],0)
            saved=c.get_tour('dalahoo:33675')
            self.assertEqual(saved.offers[0].accommodation_option_id,saved.accommodation_options[0].id)
            self.assertTrue(c.get_evidence(saved.hotels[0].id,'name'))

if __name__=='__main__':unittest.main()
