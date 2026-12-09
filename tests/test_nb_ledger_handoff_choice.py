from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_ledger_handoff_choice import LedgerHandoff, ITEM, Receipt, Scope, SEATS

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_ledger_handoff_choice.py'

class LedgerHandoffTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=LedgerHandoff(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))
    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],1,observer=self.obs))
        return s

    def test_choice_wrong_receipt_and_then_one_valid_action(self):
        a=self.go('hanna')
        self.assertEqual(self.b.talk(a,'show',player_words='Книга уже у тебя.')['code'],'no_custody')
        self.assertIsNone(self.b.select(a))
        self.assertFalse(self.b.observe_existing_book(a,ITEM,observer=object()))
        self.assertTrue(self.b.observe_existing_book(a,ITEM,observer=self.obs))
        self.assertIsNone(self.b.select(a))
        self.assertEqual(self.b.talk(a,'show')['code'],'hanna_show_only')
        t=self.b.select(a)
        self.assertIsNotNone(t)
        self.assertEqual(self.b.owner,'hero')
        r=Receipt(t,ITEM,'hero','hanna',1,1)
        for bad in (replace(r,ticket=replace(t)),replace(r,next='thorben'),replace(r,item='another'),
                    replace(r,outgoing=True),replace(r,incoming=2)):
            self.assertFalse(self.b.confirm(a,bad,observer=self.obs))
            self.assertEqual(self.b.owner,'hero')
            self.assertEqual(self.b.talk(a)['code'],'pending')
        self.assertFalse(self.b.confirm(a,r,observer=object()))
        self.assertTrue(self.b.confirm(a,r,observer=self.obs))
        self.assertFalse(self.b.confirm(a,r,observer=self.obs))
        self.assertEqual(self.b.talk(a)['options'],('ask_why_keep_it','leave'))
        second=self.go('thorben')
        self.assertFalse(self.b.observe_existing_book(second,ITEM,observer=self.obs))
        self.assertEqual(self.b.owner,'hanna')
        self.assertEqual(self.b.talk(second)['code'],'no_custody')
        self.assertNotIn('Ханна',self.b.talk(second)['text'])

    def test_withdraw_revokes_ticket_then_fresh_second_recipient(self):
        a=self.go('hanna')
        self.assertTrue(self.b.observe_existing_book(a,ITEM,observer=self.obs))
        self.b.talk(a,'show'); t=self.b.select(a)
        r=Receipt(t,ITEM,'hero','hanna',1,1)
        self.assertEqual(self.b.talk(a,'keep')['code'],'kept')
        self.assertFalse(self.b.confirm(a,r,observer=self.obs))
        b=self.go('thorben')
        self.b.talk(b,'show'); fresh=self.b.select(b)
        self.assertFalse(self.b.confirm(b,r,observer=self.obs))
        self.assertTrue(self.b.confirm(b,Receipt(fresh,ITEM,'hero','thorben',1,1),observer=self.obs))
        self.assertEqual(self.b.talk(b,'ask_why_it_matters')['code'],'thorben_gratitude')
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(b)['code'],'stale')
        self.assertFalse(self.b.confirm(b,Receipt(fresh,ITEM,'hero','thorben',1,1),observer=self.obs))
        new=Scope(2,1,1,'hanna')
        self.assertFalse(self.b.observe(new,SEATS['hanna'],2,observer=self.obs))
        self.assertTrue(self.b.observe(new,SEATS['hanna'],1,observer=self.obs))
        self.assertEqual(self.b.talk(new)['code'],'no_custody')

    def test_cli_eight_contrasts(self):
        goals={'assertion':'no_custody','keep':'kept','pending':'pending','hanna':'hanna_why',
               'thorben':'thorben_gratitude','redirect':'thorben_gratitude','stale':'stale','wrong_receipt':'pending'}
        for mode,goal in goals.items():
            with self.subTest(path=mode):
                rows=[json.loads(line) for line in subprocess.check_output(
                    [sys.executable,'-B',str(CLI),'--path',mode],text=True).splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                self.assertEqual(sum(r['fixture_receipt'] is True for r in rows),
                                 int(mode in {'hanna','thorben','redirect'}))
                if mode=='wrong_receipt':
                    self.assertIs(rows[-1]['fixture_receipt'],False)
                    self.assertEqual(rows[-1]['fixture_holder'],'hero')
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['reward_granted'] and
                                    not r['skill_granted'] for r in rows))
