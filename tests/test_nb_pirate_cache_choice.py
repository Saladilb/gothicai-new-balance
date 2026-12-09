from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_pirate_cache_choice import CacheCase, Scope, SEATS

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_pirate_cache_choice.py'

class PirateCaseTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=CacheCase(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))

    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],2,observer=self.obs))
        return s

    def test_samuel_hint_is_not_evidence_and_does_not_spread_automatically(self):
        f=self.go('francis'); before=self.b.talk(f)
        s=self.go('samuel'); lead=self.b.talk(s,'ask_for_lead')
        self.assertIn('inspect_canyon_if_you_choose',lead['options'])
        f=self.go('francis')
        current=self.b.talk(f,player_words='У меня есть книга.')
        self.assertEqual(current['text'],before['text'])
        self.assertEqual(current['code'],before['code'])
        self.assertIn('repeat_hint',current['options'])
        self.assertEqual(self.b.talk(f,'repeat_hint')['code'],'rumor_is_not_evidence')
        self.assertEqual(self.b.talk(f,'show_ledger')['code'],'refused')
        self.assertEqual(self.b.talk(f,'ask_about_entries')['code'],'refused')

    def test_scope_and_private_vs_shown(self):
        c=self.go('cache')
        self.assertFalse(self.b.observe_ledger(replace(c),observer=self.obs))
        self.assertFalse(self.b.observe_ledger(c,observer=object()))
        self.assertTrue(self.b.observe_ledger(c,observer=self.obs))
        self.assertFalse(self.b.observe_ledger(c,observer=self.obs))
        f=self.go('francis')
        self.assertFalse(self.b.observe_ledger(c,observer=self.obs))
        self.assertNotIn('ask_about_entries',self.b.talk(f,'keep_private')['options'])
        self.assertNotIn('ask_about_entries',self.b.talk(f,'ask_about_entries')['options'])
        self.assertIn('ask_about_entries',self.b.talk(f,'show_ledger')['options'])
        self.assertEqual(self.b.talk(f,'ask_about_entries')['code'],'entries_disputed')
        self.assertEqual(self.b.talk(f,'leave_without_agreement')['code'],'left_without_agreement')
        self.assertEqual(self.b.talk(f,'ask_about_entries')['code'],'closed')
        fresh=self.go('francis')
        self.assertEqual(self.b.talk(fresh,'ask_about_entries')['code'],'can_show')

    def test_wrong_chapter_and_reload(self):
        c=self.go('cache')
        self.assertTrue(self.b.observe_ledger(c,observer=self.obs))
        f=self.go('francis')
        self.b.talk(f,'show_ledger')
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(f)['code'],'stale')
        new=Scope(2,1,1,'francis')
        self.assertFalse(self.b.observe(new,SEATS['francis'],3,observer=self.obs))
        self.assertTrue(self.b.observe(new,SEATS['francis'],2,observer=self.obs))
        self.assertFalse(self.b.observe_ledger(new,observer=self.obs))
        self.assertEqual(self.b.talk(new,'ask_about_entries')['code'],'refused')

    def test_seven_real_cli_paths(self):
        choices={'leave':'refused','rumor':'rumor_is_not_evidence','empty':'no_ledger_observed',
                 'keep':'withheld','show':'entries_disputed','self_found':'entries_disputed','reload':'stale'}
        for path,goal in choices.items():
            with self.subTest(path=path):
                data=subprocess.check_output([sys.executable,'-B',str(CLI),'--path',path],text=True)
                rows=[json.loads(line) for line in data.splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                if path=='self_found':
                    self.assertNotIn('samuel',[r['actor'] for r in rows])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['transfers_item'] for r in rows))
