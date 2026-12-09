from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_talbin_engrom_account import HunterAccount, Scope, SEATS

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_talbin_engrom_account.py'
class HunterAccountTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=HunterAccount(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))
    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],4,observer=self.obs))
        return s

    def test_sighting_offer_and_refusal_are_separate(self):
        t=self.go('talbin')
        self.assertEqual(self.b.talk(t,'report_reaction',player_words='Энгром меня прогнал')['code'],'unconfirmed_absence')
        self.assertFalse(self.b.note(replace(t),'camp_absence',observer=self.obs))
        self.assertTrue(self.b.note(t,'camp_absence',observer=self.obs))
        e=self.go('engrom')
        self.assertEqual(self.b.talk(e,'offer_help')['code'],'no_local_contact')
        self.assertTrue(self.b.note(e,'contact_observed',observer=self.obs))
        self.assertFalse(self.b.note(e,'help_refused',observer=self.obs))
        self.assertEqual(self.b.talk(e,'offer_help')['code'],'help_offered')
        self.assertFalse(self.b.note(e,'help_refused',observer=object()))
        self.b.talk(e,'back_off')
        self.assertFalse(self.b.note(e,'help_refused',observer=self.obs))
        t=self.go('talbin')
        self.assertFalse(self.b.note(e,'help_refused',observer=self.obs))
        self.assertNotIn('report_reaction',self.b.talk(t)['options'])
        self.assertEqual(self.b.talk(t,'report_sighting')['code'],'sighting_told')
        self.assertEqual(self.b.talk(t,'ask_talbin_plans')['options'],('check_direct_reaction',))

    def test_observed_private_does_not_change_talbin_until_report(self):
        t=self.go('talbin'); self.assertTrue(self.b.note(t,'camp_absence',observer=self.obs))
        e=self.go('engrom')
        self.assertTrue(self.b.note(e,'contact_observed',observer=self.obs))
        self.b.talk(e,'offer_help')
        self.assertTrue(self.b.note(e,'help_refused',observer=self.obs))
        t=self.go('talbin')
        self.assertIn('report_reaction',self.b.talk(t)['options'])
        self.assertEqual(self.b.talk(t,'leave_open')['code'],'unresolved')
        self.assertNotIn('ask_talbin_plans',self.b.talk(t)['options'])
        self.assertEqual(self.b.talk(t,'report_reaction')['options'],('ask_talbin_plans',))
        result=self.b.talk(t,'ask_talbin_plans')
        self.assertEqual(result['code'],'intention_not_departure')
        self.assertFalse(result['grants_access'])
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(t)['code'],'stale')
        new=Scope(2,1,1,'talbin')
        self.assertFalse(self.b.observe(new,SEATS['talbin'],3,observer=self.obs))
        self.assertTrue(self.b.observe(new,SEATS['talbin'],4,observer=self.obs))
        self.assertEqual(self.b.talk(new,'report_reaction')['code'],'unconfirmed_absence')

    def test_eight_cli_contrasts(self):
        goals={'rumor':'unconfirmed_absence','last_seen':'talbin_limited_account','sighting':'sighting_told',
               'offer_only':'help_offered','back_off':'stepped_back','keep':'unresolved',
               'report':'intention_not_departure','reload':'stale'}
        for mode,goal in goals.items():
            with self.subTest(path=mode):
                rows=[json.loads(line) for line in subprocess.check_output(
                    [sys.executable,'-B',str(CLI),'--path',mode],text=True).splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                if mode not in ('report','reload'):
                    self.assertNotIn('intention_not_departure',[r['code'] for r in rows])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['transfers_item'] and
                                    not r['quest_progress_changed'] for r in rows))
