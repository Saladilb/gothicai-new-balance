from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_ordinary_aid import OrdinaryAid,AIDS

class OrdinaryAidTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=OrdinaryAid(self.auth); self.i=0
        self.b.load(1,'one',authority=self.auth)
    def enter(self,actor,epoch=1):
        self.i+=1
        return self.b.observe(Scope(epoch,self.i,self.i,actor),AIDS[actor].zone,authority=self.auth)
    def accept(self,turn,grant,out=None,in_=None,authority=None):
        a=AIDS[turn.actor]
        return self.b.receipt(turn,grant,outgoing=a.costs if out is None else out,
                              incoming=a.yields if in_ is None else in_,authority=authority or self.auth)

    def test_cli_every_role_refusal_does_not_close_normal_path(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_ordinary_aid.py'
        for npc in AIDS:
            rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--npc',npc],text=True,
                                           capture_output=True,check=True,timeout=5).stdout)
            self.assertEqual([r['result'] for r in rows],['check_condition','offer_possible',
                             'declined_open','await_receipt','receipt_already_recorded'])
            self.assertEqual([r['tracked_transfer'] for r in rows],[False,False,False,False,True])
            self.assertTrue(all(not(r['native_verified'] or r['game_actions'] or r['quest_progress_changed']) for r in rows))

    def test_edda_requires_both_sides_in_one_receipt_and_replay_is_rejected(self):
        t=self.enter('edda')
        self.assertIsNone(self.b.choose(t,True,authority=self.auth))
        self.assertEqual(self.b.ask(t,'Вот рыба, давай суп')['result'],'clarify')
        self.assertTrue(self.b.status(t,event=AIDS['edda'].condition,authority=self.auth))
        r=self.b.choose(t,True,authority=self.auth)
        self.assertIs(r,self.b.choose(t,True,authority=self.auth))
        self.assertFalse(self.accept(t,r,out=()))
        self.assertFalse(self.accept(t,r,in_=('fish_soup',True)))
        self.assertFalse(self.accept(t,replace(r)))
        self.assertFalse(self.accept(t,r,authority=object()))
        self.assertTrue(self.accept(t,r))
        self.assertFalse(self.accept(t,r))
        new=self.enter('edda')
        self.assertTrue(self.b.status(new,event=AIDS['edda'].condition,authority=self.auth))
        self.assertIsNone(self.b.choose(new,True,authority=self.auth))

    def test_cross_npc_and_reload_cannot_turn_offer_into_another_transfer(self):
        t=self.enter('hilda')
        self.assertFalse(self.b.status(t,event=AIDS['sagitta'].condition,authority=self.auth))
        self.b.status(t,event=AIDS['hilda'].condition,authority=self.auth)
        offer=self.b.choose(t,True,authority=self.auth)
        other=self.enter('sagitta')
        self.assertFalse(self.accept(other,offer))
        self.assertFalse(self.accept(t,offer))
        self.b.status(other,event=AIDS['sagitta'].condition,authority=self.auth)
        settled=self.b.choose(other,True,authority=self.auth)
        self.assertTrue(self.accept(other,settled))
        self.assertTrue(self.b.load(2,'one',authority=self.auth))
        self.assertEqual(self.b.ask(other)['result'],'stale')
        same=self.enter('sagitta',epoch=2)
        self.assertEqual(self.b.ask(same)['result'],'receipt_already_recorded')
        self.assertFalse(self.accept(same,settled))
        self.assertTrue(self.b.load(3,'different',authority=self.auth))
        different=self.enter('sagitta',epoch=3)
        self.assertEqual(self.b.ask(different)['result'],'check_condition')
