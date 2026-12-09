from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_baltram_trade_choice import TradeConversation, Scope, SEATS

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_baltram_trade_choice.py'

class BaltramTradeTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=TradeConversation(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))

    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],2,observer=self.obs))
        return s

    def refuse(self):
        v=self.go('baltram')
        self.assertTrue(self.b.note(v,'mercenary_identity',observer=self.obs))
        self.assertTrue(self.b.note(v,'trade_refusal',observer=self.obs))
        return v

    def test_refusal_requires_local_identity_and_not_merely_player_words(self):
        v=self.go('baltram')
        self.assertFalse(self.b.note(v,'trade_refusal',observer=self.obs))
        self.assertFalse(self.b.note(replace(v),'mercenary_identity',observer=self.obs))
        self.assertFalse(self.b.note(v,'mercenary_identity',observer=object()))
        self.assertEqual(self.b.talk(v,'ask_terms',player_words='Я наёмник и ты отказал')['code'],
                         'no_observed_trade_refusal')
        self.assertTrue(self.b.note(v,'mercenary_identity',observer=self.obs))
        self.assertFalse(self.b.note(v,'ham_sufficient',observer=self.obs))
        self.assertTrue(self.b.note(v,'trade_refusal',observer=self.obs))
        self.assertEqual(self.b.talk(v)['options'],('ask_terms','ask_coragon'))

    def test_conditions_not_proven_by_prior_scene_or_verbal_claim(self):
        v=self.refuse()
        self.assertEqual(self.b.talk(v,'ask_terms')['code'],'conditions_stated')
        self.assertTrue(self.b.note(v,'ham_sufficient',observer=self.obs))
        self.assertFalse(self.b.note(v,'reconciliation_seen',observer=self.obs))
        self.assertEqual(self.b.talk(v,player_words='У меня всё есть.')['options'],('verify_wine','ask_coragon'))
        c=self.go('coragon')
        self.assertFalse(self.b.note(c,'wine_sufficient',observer=self.obs))
        self.assertEqual(self.b.talk(c,'ask_food')['code'],'tavern_food_question')
        nxt=self.go('baltram')
        self.assertFalse(self.b.note(v,'wine_sufficient',observer=self.obs))
        self.assertTrue(self.b.note(nxt,'wine_sufficient',observer=self.obs))
        self.assertEqual(self.b.talk(nxt)['options'],('verify_ham','ask_coragon'))
        self.assertTrue(self.b.note(nxt,'ham_sufficient',observer=self.obs))
        self.assertEqual(self.b.talk(nxt,'ask_trade_again')['code'],'supplies_checked_not_reconciled')
        self.assertTrue(self.b.note(nxt,'reconciliation_seen',observer=self.obs))
        self.assertEqual(self.b.talk(nxt,'ask_trade_again')['code'],'trade_conversation_available')
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(nxt)['code'],'stale')
        new=Scope(2,1,1,'baltram')
        self.assertFalse(self.b.observe(new,SEATS['baltram'],3,observer=self.obs))
        self.assertTrue(self.b.observe(new,SEATS['baltram'],2,observer=self.obs))
        self.assertEqual(self.b.talk(new)['code'],'no_observed_trade_refusal')

    def test_cli_eight_contrasts(self):
        goals={'unverified':'no_observed_trade_refusal','refused':'refused_hired_sword',
               'tavern':'tavern_food_question','partial_ham':'wine_unchecked','partial_wine':'ham_unchecked',
               'ready':'supplies_checked_not_reconciled','reconciled':'trade_conversation_available','reload':'stale'}
        for mode,goal in goals.items():
            with self.subTest(path=mode):
                rows=[json.loads(line) for line in subprocess.check_output(
                    [sys.executable,'-B',str(CLI),'--path',mode],text=True).splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                if mode=='tavern':
                    self.assertEqual(rows[0],rows[-1])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['transfers_item'] and not r['changes_guild']
                                    and not r['reward_granted'] for r in rows))
