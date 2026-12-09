import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_city_masters_account import Account, SEATS, Visit


class GrittaFollowupTests(unittest.TestCase):
    def setUp(self):
        self.obs = object()
        self.a = Account(self.obs)
        self.assertTrue(self.a.load('bench',1,observer=self.obs))
        self.n = 0

    def go(self, actor, epoch=1, save='bench'):
        self.n += 1
        visit = Visit(save,epoch,self.n,actor,SEATS[actor],1)
        self.assertTrue(self.a.observe(visit,observer=self.obs))
        return visit

    def pay(self, payer):
        self.assertTrue(self.a.payment(self.go('matteo'),payer,observer=self.obs))
        return self.go('gritta')

    def test_explicit_followup_is_real_once_exact_support_is_local(self):
        g = self.pay('hero')
        self.assertEqual(self.a.talk(g,'поговорить о помощи',player_words='Я помог!')['code'],
                         'followup_unavailable')
        self.assertFalse(self.a.heard_matteo(g,'thorben',observer=self.obs))
        self.assertFalse(self.a.heard_matteo(g,'matteo',observer=object()))
        self.assertTrue(self.a.heard_matteo(g,'matteo',observer=self.obs))
        topic, = self.a.talk(g)['topics']
        answer = self.a.talk(g,topic)
        self.assertEqual(answer['code'],'help_followup')
        self.assertIn('Я это помню',answer['text'])
        self.assertEqual(self.a.talk(g,'поговорить о товаре')['code'],'followup_unavailable')
        self.assertFalse(answer['world_changed'] or answer['new_approval'] or answer['native_verified'])

    def test_own_payment_keeps_cloth_discussion_not_credit_to_hero(self):
        g = self.pay('gritta')
        self.assertTrue(self.a.heard_matteo(g,'matteo',observer=self.obs))
        topic, = self.a.talk(g)['topics']
        self.assertEqual(self.a.talk(g,topic)['code'],'goods_followup')
        self.assertEqual(self.a.talk(g,'поговорить о помощи')['code'],'followup_unavailable')
        h = self.go('harad')
        self.assertTrue(self.a.heard_matteo(h,'matteo',observer=self.obs))
        self.assertEqual(self.a.talk(h,topic)['code'],'unknown_choice')
        self.assertEqual(self.a.talk(g,topic)['code'],'outside')
        self.assertTrue(self.a.load('another',2,observer=self.obs))
        g2 = self.go('gritta',2,'another')
        self.assertEqual(self.a.talk(g2,topic)['code'],'followup_unavailable')

    def test_actual_cli_positive_negative_and_no_unasked_effect(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_city_masters_account.py'
        command = [sys.executable,'-B',str(script),'--path']
        for route,topic,code in (('hero_paid','помощь','help_followup'),
                                 ('gritta_paid','товар','goods_followup'),
                                 ('unshared','помощь','followup_unavailable'),
                                 ('reload','помощь','followup_unavailable')):
            with self.subTest(route=route):
                out = subprocess.check_output([*command,route,'--follow-up',topic])
                rows = [json.loads(line) for line in out.splitlines()]
                self.assertEqual(rows[-3]['code'],code)
                without = [json.loads(line) for line in subprocess.check_output([*command,route]).splitlines()]
                self.assertEqual(rows[:-3] + rows[-2:],without)
