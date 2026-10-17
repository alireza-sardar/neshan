"""Repository unit contract; these checks never modify the live user units."""

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


class RefreshTimerTests(unittest.TestCase):
    def test_reboot_safe_six_hour_schedule_and_single_instance_script(self):
        timer = (ROOT / 'systemd/neshan-tour-refresh.timer').read_text()
        service = (ROOT / 'systemd/neshan-tour-refresh.service').read_text()
        script = (ROOT / 'scripts/refresh_telegram_tours.py').read_text()
        self.assertIn('OnBootSec=5min', timer)
        self.assertIn('OnCalendar=*-*-* 00/6:00:00', timer)
        self.assertIn('Persistent=true', timer)
        self.assertIn('RandomizedDelaySec=2min', timer)
        self.assertNotIn('OnActiveSec=', timer)
        self.assertNotIn('OnUnitActiveSec=', timer)
        for agency in ('Tahagasht', 'Arand', 'Dalahoo', 'Narvan'):
            self.assertIn(agency, timer)
            self.assertIn(agency, service)
        self.assertIn('Environment=ARAND_TOURS_ENABLED=1', service)
        self.assertIn('Environment=NARVAN_TOURS_ENABLED=1', service)
        self.assertIn('scripts/refresh_telegram_tours.py', service)
        self.assertIn('fcntl.LOCK_EX | fcntl.LOCK_NB', script)


if __name__ == '__main__':
    unittest.main()
