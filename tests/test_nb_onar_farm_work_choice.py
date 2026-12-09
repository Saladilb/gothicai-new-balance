from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_onar_farm_work_choice import FarmWork, Scope, SEATS

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_onar_farm_work_choice.py'

class FarmWorkTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=FarmWork(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))
    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],4,observer=self.obs))
        return s

    def test_refusal_protects_farm_responsibility(self):
        h=self.go('lee')
        self.assertEqual(self.b.talk(h,'ask_about_departure')['code'],'seek_departure_evidence')
        self.assertFalse(self.b.note(replace(h),'sylvio_group_left',observer=self.obs))
        self.assertFalse(self.b.note(h,'sylvio_group_left',observer=object()))
        self.assertTrue(self.b.note(h,'sylvio_group_left',observer=self.obs))
        self.assertEqual(self.b.talk(h,'take_over')['options'],('ask_about_quiet','leave'))
        self.assertEqual(self.b.talk(h,'ask_about_quiet')['code'],'peace_not_less_work')
        self.assertNotIn('ask_workload_detail',self.b.talk(h,player_words='Я уже всё распределил')['options'])

    def test_scope_and_private_observation_before_disclosure(self):
        h=self.go('lee'); self.assertTrue(self.b.note(h,'sylvio_group_left',observer=self.obs))
        self.assertFalse(self.b.note(h,'existing_work_observed',observer=self.obs))
        y=self.go('farm_yard')
        self.assertTrue(self.b.note(y,'existing_work_observed',observer=self.obs))
        self.assertEqual(self.b.talk(y)['code'],'work_seen')
        h=self.go('lee')
        self.assertFalse(self.b.note(y,'existing_work_observed',observer=self.obs))
        self.assertEqual(self.b.talk(h,'keep_observation')['code'],'kept_private')
        self.assertNotIn('ask_workload_detail',self.b.talk(h,'ask_workload_detail')['options'])
        self.assertEqual(self.b.talk(h,'report_work_example')['options'],('ask_workload_detail','leave'))
        self.assertEqual(self.b.talk(h,'ask_workload_detail')['code'],'one_example_not_survey')
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(h)['code'],'stale')
        new=Scope(2,1,1,'lee')
        self.assertFalse(self.b.observe(new,SEATS['lee'],5,observer=self.obs))
        self.assertTrue(self.b.observe(new,SEATS['lee'],4,observer=self.obs))
        self.assertEqual(self.b.talk(new,'report_work_example')['code'],'departure_unconfirmed')

    def test_seven_cli_paths(self):
        goals={'unconfirmed':'departure_unconfirmed','respect':'peace_not_less_work','offer':'keep_my_responsibility',
               'yard_only':'kept_private','heard_only':'work_not_seen','share':'one_example_not_survey','reload':'stale'}
        for mode,goal in goals.items():
            with self.subTest(path=mode):
                rows=[json.loads(line) for line in subprocess.check_output(
                    [sys.executable,'-B',str(CLI),'--path',mode],text=True).splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                if mode not in ('share','reload'):
                    self.assertNotIn('one_example_not_survey',[r['code'] for r in rows])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['changes_assignment'] and
                                    not r['reward_granted'] for r in rows))
