from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_lee_crew_choice import LeeCrewConversation, Scope, ZONE

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_lee_crew_choice.py'
class LeeCrewTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=LeeCrewConversation(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))
    def go(self):
        self.i+=1; s=Scope(1,self.i,self.i,'lee')
        self.assertTrue(self.b.observe(s,ZONE,5,observer=self.obs))
        return s
    def brief(self,t):
        self.assertTrue(self.b.note(t,'route_known',observer=self.obs))
        self.assertTrue(self.b.note(t,'plans_discussed',observer=self.obs))

    def test_locked_capacity_and_alternative_advice(self):
        t=self.go()
        self.assertEqual(self.b.talk(t,'invite',player_words='Корабль есть и команда готова')['code'],
                         'needs_ship_and_route_context')
        self.assertFalse(self.b.note(t,'space',observer=self.obs))
        self.brief(t)
        self.assertTrue(self.b.note(t,'full',observer=self.obs))
        self.assertEqual(self.b.talk(t,'invite')['options'],('review_current_plan','recheck_room'))
        self.assertEqual(self.b.talk(t,'review_current_plan')['code'],'trust_existing_team')
        self.assertEqual(self.b.talk(t,'recheck_room')['code'],'await_crew_capacity')
        self.assertFalse(self.b.note(replace(t),'space',observer=self.obs))
        self.assertEqual(self.b.talk(t,'invite')['code'],'room_not_observed')
        self.assertTrue(self.b.note(t,'space',observer=self.obs))
        self.assertEqual(self.b.talk(t,'invite')['code'],'invite_pending')
        self.assertTrue(self.b.note(t,'full',observer=self.obs))
        self.assertFalse(self.b.note(t,'agreement_observed',observer=self.obs))

    def test_observed_agreement_then_withdraw_or_ready(self):
        t=self.go(); self.brief(t)
        self.assertTrue(self.b.note(t,'space',observer=self.obs))
        self.b.talk(t,'invite')
        self.assertFalse(self.b.note(t,'agreement_observed',observer=object()))
        self.assertEqual(self.b.talk(t,'withdraw')['code'],'withdrawn_before_ready')
        self.assertFalse(self.b.note(t,'agreement_observed',observer=self.obs))
        self.assertTrue(self.b.note(t,'space',observer=self.obs))
        self.b.talk(t,'invite')
        self.assertTrue(self.b.note(t,'agreement_observed',observer=self.obs))
        self.assertEqual(self.b.talk(t,'ask_meeting_plan')['code'],'agree_meeting_only')
        self.assertTrue(self.b.note(t,'crew_plan_ready',observer=self.obs))
        self.assertEqual(self.b.talk(t,'withdraw')['code'],'ready_not_departed')
        self.assertEqual(self.b.talk(t,'discuss_expectations')['code'],'lee_personal_goal')
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(t)['code'],'stale')
        new=Scope(2,1,1,'lee')
        self.assertFalse(self.b.observe(new,ZONE,4,observer=self.obs))
        self.assertTrue(self.b.observe(new,ZONE,5,observer=self.obs))
        self.assertEqual(self.b.talk(new)['code'],'needs_ship_and_route_context')

    def test_cli_eight_contrasts(self):
        goals={'unbriefed':'needs_ship_and_route_context','full_plan':'trust_existing_team',
               'full_recheck':'await_crew_capacity','space_open':'invite_pending','defer':'decided_to_wait',
               'withdraw':'withdrawn_before_ready','confirmed_ready':'ready_not_departed','reload':'stale'}
        for mode,goal in goals.items():
            with self.subTest(path=mode):
                rows=[json.loads(line) for line in subprocess.check_output(
                    [sys.executable,'-B',str(CLI),'--path',mode],text=True).splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['crew_changed'] and not r['ship_moved']
                                    and not r['reward_granted'] for r in rows))
