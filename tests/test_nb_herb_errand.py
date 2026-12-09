from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_ordinary_aid import AIDS
from nb_herb_errand import Errand

class HerbErrandTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=Errand(self.auth); self.i=0
        self.b.load(1,'one',authority=self.auth)
    def enter(self,actor,epoch=1):
        self.i+=1
        zone={'thekla':'onar_farm','sagitta':'healer_cave'}[actor]
        return self.b.observe(Scope(epoch,self.i,self.i,actor),zone,authority=self.auth)
    def pickup(self):
        t=self.enter('thekla')
        self.assertTrue(self.b.task_choice(t,True,authority=self.auth))
        s=self.enter('sagitta')
        parcel=self.b.pickup_choice(s,True,authority=self.auth)
        self.assertTrue(self.b.pickup_receipt(s,parcel,outgoing=(),incoming=AIDS['sagitta'].yields,authority=self.auth))
        return s,parcel

    def test_cli_four_paths_preserve_distinction_until_actual_delivery(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_herb_errand.py'
        for mode,end in [('declined','ordinary_conversation'),('accepted','errand_available'),
                         ('picked_up','parcel_not_delivered'),('delivered','help_acknowledged')]:
            rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--mode',mode],text=True,
                                           capture_output=True,check=True,timeout=5).stdout)
            self.assertEqual(rows[-1]['result'],end)
            self.assertEqual('ask_about_stew' in rows[-1]['options'],mode=='delivered')
            self.assertTrue(all(not(r['native_verified'] or r['game_actions'] or r['quest_progress_changed']
                                    or r['reward_granted']) for r in rows))

    def test_cli_pickup_retry_marks_pending_cancelled_and_confirmed_as_distinct(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_herb_errand.py'
        rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--mode','pickup-retry'],
                                       text=True,capture_output=True,check=True,timeout=5).stdout)
        self.assertEqual([r['result'] for r in rows],[
            'ordinary_conversation','errand_available','pickup_possible','pickup_pending',
            'pickup_declined','pickup_pending','parcel_has_recipient','parcel_not_delivered'])
        self.assertEqual(rows[3]['options'],['wait_for_pickup_receipt','decline_pickup'])
        self.assertEqual(rows[4]['options'],['accept_pickup'])
        self.assertEqual(rows[-1]['options'],['present_package'])
        self.assertTrue(all(not(r['native_verified'] or r['game_actions'] or r['quest_progress_changed']
                                or r['reward_granted']) for r in rows))

    def test_refusal_does_not_close_errand_and_sagitta_cannot_receive_for_thekla(self):
        t=self.enter('thekla')
        self.assertTrue(self.b.task_choice(t,False,authority=self.auth))
        s=self.enter('sagitta')
        self.assertEqual(self.b.ask(s)['result'],'no_local_errand')
        self.assertIsNone(self.b.pickup_choice(s,True,authority=self.auth))
        s,parcel=self.pickup()
        self.assertFalse(self.b.delivery_receipt(s,parcel,observed_item=AIDS['sagitta'].yields,authority=self.auth))
        t=self.enter('thekla')
        self.assertEqual(self.b.ask(t,'Я принёс свёрток')['result'],'clarify')
        self.assertFalse(self.b.delivery_receipt(t,replace(parcel),observed_item=AIDS['sagitta'].yields,authority=self.auth))
        self.assertFalse(self.b.delivery_receipt(t,parcel,observed_item=('other_package',1),authority=self.auth))
        self.assertTrue(self.b.delivery_receipt(t,parcel,observed_item=AIDS['sagitta'].yields,authority=self.auth))
        self.assertFalse(self.b.delivery_receipt(t,parcel,observed_item=AIDS['sagitta'].yields,authority=self.auth))

    def test_reload_same_save_retains_receipt_but_wrong_save_does_not(self):
        _,parcel=self.pickup()
        self.assertTrue(self.b.load(2,'two',authority=self.auth))
        t=self.enter('thekla',epoch=2)
        self.assertFalse(self.b.delivery_receipt(t,parcel,observed_item=AIDS['sagitta'].yields,authority=self.auth))
        self.assertTrue(self.b.load(3,'one',authority=self.auth))
        self.assertEqual(self.b.ask(t)['result'],'stale')
        t=self.enter('thekla',epoch=3)
        self.assertEqual(self.b.ask(t)['result'],'parcel_not_delivered')
        self.assertTrue(self.b.delivery_receipt(t,parcel,observed_item=AIDS['sagitta'].yields,authority=self.auth))
