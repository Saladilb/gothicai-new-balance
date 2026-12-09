import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_scene_slice import Scope
from nb_promise_reactions import PromiseBench, ROLES, OUTCOMES, STATES

class PromiseTests(unittest.TestCase):
    def setUp(self):
        self.a = object()
        self.b = PromiseBench(self.a)
        self.b.load(1, authority=self.a)
        self.i = 0

    def go(self, actor, epoch=1, world=1):
        self.i += 1
        chapter, zone, *_ = ROLES[actor]
        return self.b.observe(Scope(epoch,world,self.i,actor),zone,chapter,authority=self.a)

    def test_cli_has_twelve_distinct_replies_and_no_game_effects(self):
        p = Path(__file__).resolve().parents[1]/'tools'/'nb_promise_reactions.py'
        rows = json.loads(subprocess.run([sys.executable,'-B',str(p)],check=True,capture_output=True,timeout=5).stdout)
        self.assertEqual(len({r['text'] for r in rows}),12)
        self.assertEqual({r['chapter'] for r in rows},{2,5,6})
        self.assertEqual({r['state'] for r in rows},set(STATES))
        self.assertTrue(all(not (r['game_actions'] or r['native_verified'] or r['quest_progress_changed']) for r in rows))

    def test_declining_is_not_breaking_and_proof_cannot_create_promise(self):
        first = self.go('jack')
        self.assertTrue(self.b.choice(first,False,authority=self.a))
        self.assertFalse(self.b.choice(first,True,authority=self.a))
        after = self.go('jack')
        self.assertFalse(self.b.record(after,OUTCOMES['jack'][1],authority=self.a))
        self.assertEqual(self.b.ask(after)['state'],'declined')

    def test_words_same_scene_other_actor_and_outside_authority_cannot_settle(self):
        first = self.go('nefarius')
        self.assertTrue(self.b.choice(first,True,authority=self.a))
        self.assertFalse(self.b.record(first,OUTCOMES['nefarius'][0],authority=self.a))
        self.assertEqual(self.b.ask(first,'Я уже всё отдал.')['state'],'pending')
        other = self.go('jack')
        self.assertFalse(self.b.record(other,OUTCOMES['nefarius'][0],authority=self.a))
        self.assertEqual(self.b.ask(first)['state'],'stale')
        back = self.go('nefarius',world=2)
        self.assertFalse(self.b.record(back,OUTCOMES['nefarius'][0],authority=object()))
        self.assertTrue(self.b.record(back,OUTCOMES['nefarius'][0],authority=self.a))
        self.assertFalse(self.b.record(back,OUTCOMES['nefarius'][1],authority=self.a))
        self.assertEqual(self.b.ask(back)['state'],'kept')

    def test_only_observed_arrival_reveals_pedro_clue_and_reload_wipes(self):
        first = self.go('pedro_irdorath')
        self.b.choice(first,True,authority=self.a)
        before = self.go('pedro_irdorath',world=2)
        self.assertNotIn('факел',self.b.ask(before)['text'])
        self.assertTrue(self.b.record(before,OUTCOMES['pedro_irdorath'][0],authority=self.a))
        self.assertIn('факел',self.b.ask(before)['text'])
        self.assertTrue(self.b.load(2,authority=self.a))
        self.assertIsNone(self.go('pedro_irdorath',epoch=1))
        self.assertEqual(self.b.ask(before)['state'],'stale')
        new = self.go('pedro_irdorath',epoch=2)
        self.assertFalse(self.b.record(new,OUTCOMES['pedro_irdorath'][0],authority=self.a))
        self.assertEqual(self.b.ask(new)['state'],'none')
