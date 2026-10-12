"""Source-structure regressions; synthetic variants of observed Hipersia markup."""
import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.test_hipersia import fixture
from travel_crawlers.agencies.hipersia.config import ORIGIN
from travel_crawlers.agencies.hipersia.extract import parse_detail
from travel_crawlers.agencies.hipersia.provider import HipersiaCrawler
from travel_crawlers.agencies.hipersia.store import Store, digest
from travel_crawlers.catalog import TourCatalog
from travel_crawlers.catalog_verify import verify_catalog


def table(body, header='<tr class="table-success"><td>توضیحات</td><td>مبلغ (هر نفر)</td></tr>'):
    return '<section id="serviceContent"><h1>تور آزمون</h1><p>کد سرویس: 123</p><section id="servicePriceTable"><table>' + header + body + '</table></section></section>'


def bundle(body):
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / 'archive.sqlite3'
        facts, saved = parse_detail(body, '123')
        with Store(path) as store:
            snap = store.snapshot(ORIGIN+'/service/123', 'detail_page', saved, facts, digest(body))
            store.detail('123', snap)
        crawler = HipersiaCrawler(archive_db=path)
        async def run():
            with TourCatalog(Path(td)/'catalog.sqlite3') as catalog:
                first = [e async for e in crawler.crawl(catalog)]
                assert first[-1].saved == 1 and first[-1].failed == 0, first[-1]
                again = [e async for e in crawler.crawl(catalog)]
                assert again[-1].skipped == 1
                assert verify_catalog(catalog)['passed']
                catalog.export(Path(td)/'export.jsonl')
                exported = json.loads((Path(td)/'export.jsonl').read_text())
                tour_id = first[-2].tour_id
                result = catalog.get_tour(tour_id)
                assert result.model_dump(mode='json') == exported
                return result
        with patch('aiohttp.ClientSession', side_effect=AssertionError('Saved relationships must be offline')):
            result = asyncio.run(run())
        return facts, result


