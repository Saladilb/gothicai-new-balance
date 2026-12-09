import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_missing_people import Investigation, NODES, plan, walkthrough
from nb_scene_slice import Scope


class MissingPeopleMixedTest(unittest.TestCase):
    def active_report(self, path):
        obs = object()
        b = Investigation(obs)
        self.assertTrue(b.load(1,authority=obs))
        steps = plan(path)[:-1]
        for i,(node,facts) in enumerate(steps,1):
            actor,_,zone,_ = NODES[node]
            turn = b.observe(Scope(1,i,i,actor),zone,authority=obs)
            self.assertIsNotNone(turn)
            for fact in facts:
                self.assertTrue(b.evidence(turn,fact,authority=obs))
            if i<len(steps):
                self.assertTrue(b.advance(turn,steps[i][0]))
        return b,turn,obs

    def test_existing_follow_up_survives_private_find_without_leaking_it(self):
        b,t,_ = self.active_report('mixed-private')
        self.assertEqual(b.inspect(t)['options'],['follow_lucia','farm'])
        self.assertNotIn('бумаг',b.inspect(t)['text'])
        self.assertFalse(b.advance(t,'verify_destination'))
        self.assertTrue(b.advance(t,'follow_lucia'))

    def test_same_mixed_snapshot_two_independent_actions(self):
        a,b = (walkthrough(path) for path in ('mixed-lucia','mixed-document'))
        self.assertEqual(a[:-1],b[:-1])
        self.assertEqual(a[-2]['options'],['verify_destination','follow_lucia','farm'])
        self.assertEqual([a[-1]['node'],b[-1]['node']],['follow_lucia','verify_destination'])
        self.assertIn('Вернулись ли они',b[-1]['text'])

    def test_reload_drops_both_old_observations(self):
        b,t,obs = self.active_report('mixed-document')
        self.assertIn('verify_destination',b.inspect(t)['options'])
        self.assertTrue(b.load(2,authority=obs))
        for choice in ('verify_destination','follow_lucia'):
            self.assertFalse(b.advance(t,choice))
        new = b.observe(Scope(2,1,1,'vatras'),NODES['harbor'][2],authority=obs)
        self.assertEqual(b.inspect(new)['options'],['witness','farm'])
        self.assertFalse(b.evidence(new,'vatras_saw_note',authority=obs))

    def test_actual_cli_executes_branch_not_just_output_choices(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_missing_people.py'
        command = [sys.executable,'-B',str(script),'--path']
        for route,target in [('mixed-private','follow_lucia'),('mixed-lucia','follow_lucia'),('mixed-document','verify_destination')]:
            rows = json.loads(subprocess.check_output([*command,route]))
            self.assertEqual(rows[-1]['node'],target)
            self.assertIn(target,rows[-2]['options'])
            self.assertTrue(all(not (row['native_verified'] or row['game_actions'] or row['quest_progress_changed'])
                                for row in rows))
