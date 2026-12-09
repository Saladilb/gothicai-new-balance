from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_voyage_transition import Voyage,SEATS,CONDITIONS

class VoyageTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=Voyage(self.auth); self.i=0
        self.b.load(1,'one',authority=self.auth)
    def enter(self,actor,epoch=1):
        self.i+=1
        _,zone,chapter,_=SEATS[actor]
        return self.b.observe(Scope(epoch,self.i,self.i,actor),zone,chapter,authority=self.auth)
    def pick(self,actor):
        c=self.enter(actor)
        self.assertTrue(self.b.terms(c,CONDITIONS[actor],authority=self.auth))
        self.assertTrue(self.b.consent(c,True,authority=self.auth))
        self.assertTrue(self.b.select(c,True,authority=self.auth))
        return c
    def board(self,g,captain='jack',**overrides):
        kwargs=dict(captain_present=True,crew_checked=True,ship_checked=True,authority=self.auth)
        return self.b.witness_quay(g,captain,**(kwargs|overrides))

    def test_cli_distinct_candidate_plans_and_four_late_stages(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_voyage_transition.py'
        expected=dict(declined='needs_captain',selected='needs_quay_checks',quay='quay_ready_not_departed',
                      arrived='arrived_not_finished')
        first={}
        for c in CONDITIONS:
            for mode,end in expected.items():
                rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--captain',c,'--mode',mode],
                                               text=True,capture_output=True,check=True,timeout=10).stdout)
                first[c]=rows[0]['text']
                self.assertEqual(rows[-1]['result'],end)
                self.assertEqual(rows[-1]['chapter'],6 if mode=='arrived' else 5)
                self.assertTrue(all(not (r['game_actions'] or r['native_verified'] or r['quest_progress_changed']) for r in rows))
        self.assertNotEqual(first['jack'],first['jorgen'])

    def test_candidate_choice_presence_and_crew_are_separate(self):
        c=self.enter('jack')
        self.assertFalse(self.b.select(c,True,authority=self.auth))
        self.assertFalse(self.b.terms(c,CONDITIONS['jorgen'],authority=self.auth))
        self.assertTrue(self.b.terms(c,CONDITIONS['jack'],authority=self.auth))
        self.assertFalse(self.b.select(c,True,authority=self.auth))
        self.assertTrue(self.b.consent(c,True,authority=self.auth))
        self.assertTrue(self.b.select(c,True,authority=self.auth))
        self.assertEqual(self.b.ask(c,'Мы уже отплыли')['result'],'clarify')
        g=self.enter('girion')
        for k in ('captain_present','crew_checked','ship_checked'):
            self.assertIsNone(self.board(g,**{k:False}))
        self.assertIsNone(self.board(g,'jorgen'))
        r=self.board(g)
        self.assertIsNotNone(r)
        self.assertEqual(self.b.ask(g)['result'],'quay_ready_not_departed')

    def test_choice_replacement_retraction_and_stale_arrival_are_rejected(self):
        self.pick('jack')
        g=self.enter('girion')
        old=self.board(g)
        self.pick('jorgen')
        self.assertFalse(self.b.arrival(g,old,'irdorath_ship',20,authority=self.auth))
        j=self.enter('jorgen')
        self.assertTrue(self.b.consent(j,False,authority=self.auth))
        g=self.enter('girion')
        self.assertEqual(self.b.ask(g)['result'],'needs_captain')
        self.assertIsNone(self.board(g,'jorgen'))
        self.pick('jack')
        g=self.enter('girion'); r=self.board(g)
        self.assertFalse(self.b.arrival(g,replace(r),'irdorath_ship',20,authority=self.auth))
        self.assertFalse(self.b.arrival(g,r,'another_island',20,authority=self.auth))
        self.assertTrue(self.b.load(2,'other-save',authority=self.auth))
        self.assertFalse(self.b.arrival(g,r,'irdorath_ship',20,authority=self.auth))
        self.assertIsNone(self.enter('girion_irdorath',epoch=2))
