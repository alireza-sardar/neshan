"""Audit-tool guards; synthetic HTML, no network or provider registration."""
import unittest
from scripts.audit_dalahoo_source import audit_url, scoped, public_link, structure


class DalahooAuditTests(unittest.TestCase):
    def test_source_scope_and_read_only_targets(self):
        for url in ('https://dalahoo.com/trip.cfm?id=33372',
                    'https://www.dalahoo.com/tourlist.cfm?type=2&chandrooze=1',
                    'https://dalahoo.com/sitemap_static_weekly.xml'):
            self.assertTrue(audit_url(url),url)
        for url in ('https://dalahoo.com.evil.test/trip.cfm?id=1',
                    'https://u:p@dalahoo.com/trip.cfm?id=1',
                    'https://dalahoo.com:9339/trip.cfm?id=1',
                    'https://dalahoo.com:bad/trip.cfm',
                    'https://dalahoo.com/trip_order.cfm?id=1',
                    'https://dalahoo.com/fumost_aj.cfm?type=comment',
                    'https://dalahoo.com/trip.cfm?id=1&token=secret',
                    'https://dalahoo.com/trip.cfm?id=1&unknown=secret'):
            self.assertFalse(audit_url(url),url)

    def test_public_links_remain_sanitized(self):
        self.assertFalse(scoped('javascript:alert(1)'))
        self.assertIsNone(public_link('//outside.test/x','https://dalahoo.com/'))
        self.assertNotIn('secret',public_link('/trip.cfm?id=1&token=secret','https://dalahoo.com/'))

    def test_preserve_table_spans_but_omit_private_sections_and_values(self):
        html='''<title>Public tour</title><h1>Tour</h1>
        <table><tr><th rowspan="2">Hotel</th><th colspan="2">Meals</th></tr>
        <tr><td>Hotel A</td><td>Breakfast</td></tr></table>
        <table><tr><td>شماره شبا</td><td>BANK_UNRELATED</td></tr></table>
        <div id="matlab_comm">CUSTOMER_UNRELATED</div>
        <div class="testimonial">REVIEW_UNRELATED</div>
        <input type="password" value="SECRET_VALUE"><input name="tel" value="PRIVATE_PHONE">
        <input type="hidden" name="token" value="PRIVATE_TOKEN">
        <script>var secret="SCRIPT_UNRELATED"; function checkPublic(){}</script>
        <a href="trip.cfm?id=11">Dated tour</a>'''
        d=structure(html,'https://dalahoo.com/')
        self.assertEqual(len(d['tables']),1)
        self.assertEqual(d['tables'][0]['rows'][0][0]['rowspan'],'2')
        self.assertEqual(d['tables'][0]['rows'][0][1]['colspan'],'2')
        self.assertEqual(d['script_functions'],['checkPublic'])
        self.assertEqual(d['controls'],[{'tag':'input','type':None,'id':None,'name':'tel','text':''}])
        for private in ('BANK_UNRELATED','CUSTOMER_UNRELATED','REVIEW_UNRELATED','SECRET_VALUE',
                        'PRIVATE_PHONE','PRIVATE_TOKEN','SCRIPT_UNRELATED'):
            self.assertNotIn(private,str(d))

    def test_retained_heading_and_link_count_caps(self):
        d=structure('<h1>Tour</h1>'*140+'<a href="trip.cfm?id=1">Tour</a>'*4100,'https://dalahoo.com/')
        self.assertEqual(len(d['headings']),120)
        self.assertEqual(len(d['links']),4000)
        self.assertEqual(d['link_count'],4100)


if __name__ == '__main__':
    unittest.main()
