import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_hagen_expedition_choice import ACTOR, ASSAULT, BOOK, BRIEF, Expedition, ZONE, play
from nb_scene_slice import Scope


class HagenExpeditionChoiceTests(unittest.TestCase):
    def test_two_distinct_interests_do_not_substitute_each_other(self):
        supply = play('supplies')
        conflict = play('recheck')
        ship = play('ship')
        self.assertIn('ask_supplies',supply[0]['options'])
        self.assertNotIn('ask_ship',supply[0]['options'])
        self.assertIn('ask_extra_supplies',conflict[0]['options'])
        self.assertIn('больше припасов',conflict[1]['text'])
        self.assertNotIn('ask_extra_supplies',ship[0]['options'])
        self.assertIn('перевозки руды',ship[1]['text'])
        self.assertFalse(any(row['ship_permission'] for row in supply+conflict+ship))

    def test_same_scene_choice_is_local_and_reversible(self):
        obs = object()
        b = Expedition(obs)
        self.assertTrue(b.load(1,authority=obs))
        t = Scope(1,1,1,ACTOR)
        self.assertFalse(b.visit(t,ZONE,4,authority=obs))
        self.assertTrue(b.visit(t,ZONE,5,authority=obs))
        self.assertFalse(b.note(t,ASSAULT,authority=obs))
        self.assertFalse(b.note(t,BOOK,authority=object()))
        self.assertTrue(b.note(t,BRIEF,authority=obs))
        self.assertTrue(b.note(t,ASSAULT,authority=obs))
        self.assertTrue(b.note(t,BOOK,authority=obs))
        self.assertEqual(b.talk(t,'ask_extra_supplies')['code'],'ask_extra_supplies')
        self.assertEqual(b.talk(t,'hold')['code'],'hold_open')
        self.assertEqual(b.talk(t,'ask_ship')['code'],'ask_ship')
        self.assertTrue(b.load(2,authority=obs))
        self.assertEqual(b.talk(t,'ask_ship')['code'],'stale')

    def test_rumor_and_reload_no_inferred_progress(self):
        for path in ('rumor','reload'):
            rows = play(path)
            self.assertEqual(rows[-1]['code'],'topic_unavailable')
            self.assertFalse(any(r['ship_permission'] or r['game_actions'] for r in rows))

    def test_exact_cli_runs_two_live_fixture_choices(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_hagen_expedition_choice.py'
        result = json.loads(subprocess.check_output([sys.executable,'-B',str(script),'--path','both','--json']))
        self.assertEqual([x['code'] for x in result],
                         ['choose_topic','ask_extra_supplies','ask_ship','hold_open'])
        self.assertFalse(any(r['native_verified'] or r['quest_progress_changed'] for r in result))
