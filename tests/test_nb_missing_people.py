import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_missing_people import Investigation, NODES, walkthrough

class MissingPeopleTest(unittest.TestCase):
    def test_distinct_choices_open_distinct_playable_next_scenes(self):
        p = Path(__file__).resolve().parents[1]/'tools'/'nb_missing_people.py'
        choices={}
        for path in ('witness','statement','document','unpresented'):
            rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--path',path],check=True,
                                           capture_output=True,timeout=5).stdout)
            report=next(row for row in rows if row['node']=='report')
            choices[path]=tuple(report['options'])
            self.assertTrue(all(not (row['native_verified'] or row['game_actions'] or row['quest_progress_changed']) for row in rows))
            for current,following in zip(rows,rows[1:]):
                self.assertIn(following['node'],current['options'])
        self.assertEqual(len(set(choices.values())),4)
        self.assertIn('follow_lucia', choices['witness'])
        self.assertIn('verify_destination', choices['document'])
        self.assertEqual(choices['unpresented'], ())
        self.assertNotIn('verify_destination',choices['statement'])

    def test_own_testimony_cannot_be_forged_and_old_scope_cannot_navigate(self):
        auth=object(); b=Investigation(auth); b.load(1,authority=auth)
        ask=b.observe(Scope(1,1,1,'vatras'),'khorinis_temple',authority=auth)
        self.assertFalse(b.evidence(ask,'vatras_saw_note',authority=auth))
        self.assertTrue(b.advance(ask,'witness'))
        self.assertFalse(b.advance(ask,'farm'))
        own=b.observe(Scope(1,2,2,'elvrich'),'bandit_forest',authority=auth)
        self.assertFalse(b.advance(own,'report'))
        self.assertFalse(b.evidence(own,'elvrich_testimony',authority=object()))
        self.assertTrue(b.evidence(own,'elvrich_testimony',authority=auth))
        self.assertFalse(b.advance(own,'verify_destination'))
        self.assertTrue(b.advance(own,'report'))
        take=b.observe(Scope(1,3,3,'vatras'),'khorinis_temple',authority=auth)
        self.assertFalse(b.evidence(take,'vatras_saw_note',authority=auth))
        self.assertIn('follow_lucia',b.inspect(take)['options'])
        b.load(2,authority=auth)
        self.assertFalse(b.advance(take,'follow_lucia'))
        self.assertIsNone(b.observe(Scope(1,4,4,'vatras'),'khorinis_temple',authority=auth))

    def test_document_access_observation_is_separate_from_statement(self):
        for path,expected in [('statement',False),('unpresented',False),('document',True)]:
            v=next(r for r in walkthrough(path) if r['node']=='report')
            self.assertEqual('verify_destination' in v['options'],expected)
            self.assertIn('не',v['text'])
