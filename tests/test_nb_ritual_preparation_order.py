import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_ritual_preparation_order import play


class RitualPreparationOrderTests(unittest.TestCase):
    def test_selected_order_changes_actual_first_available_action(self):
        forge = play('forge_first')
        mage = play('monastery_first')
        self.assertEqual(forge['first_options'], ['check_arrival'])
        self.assertEqual(mage['first_options'], ['check_eye'])
        self.assertEqual(forge['final_options'], ['check_arrival'])
        self.assertEqual(mage['final_options'], ['check_arrival'])
        self.assertIn('look_for_eye', [r.get('suggestion') for r in mage['rows']])
        self.assertNotIn('look_for_eye', [r.get('suggestion') for r in forge['rows']])

    def test_pause_no_other_task_and_no_completion(self):
        for order, unvisited in (('forge_first', 'Пирокар'), ('monastery_first', 'Беннет')):
            early = play(order, stop_at_first=True)
            continued = play(order)
            self.assertNotIn(unvisited, [r.get('actor') for r in early['rows']])
            self.assertIn(unvisited, [r.get('actor') for r in continued['rows']])
            self.assertEqual(early['rows'][-1]['action'], 'defer_remaining')
            self.assertEqual(early['first_options'], early['final_options'])
            self.assertFalse(early['ritual_completed'])
            self.assertFalse(continued['ritual_completed'])
            self.assertFalse(any(r.get('result') in ('ready_not_completed', 'ritual_confirmed') for r in continued['rows']))

    def test_actual_cli_has_distinct_actions_and_no_authority(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_ritual_preparation_order.py'
        result = json.loads(subprocess.check_output([sys.executable, '-B', str(script),
                                                     '--path', 'monastery_first', '--json']))
        acts = [r['action'] for r in result['rows'] if 'action' in r]
        self.assertLess(acts.index('show_book'), acts.index('confirm_pyrokar'))
        self.assertLess(acts.index('confirm_pyrokar'), acts.index('inspect_setting'))
        for field in ('game_actions', 'native_verified', 'quest_progress_changed'):
            self.assertIs(result[field], False)
