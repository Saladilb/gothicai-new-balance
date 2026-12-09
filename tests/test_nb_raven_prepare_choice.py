from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_raven_prepare_choice import Preparation, Scope, SEATS

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_raven_prepare_choice.py'
class PreparationTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=Preparation(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))
    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],2,observer=self.obs))
        return s
    def brief(self):
        t=self.go('threshold')
        self.assertTrue(self.b.note(t,'blocked_threshold',observer=self.obs))
        self.assertEqual(self.b.talk(self.go('saturas'),'report_threshold')['code'],'referral')
        self.assertEqual(self.b.talk(self.go('myxir'),'share_brief_at_camp')['code'],'quarhodron_lead')
    def refuse(self):
        q=self.go('quarhodron')
        self.assertTrue(self.b.note(q,'spirit_present',observer=self.obs))
        self.assertEqual(self.b.talk(q,'attempt')['code'],'question_attempted')
        self.assertTrue(self.b.note(q,'reply_refused',observer=self.obs))
        return q

    def test_referral_not_established_by_words_or_mismatched_sender(self):
        s=self.go('saturas')
        self.assertFalse(self.b.note(s,'blocked_threshold',observer=self.obs))
        self.assertEqual(self.b.talk(s,'report_threshold',player_words='Я видел Ворона.')['code'],'seek_firsthand')
        m=self.go('myxir')
        self.assertEqual(self.b.talk(m,'share_brief_at_camp',player_words='Меня послал Сатурас.')['code'],'general_study')
        self.brief()

    def test_refusal_requires_attempt_and_fresh_presence(self):
        self.brief()
        q=self.go('quarhodron')
        self.assertFalse(self.b.note(q,'reply_refused',observer=self.obs))
        self.assertFalse(self.b.note(replace(q),'spirit_present',observer=self.obs))
        self.assertFalse(self.b.note(q,'spirit_present',observer=object()))
        self.assertTrue(self.b.note(q,'spirit_present',observer=self.obs))
        self.b.talk(q,'defer')
        self.assertFalse(self.b.note(q,'reply_refused',observer=self.obs))
        self.assertEqual(self.b.talk(q,player_words='Ты уже отказал')['code'],'question_offer')
        self.b.talk(q,'attempt')
        self.assertTrue(self.b.note(q,'reply_refused',observer=self.obs))
        self.assertFalse(self.b.note(q,'reply_refused',observer=self.obs))
        self.assertEqual(self.b.talk(q)['code'],'refusal_observed')

    def test_choices_change_different_followup_not_permission(self):
        self.brief(); self.refuse()
        s=self.go('saturas')
        self.assertEqual(self.b.talk(s,'review_threshold')['options'],('question_incantation',))
        self.assertEqual(self.b.talk(s,'question_incantation')['code'],'not_verified_cause')
        q=self.go('quarhodron')
        self.assertTrue(self.b.note(q,'spirit_present',observer=self.obs))
        self.assertNotIn('ask_about_question_wording',self.b.talk(q)['options'])
        m=self.go('myxir')
        self.assertEqual(self.b.talk(m,'review_ancient_roles')['options'],('ask_about_question_wording',))
        q=self.go('quarhodron')
        self.assertEqual(self.b.talk(q,'ask_about_question_wording')['code'],'no_observed_speaker')
        self.assertTrue(self.b.note(q,'spirit_present',observer=self.obs))
        row=self.b.talk(q,'ask_about_question_wording')
        self.assertEqual(row['code'],'clarified_question')
        self.assertFalse(row['grants_access'])
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(q)['code'],'stale')

    def test_seven_real_cli_paths(self):
        choices={'rumor':'general_study','pause':'no_guess','claim_only':'question_offer','refused':'refusal_observed',
                 'historian':'clarified_question','threshold':'not_verified_cause','reload':'stale'}
        for path,goal in choices.items():
            with self.subTest(path=path):
                data=subprocess.check_output([sys.executable,'-B',str(CLI),'--path',path],text=True)
                rows=[json.loads(line) for line in data.splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['transfers_item'] and
                                    not r['quest_progress_changed'] for r in rows))
