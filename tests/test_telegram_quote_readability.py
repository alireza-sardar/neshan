"""Execute the actual quote datetime helper without needing a browser session."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipUnless(shutil.which('node'), 'Node is needed to execute the frontend formatter')
class QuoteDatetimeTests(unittest.TestCase):
    def format(self, values, timezone):
        source = (ROOT / 'telegram_web/assets/tours.js').read_text()
        # The formatter precedes all DOM-dependent helpers; execute that exact code.
        prefix = source.split('  function duration(value)', 1)[0]
        script = prefix + '\nprocess.stdout.write(JSON.stringify(' + json.dumps(values) + '.map(args=>quoteDateTime(...args))));})();'
        result = subprocess.run([shutil.which('node'), '-e', script], env={'TZ': timezone},
                                capture_output=True, text=True, check=True, timeout=10)
        return [s.translate(dict.fromkeys(map(ord, '\u2066\u2067\u2068\u2069'))) for s in json.loads(result.stdout)]

    def test_source_wall_clocks_and_tehran_expiry_are_browser_zone_independent(self):
        values = [['2026-10-14T18:00:00', False], ['2026-10-14T20:25:00', False],
                  ['2026-10-14T21:00:00Z', True], ['2026-10-14T23:15:00+03:00', False]]
        expected = ['۲۲ مهر ۱۴۰۵، ساعت ۱۸:۰۰', '۲۲ مهر ۱۴۰۵، ساعت ۲۰:۲۵',
                    '۲۳ مهر ۱۴۰۵، ساعت ۰۰:۳۰ (تهران)', '۲۲ مهر ۱۴۰۵، ساعت ۲۳:۱۵ (UTC+۰۳:۰۰)']
        for zone in ['UTC', 'America/Los_Angeles', 'Pacific/Kiritimati']:
            with self.subTest(zone=zone):
                self.assertEqual(self.format(values, zone), expected)

    def test_invalid_missing_and_noninstant_expiry_are_omitted(self):
        values = [[v, False] for v in [None, '', 'undefined', 'null', 'not-a-date',
                  '2026-02-30T10:00:00', '2026-10-14T24:00:00', '2026-10-14T10:60:00',
                  '2026-10-14T10:00:99', '2026-10-14T10:00:00+25:00', '2026-10-14', 123]]
        values.append(['2026-10-14T18:00:00', True])
        self.assertEqual(self.format(values, 'UTC'), [''] * len(values))

    def test_midnight_fractional_seconds_and_negative_offsets(self):
        values = [['2026-10-14T00:00:00.123', False], ['2026-10-14T08:30', False],
                  ['2026-10-14T08:30:00-04:00', False], ['2026-10-14T08:30:00Z', False]]
        self.assertEqual(self.format(values, 'America/Los_Angeles'),
                         ['۲۲ مهر ۱۴۰۵، ساعت ۰۰:۰۰', '۲۲ مهر ۱۴۰۵، ساعت ۰۸:۳۰',
                          '۲۲ مهر ۱۴۰۵، ساعت ۰۸:۳۰ (UTC-۰۴:۰۰)', '۲۲ مهر ۱۴۰۵، ساعت ۰۸:۳۰ (UTC)'])

    def test_query_date_only_mode_never_shifts_a_day(self):
        values = [['2026-10-14', False, True], ['2026-10-17', False, True],
                  ['2026-02-30', False, True], ['not-a-date', False, True]]
        for zone in ['America/Los_Angeles', 'Pacific/Kiritimati']:
            self.assertEqual(self.format(values, zone), ['۲۲ مهر ۱۴۰۵', '۲۵ مهر ۱۴۰۵', '', ''])
