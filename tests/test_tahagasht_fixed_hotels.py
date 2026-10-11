"""Fixed package rate scope from the independently observed hotel section."""
import unittest
from travel_crawlers.agencies.tahagasht.html import entities,Document
from travel_crawlers.agencies.tahagasht.provider import TahagashtCrawler
from tests.test_tahagasht_hotel_groups import FIXTURES,URL,observation

class FixedHotelTests(unittest.TestCase):
    def body(self,name='hotel-fixed-package.html'):
        return (FIXTURES/name).read_text()

    def bundle(self,body):
        return TahagashtCrawler().normalize_tour(observation(entities(body,URL,[])))

    def test_fixed_group_preserves_all_members_and_mixed_rates(self):
        data=entities(self.body(),URL,[])
        bundle=TahagashtCrawler().normalize_tour(observation(data))
        self.assertEqual(len(bundle.hotels),4)
        self.assertEqual(len(bundle.accommodation_options),1)
        option=bundle.accommodation_options[0]
        self.assertEqual(option.selection_mode,'fixed')
        self.assertEqual([s.hotel_id for s in option.stay_items],[h.id for h in bundle.hotels])
        self.assertEqual([h.name for h in bundle.hotels],[h['name'] for h in data['tour']['hotels']])
        self.assertEqual(bundle.offers[0].accommodation_option_id,option.id)
        self.assertEqual(len(bundle.offers[0].price_lines),5)
        self.assertEqual([c.currency_code for c in bundle.offers[0].price_lines[0].components],['USD','IRR'])
        self.assertTrue(all(h.location is None and h.star_rating is None for h in bundle.hotels))
        self.assertTrue(all(s.meal_plan is None for s in option.stay_items))

    def test_single_fixed_hotel_keeps_unknown_flight_component(self):
        bundle=self.bundle(self.body('hotel-fixed-single.html'))
        self.assertEqual(len(bundle.hotels),1)
        self.assertIn('NOVUS CITY HOTEL ATHENS',bundle.hotels[0].name)
        self.assertEqual(bundle.accommodation_options[0].selection_mode,'fixed')
        self.assertEqual(bundle.offers[0].accommodation_option_id,bundle.accommodation_options[0].id)
        self.assertEqual(bundle.offers[0].price_lines[0].components[0].amount_decimal,'890')
        self.assertIsNone(bundle.offers[0].price_lines[0].components[1].amount_decimal)

    def test_second_table_is_not_associated(self):
        doc=Document(self.body()).root
        body=self.body().replace('</section>',doc.one('.pricesBoxes').serialize()+'</section>',1)
        bundle=self.bundle(body)
        self.assertTrue(all(o.accommodation_option_id is None for o in bundle.offers))

    def test_suggested_or_alternative_hotel_section_is_not_associated(self):
        title=Document(self.body()).root.one('#tourHotels .pich-title').serialize()
        alternate=title.replace('</', ' OR Alternative</', 1)
        for body in [self.body().replace('هتل‌های محل اقامت','هتل‌های پیشنهادی'),self.body().replace(title,alternate)]:
            with self.subTest(body=body[:40]):
                self.assertTrue(all(o.accommodation_option_id is None for o in self.bundle(body).offers))

    def test_incomplete_raw_membership_is_not_associated(self):
        data=entities(self.body(),URL,[])
        data['tour']['hotels'].pop()
        bundle=TahagashtCrawler().normalize_tour(observation(data))
        self.assertTrue(all(o.accommodation_option_id is None for o in bundle.offers))

    def test_missing_heading_does_not_assign_neighbor(self):
        doc=Document(self.body()).root
        title=doc.one('#tourHotels .pich-title')
        body=self.body().replace(title.serialize(),'')
        bundle=self.bundle(body)
        self.assertTrue(all(o.accommodation_option_id is None for o in bundle.offers))

if __name__=='__main__':unittest.main()
