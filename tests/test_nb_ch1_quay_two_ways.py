import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_ch1_quay_two_ways import replay


class ChapterOneQuayTests(unittest.TestCase):
    def test_explicit_early_choice_changes_actual_path_to_same_terminal(self):
        help_ = replay('help')
        plain = replay('ordinary')
        self.assertEqual(help_['gate'],plain['gate'])
        self.assertEqual(help_['reached'],plain['reached'])
        self.assertEqual(help_['reached'],'reached_quay')
        self.assertNotEqual(help_['route'],plain['route'])
        self.assertEqual(plain['route'], ['рынок','пристань'])
        self.assertTrue(help_['aide_available'])
        self.assertFalse(plain['aide_available'])
        for r in (help_,plain):
            self.assertTrue(r['ordinary_available'] and r['firsthand_had'])
            self.assertFalse(r['native_verified'] or r['game_actions'] or r['engine_changed'] or r['live_ready'])

    def test_letter_only_does_not_transfer_private_observation_or_block_market(self):
        trace = replay('deliver_only')
        self.assertTrue(trace['letter_delivered'])
        self.assertFalse(trace['aide_available'])
        self.assertEqual(trace['route'], replay('ordinary')['route'])
        self.assertEqual(trace['reached'],'reached_quay')

    def test_actual_cli_has_distinct_executed_paths_not_two_reply_cards(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_ch1_quay_two_ways.py'
        command = [sys.executable,'-B',str(script)]
        actual = json.loads(subprocess.check_output([*command,'--json']))
        self.assertEqual(actual,[json.loads(json.dumps(replay(k))) for k in ('help','ordinary')])
        self.assertIn('fixture_action',[c['stage'] for c in actual[0]['checkpoints']])
        self.assertNotIn('fixture_action',[c['stage'] for c in actual[1]['checkpoints']])
        helper = subprocess.check_output(command,text=True)
        self.assertIn('не карта New Balance',helper)
        self.assertIn('проектная сцена помощника',helper)
