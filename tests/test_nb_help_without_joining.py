import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_help_without_joining import compare, GOAL, MODES, SLOTS


def next_ids(row):
    return [step['id'] for step in row['next']]


class HelpWithoutJoiningTests(unittest.TestCase):
    def test_real_paths_differ_under_same_player_goal(self):
        expected = {
            'masters': (['ask_masters'], ['ask_hakon'], ['clarify']),
            'farm': (['ask_sagitta', 'decline'], ['ask_for_errand'], []),
            'water': (['follow_lucia', 'farm'], ['camp'], []),
        }
        for slot, ids in expected.items():
            rows = [compare(slot, mode) for mode in MODES]
            self.assertEqual(ids, tuple(map(next_ids, rows)))
            self.assertEqual({GOAL}, {row['player_goal'] for row in rows})
            self.assertEqual(3, len({row['reply'] for row in rows}))

    def test_replaying_or_reordering_does_not_inherit_choices(self):
        first = [compare(slot, 'unconfirmed') for slot in SLOTS]
        for slot in reversed(SLOTS):
            compare(slot, 'continue')
            compare(slot, 'step_back')
        self.assertEqual(first, [compare(slot, 'unconfirmed') for slot in SLOTS])
        for row in first:
            for field in ('membership_changed', 'quest_progress_changed', 'native_verified', 'game_actions'):
                self.assertIs(row[field], False)

    def test_actual_cli_has_nine_rows_and_text(self):
        cli = str(Path(__file__).resolve().parents[1] / 'tools' / 'nb_help_without_joining.py')
        rows = json.loads(subprocess.check_output([sys.executable, '-B', cli, '--json']))
        self.assertEqual(set((slot, mode) for slot in SLOTS for mode in MODES),
                         set((row['slot'], row['mode']) for row in rows))
        text = subprocess.check_output([sys.executable, '-B', cli, '--scene', 'water',
                                        '--choice', 'step_back'], text=True)
        self.assertIn('проверить направление горного лагеря', text)
        self.assertNotIn('Городские мастера /', text)
