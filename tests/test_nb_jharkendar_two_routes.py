import json
from pathlib import Path
import subprocess
import sys
import unittest


class TwoRoutesTests(unittest.TestCase):
    def test_two_routes_three_outcomes(self):
        cli = Path(__file__).resolve().parents[1] / 'tools' / 'nb_jharkendar_two_routes.py'
        for route in ('historian', 'threshold'):
            for outcome in ('claim', 'observed', 'reload'):
                with self.subTest(route=route, outcome=outcome):
                    rows = json.loads(subprocess.check_output(
                        [sys.executable, '-B', str(cli), '--route', route, '--outcome', outcome, '--json'],
                        text=True, timeout=5))
                    prep = [r['code'] for r in rows if r['stage'] == 'preparation']
                    home = [r['result'] for r in rows if r['stage'] == 'return']
                    self.assertEqual('clarified_question' in prep, route == 'historian')
                    self.assertEqual('not_verified_cause' in prep, route == 'threshold')
                    self.assertEqual(home[:2], ['clarify', 'seek_account'])
                    for r in rows:
                        self.assertFalse(any(r.get(k, False) for k in
                                             ('native_verified', 'game_actions', 'engine_changed', 'grants_access')))
                    if outcome == 'claim':
                        self.assertEqual(home[-1], 'needs_safe_departure')
                        self.assertNotIn('patrick_home', home)
                    else:
                        self.assertEqual(home[2:9], ['raven_outcome_only', 'left_not_arrived',
                            'needs_home_witness', 'cord_needs_own_witness', 'patrick_home',
                            'cord_own_witness', 'needs_home_witness'])
                        if outcome == 'reload':
                            self.assertEqual(home[-1], 'seek_account')