class RelationshipTests(unittest.TestCase):
    def test_two_complete_combinations_repeated_names_owned_rates_and_dates_survive_export(self):
        facts, got = bundle(fixture('relationships-synthetic.html'))
        self.assertEqual([g['member_count'] for g in facts['relationships']['accommodation_groups']], [2, 2])
        hotels = {h.id:h for h in got.hotels}
        self.assertEqual(len(hotels), 4)
        options = {o.id:o for o in got.accommodation_options}
        self.assertEqual(len(options), 2)
        rates = {o.advertised_price_text:o for o in got.offers}
        for price, names, stars, nights, meals in [
            ('1,000 $',['SHARED HOTEL','COMPANION A'],[4,3],[3,4],['BB',None]),
            ('2,000 $',['SHARED HOTEL','COMPANION B'],[5,4],[2,7],[None,'HB'])]:
            rate = rates[price]
            option = options[rate.accommodation_option_id]
            self.assertEqual([hotels[s.hotel_id].name for s in option.stay_items], names)
            self.assertEqual([hotels[s.hotel_id].star_rating for s in option.stay_items], stars)
            self.assertEqual([s.nights for s in option.stay_items], nights)
            self.assertEqual([s.meal_plan for s in option.stay_items], meals)
            self.assertEqual([hotels[s.hotel_id].location.name for s in option.stay_items], ['پوکت','پاتایا'])
            dep = next(d for d in got.departures if d.id in rate.departure_ids)
            self.assertEqual(dep.start.original_year, 1401 if price=='1,000 $' else 1405)
            self.assertEqual(rate.availability_status, 'expired' if price=='1,000 $' else 'unknown')
        self.assertEqual(got.product.itinerary, [])
        self.assertIsNone(got.product.route_order_known)
        self.assertIsNone(got.product.duration.days)
        self.assertEqual(len(got.product.extra_attributes['program_groups']), 2)
        self.assertEqual([l.name for l in got.product.origin_options], ['تهران','تبریز'])
        self.assertTrue(all(o.extra_attributes['source_group_ref']['capture_id'] for o in got.offers))

    def test_incomplete_combination_keeps_members_and_rate_unknown(self):
        body = fixture('relationships-synthetic.html').replace('4 شب اقامت در پاتایا هتل 3 ستاره COMPANION A', '4 شب اقامت در هتل نامشخص')
        facts, got = bundle(body)
        group = facts['relationships']['accommodation_groups'][0]
        self.assertEqual((group['member_count'], group['recognized_members'], group['status']), (2,1,'partial'))
        rate = next(o for o in got.offers if o.advertised_price_text=='1,000 $')
        self.assertIsNone(rate.accommodation_option_id)
        self.assertEqual(rate.extra_attributes['association_status'], 'partial')
        self.assertTrue(any(a.extra_attributes['expected_members']==2 and a.extra_attributes['recognized_members']==1 for a in got.accommodation_options))

    def test_missing_or_ambiguous_panel_never_binds_neighbor(self):
        for body in (fixture('relationships-synthetic.html').replace('aria-labelledby="headingB"', 'aria-labelledby="missing"'),
                     fixture('relationships-synthetic.html').replace('id="headingA"', 'id="headingB"')):
            _, got = bundle(body)
            rate = next(o for o in got.offers if o.advertised_price_text=='2,000 $')
            self.assertIsNone(rate.accommodation_option_id)
            self.assertEqual(rate.departure_ids, [])
            self.assertEqual(rate.availability_status, 'unknown')

    def test_rowspan_owner_and_shared_header_keep_each_rate_distinct(self):
        body = table('<tr class="servicePriceRow"><td rowspan="2">دو تخته</td><td>500 $</td></tr><tr class="servicePriceRow"><td>600 $</td></tr>')
        facts, got = bundle(body)
        rows = facts['prices']
        self.assertEqual(rows[0]['label_cell_key'], rows[1]['label_cell_key'])
        self.assertNotEqual(rows[0]['key'], rows[1]['key'])
        self.assertEqual([o.price_lines[0].components[0].amount_decimal for o in got.offers], ['500','600'])
        self.assertTrue(all(o.price_lines[0].original_label=='دو تخته' for o in got.offers))
        self.assertTrue(all(o.price_lines[0].charge_basis=='per_person' for o in got.offers))

    def test_multilevel_colspan_header_and_header_id_reference(self):
        header='<thead><tr><th colspan="2">تعرفه هر نفر</th></tr><tr><th>توضیحات</th><th id="amount">مبلغ</th></tr></thead><tbody>'
        body=table('<tr class="servicePriceRow"><td>دو تخته</td><td>500 $</td></tr></tbody>',header)
        facts, got=bundle(body)
        self.assertEqual(got.offers[0].price_lines[0].charge_basis,'per_person')
        self.assertEqual(len(facts['prices'][0]['header_keys']),2)

    def test_unrelated_label_or_other_body_does_not_supply_price_basis(self):
        for body in (table('<tr class="servicePriceRow"><td>هر نفر</td><td>500 $</td></tr>', '<tr class="table-success"><td>توضیحات</td><td>مبلغ</td></tr>'),
                     table('<tbody><tr class="table-success"><td>توضیحات</td><td>مبلغ (هر نفر)</td></tr></tbody><tbody><tr class="servicePriceRow"><td>دو تخته</td><td>500 $</td></tr></tbody>', '')):
            _,got=bundle(body)
            self.assertEqual(got.offers[0].price_lines[0].charge_basis,'unknown')

    def test_missing_spanning_or_invalid_cells_retain_raw_unknown_without_price_borrow(self):
        for cells in ('<td>missing amount</td>', '<td colspan="2">500 $</td>', '<td rowspan="999">label</td><td>500 $</td>'):
            facts,got=bundle(table('<tr class="servicePriceRow">'+cells+'</tr>'))
            self.assertEqual(facts['prices'][0]['status'],'partial')
            self.assertTrue(facts['prices'][0]['cells'])
            self.assertEqual(got.offers[0].price_lines,[])
            self.assertIn('partial_source_price_row',got.offers[0].quality_flags)
            self.assertTrue(got.sources[0].raw_payload['facts']['prices'][0]['cells'])

    def test_missing_header_reference_keeps_basis_unknown(self):
        facts,got=bundle(table('<tr class="servicePriceRow"><td>label</td><td headers="missing">500 $</td></tr>'))
        self.assertEqual(facts['prices'][0]['status'],'partial')
        self.assertEqual(got.offers[0].price_lines[0].charge_basis,'unknown')

    def test_current_source_china_group_and_generic_iran_unknowns(self):
        for sid, expected in [('109102',2),('92431',0)]:
            facts,_=parse_detail(fixture('detail-'+sid+'.html'),sid)
            group=facts['relationships']['accommodation_groups'][0]
            self.assertEqual(group['recognized_members'],expected)
            self.assertEqual(group['status'],'complete' if expected else 'partial')
        _,got=bundle(fixture('detail-109102.html').replace('109102','123'))
        self.assertEqual([s.meal_plan for s in got.accommodation_options[0].stay_items],[None,None])
        self.assertEqual([l.name for l in got.product.destination_stops], ['پکن','شانگهای'])
        self.assertEqual([m['ordinal'] for m in got.product.extra_attributes['source_accommodation_groups'][0]['members']], [0,1])

    def test_capture_ordinals_are_not_cross_refresh_hotel_identity(self):
        _,first=bundle(fixture('relationships-synthetic.html'))
        _,changed=bundle(fixture('relationships-synthetic.html').replace('1,000 $','1,100 $'))
        self.assertNotEqual(first.hotels[0].id,changed.hotels[0].id)
        self.assertEqual(first.product.id,changed.product.id)
