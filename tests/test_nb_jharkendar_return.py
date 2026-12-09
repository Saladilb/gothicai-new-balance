import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_jharkendar_return import ReturnBench, SEATS
from nb_missing_people import walkthrough as prior_investigation

class ReturnTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=ReturnBench(self.auth); self.i=0
        self.b.load(1,authority=self.auth)
    def visit(self,role,epoch=1,world=None):
        self.i+=1
        return self.b.observe(Scope(epoch,self.i if world is None else world,self.i,role),SEATS[role][1],authority=self.auth)

    def test_cli_four_paths_read_different_returns(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_jharkendar_return.py'
        def run(path): return json.loads(subprocess.run([sys.executable,'-B',str(p),'--path',path],text=True,
                                                         capture_output=True,check=True,timeout=5).stdout)
        rumor,hero,group,patrick=map(run,('rumor','hero_returned','group_home','patrick_home'))
        self.assertEqual({r['region'] for r in rumor},{'jharkendar'})
        self.assertEqual({r['region'] for r in hero},{'jharkendar','mainland'})
        self.assertEqual(hero[2]['result'],'needs_home_witness')
        self.assertEqual(group[2]['result'],'townspeople_home')
        self.assertEqual(group[-1]['result'],'cord_needs_own_witness')
        self.assertEqual(patrick[-1]['result'],'cord_own_witness')
        self.assertTrue(all(not (r['game_actions'] or r['native_verified'] or r['quest_progress_changed'])
                            for rows in (rumor,hero,group,patrick) for r in rows))

    def test_wrong_arrival_issuer_token_and_region_cannot_make_mainland_live(self):
        self.assertIsNone(self.visit('vatras'))
        first=self.visit('saturas')
        self.assertFalse(self.b.observe_arrival(first,'mainland',8,authority=object()))
        self.assertFalse(self.b.observe_arrival(first,'shortcut',8,authority=self.auth))
        remote=self.visit('patrick_remote')
        self.assertFalse(self.b.observe_arrival(first,'mainland',8,authority=self.auth))
        self.assertTrue(self.b.observe_arrival(remote,'mainland',8,authority=self.auth))
        self.assertEqual(self.b.ask(remote)['result'],'stale')
        self.assertIsNone(self.visit('vatras',world=7))
        self.assertEqual(self.b.ask(self.visit('vatras',world=8))['result'],'needs_home_witness')

    def test_source_leads_and_departure_do_not_create_group_arrival(self):
        x=self.visit('saturas')
        self.assertTrue(self.b.note(x,'raven_outcome_observed',authority=self.auth))
        prior=prior_investigation('document')[-1]
        self.assertFalse(self.b.note(x,prior['text'],authority=self.auth))
        self.assertFalse(self.b.note(x,'townspeople_home_observed',authority=self.auth))
        p=self.visit('patrick_remote')
        self.assertTrue(self.b.note(p,'departure_observed',authority=self.auth))
        self.assertEqual(self.b.ask(p)['result'],'left_not_arrived')
        self.assertTrue(self.b.observe_arrival(p,'mainland',8,authority=self.auth))
        v=self.visit('vatras',world=8)
        self.assertEqual(self.b.ask(v,prior['text'])['result'],'clarify')
        self.assertEqual(self.b.ask(v)['result'],'needs_home_witness')
        home=self.visit('patrick_home',world=8)
        self.assertTrue(self.b.note(home,'patrick_home_observed',authority=self.auth))
        self.assertEqual(self.b.ask(self.visit('vatras',world=8))['result'],'needs_home_witness')
        self.assertTrue(self.b.load(2,authority=self.auth))
        self.assertIsNone(self.visit('vatras',epoch=2))
