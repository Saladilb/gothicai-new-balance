from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_harbor_food_choice import HarborFood, play


class HarborFoodTests(unittest.TestCase):
    def test_two_executed_paths_change_actual_fixture_bag_differently(self):
        cooked = play('cook')
        tavern = play('tavern')
        self.assertEqual(cooked[-2]['bag'], {'fish': 1, 'fish_soup': 0})
        self.assertEqual(cooked[-1]['bag'], {'fish': 0, 'fish_soup': 1})
        self.assertEqual(tavern[-1]['bag'], {'fish': 1, 'fish_soup': 0})
        self.assertEqual(tavern[-1]['result'], 'tavern_food_question')
        self.assertEqual(play('no_fish')[-1]['result'], 'tavern_food_question')

    def test_tavern_never_learns_player_bag_or_previous_kitchen_choice(self):
        def npc_only(row):
            return {k: v for k, v in row.items() if k != 'bag'}

        direct = play('tavern')[-1]
        no_fish = play('no_fish')[-1]
        reserved, = [r for r in play('come_back') if r['result'] == 'tavern_food_question']
        self.assertNotEqual(no_fish['bag'], direct['bag'])
        self.assertEqual(npc_only(no_fish), npc_only(direct))
        self.assertEqual(npc_only(direct), npc_only(reserved))
        self.assertNotIn('Эдд', direct['text'])
        self.assertEqual(play('tavern')[-1], direct)

    def test_no_stale_purchase_then_fresh_return_and_retry(self):
        for path, error in (('come_back', 'old_receipt_refused'), ('retry', 'incomplete_receipt_refused')):
            rows = play(path)
            row, = [r for r in rows if r['result'] == error]
            self.assertEqual(row['bag'], {'fish': 1, 'fish_soup': 0})
            self.assertEqual(rows[-1]['bag'], {'fish': 0, 'fish_soup': 1})

    def test_foreign_observer_copied_receipt_and_tavern_cannot_spend(self):
        observer = object()
        bench = HarborFood(observer, fish_seen=True)
        t = bench.visit('edda')
        grant = bench.choose_cooking(t)
        out = dict(outgoing=('fish', 1), incoming=('fish_soup', 1))
        self.assertFalse(bench.receipt(t, grant, observer=object(), **out))
        self.assertFalse(bench.receipt(t, replace(grant), observer=observer, **out))
        tavern = bench.visit('coragon')
        self.assertFalse(bench.receipt(tavern, grant, observer=observer, **out))
        self.assertFalse(bench.receipt(t, grant, observer=observer, **out))
        new = bench.visit('edda')
        new_grant = bench.choose_cooking(new)
        self.assertTrue(bench.receipt(new, new_grant, observer=observer, **out))
        self.assertFalse(bench.receipt(new, new_grant, observer=observer, **out))
        self.assertEqual(bench.bag(), {'fish': 0, 'fish_soup': 1})

    def test_cli_no_native_purchase(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_harbor_food_choice.py'
        rows = json.loads(subprocess.check_output([sys.executable, '-B', str(script),
                                                   '--path', 'come_back', '--json']))
        for row in rows:
            for field in ('game_actions', 'native_verified', 'quest_progress_changed', 'live_purchase'):
                self.assertIs(row[field], False)
