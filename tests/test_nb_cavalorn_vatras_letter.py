from dataclasses import replace
import unittest

from nb_ch1_road_network import FARM, ROAD, GATE, FARM_WORK, ESCORT, RoadNetwork
from nb_cavalorn_vatras_letter import CAV, PATH, VAT, CITY_HELP, Courier, Outcome


class LetterChoices(unittest.TestCase):
    def setUp(self):
        self.auth = object()

    def create(self,start=FARM):
        n = RoadNetwork(world='world',branch='branch',player='hero',authority=self.auth,start=start)
        return n,Courier(road=n,authority=self.auth)

    def visit(self,q,where,rev):
        self.assertTrue(q.visit(q.snapshot,where,rev,authority=self.auth))

    def enter(self,n,reason='farm'):
        if reason == 'farm':
            self.assertTrue(n.observe(n.scope,FARM_WORK,2,authority=self.auth))
            self.assertTrue(n.visit(n.scope,ROAD,3,authority=self.auth))
        else:
            self.assertTrue(n.observe(n.scope,ESCORT,3,authority=self.auth))
        self.assertTrue(n.visit(n.scope,GATE,4,authority=self.auth))
        t=n.reserve_check(n.scope,reason,authority=self.auth)
        self.assertIsNotNone(t)
        self.assertEqual(n.check_receipt(n.scope,t,5,admitted=True,authority=self.auth).code,'gate_admitted')

    def accept(self,q,mode):
        o=q.discuss_terms(q.snapshot)
        self.assertEqual(o.context,mode)
        self.assertIn('лично Ватрасу',o.terms)
        self.assertTrue(q.accept(q.snapshot,o,agree=True))

    def execute(self,q,action,rev,outcome='committed'):
        t=q.reserve(q.snapshot,action,authority=self.auth)
        self.assertIsNotNone(t)
        return q.receipt(q.snapshot,t,rev,outcome=outcome,authority=self.auth)

    def test_voluntary_physical_letter_farm_gate_and_honest_withholding(self):
        n,q=self.create()
        self.assertEqual(q.talk(q.snapshot).cue,'volunteer')
        self.assertEqual(q.input_choices(q.snapshot),())
        self.accept(q,'voluntary_errand')
        self.assertEqual(q.talk(q.snapshot).cue,'pending_handoff')
        self.assertEqual(self.execute(q,'take_sealed',2).cue,'in_custody')
        self.visit(q,PATH,3)
        self.assertFalse(q.visit(q.snapshot,VAT,6,authority=self.auth))
        self.enter(n)
        self.visit(q,VAT,6)
        self.assertEqual(q.report_waymark(q.snapshot).cue,'withhold')
        self.assertNotIn('Ксардас',q.report_waymark(q.snapshot).line)
        self.assertEqual(q.input_choices(q.snapshot),('deliver',))
        self.assertEqual(q.outcome,Outcome())
        self.assertEqual(self.execute(q,'deliver',7,outcome='blocked').cue,'blocked')
        self.assertEqual(q.outcome,Outcome())
        self.assertEqual(self.execute(q,'deliver',8).cue,'delivered')
        self.assertEqual(q.outcome,Outcome(received=1))
        self.assertIsNone(q.reserve(q.snapshot,'deliver',authority=self.auth))
        self.assertFalse(q.visit(q.snapshot,CITY_HELP,9,authority=self.auth))

    def test_firsthand_detour_letter_caravan_gate_opens_city_helper(self):
        n,q=self.create(ROAD)
        self.visit(q,PATH,2)
        self.assertTrue(q.observe_waymark(q.snapshot,3,authority=self.auth))
        self.visit(q,CAV,4)
        self.assertEqual(q.talk(q.snapshot).cue,'compare_road')
        self.accept(q,'firsthand_waymark')
        self.assertEqual(self.execute(q,'take_sealed',5).cue,'in_custody')
        self.visit(q,PATH,6)
        self.enter(n,'escort')
        self.visit(q,VAT,7)
        self.assertEqual(q.report_waymark(q.snapshot).cue,'firsthand')
        self.assertNotIn('Ксардас',q.report_waymark(q.snapshot).line)
        self.assertEqual(q.outcome,Outcome())
        self.assertEqual(self.execute(q,'deliver_plus_waymark',8).cue,'help_open')
        self.assertEqual(q.outcome,Outcome(received=1,road_help_open=True))
        self.visit(q,CITY_HELP,9)
        self.assertEqual(q.talk(q.snapshot).cue,'aid')

    def late_fixture(self):
        n,q=self.create()
        self.accept(q,'voluntary_errand')
        self.execute(q,'take_sealed',2)
        self.visit(q,PATH,3)
        self.enter(n)
        self.visit(q,VAT,12)
        self.assertEqual(q.talk(q.snapshot).cue,'late_options')
        self.assertEqual(q.outcome,Outcome())
        self.assertIsNone(q.reserve(q.snapshot,'deliver',authority=self.auth))
        return q

    def test_late_can_archive_or_physical_replace_then_deliver(self):
        q=self.late_fixture()
        self.assertEqual(self.execute(q,'file_late',13).cue,'archived')
        self.assertEqual(q.outcome,Outcome(archive=1))
        self.assertFalse(q.visit(q.snapshot,CITY_HELP,14,authority=self.auth))
        q=self.late_fixture()
        self.visit(q,PATH,13)
        self.visit(q,CAV,14)
        self.assertEqual(q.talk(q.snapshot).cue,'update_if_late')
        self.assertEqual(self.execute(q,'refresh',15).cue,'in_custody')
        self.visit(q,PATH,16)
        self.visit(q,VAT,17)
        self.assertEqual(self.execute(q,'deliver',18).cue,'delivered')

    def test_claim_needs_direct_recipient_and_custody_then_recover(self):
        n,q=self.create()
        self.accept(q,'voluntary_errand')
        self.execute(q,'take_sealed',2)
        self.assertFalse(q.witness_false_delivery_claim(q.snapshot,3,vatras_heard=True,
                         player_still_carries=True,authority=self.auth))
        self.visit(q,PATH,3)
        self.enter(n)
        self.visit(q,VAT,6)
        for heard,custody,auth in ((False,True,self.auth),(True,False,self.auth),(True,True,object())):
            self.assertFalse(q.witness_false_delivery_claim(q.snapshot,7,vatras_heard=heard,
                             player_still_carries=custody,authority=auth))
        self.assertEqual(q.outcome,Outcome())
        self.assertTrue(q.witness_false_delivery_claim(q.snapshot,7,vatras_heard=True,
                         player_still_carries=True,authority=self.auth))
        self.assertEqual(q.talk(q.snapshot).cue,'verify_here')
        self.assertEqual(q.outcome,Outcome(requires_physical_handoff=True))
        self.assertEqual(self.execute(q,'deliver',8).cue,'delivered')
        self.assertEqual(q.outcome,Outcome(received=1))

    def test_opt_out_and_forged_admission_keep_normal_gate(self):
        n,q=self.create()
        o=q.discuss_terms(q.snapshot)
        self.assertFalse(q.accept(q.snapshot,replace(o),agree=True))
        self.assertFalse(q.accept(q.snapshot,o,agree=False))
        self.assertEqual(q.input_choices(q.snapshot),())
        self.visit(q,PATH,3)
        self.assertFalse(q.visit(q.snapshot,VAT,6,authority=self.auth))
        self.enter(n)
        self.visit(q,VAT,6)
        self.assertEqual(q.talk(q.snapshot).cue,'no_letter')
        self.assertTrue(n.admitted)
        self.assertEqual(q.outcome,Outcome())

    def test_gate_offer_and_rejected_receipt_do_not_make_city_reachable(self):
        n,q=self.create()
        self.visit(q,PATH,2)
        self.assertTrue(n.observe(n.scope,FARM_WORK,2,authority=self.auth))
        self.assertTrue(n.visit(n.scope,ROAD,3,authority=self.auth))
        self.assertTrue(n.visit(n.scope,GATE,4,authority=self.auth))
        t=n.reserve_check(n.scope,'farm',authority=self.auth)
        self.assertIsNotNone(t)
        self.assertFalse(q.visit(q.snapshot,VAT,6,authority=self.auth))
        self.assertEqual(n.check_receipt(n.scope,t,5,admitted=False,authority=self.auth).code,'gate_declined')
        self.assertFalse(q.visit(q.snapshot,VAT,7,authority=self.auth))
        self.assertEqual(q.outcome,Outcome())

    def test_same_letter_receipt_must_be_current_one_time_and_on_time(self):
        n,q=self.create()
        self.accept(q,'voluntary_errand')
        self.execute(q,'take_sealed',2)
        self.visit(q,PATH,3)
        self.enter(n)
        self.visit(q,VAT,6)
        t=q.reserve(q.snapshot,'deliver',authority=self.auth)
        for candidate,auth in ((replace(t),self.auth),(t,object())):
            self.assertEqual(q.receipt(q.snapshot,candidate,7,outcome='committed',authority=auth).cue,'unmatched')
        self.assertEqual(q.receipt(q.snapshot,t,12,outcome='committed',authority=self.auth).cue,'expired')
        self.assertEqual(q.receipt(q.snapshot,t,7,outcome='committed',authority=self.auth).cue,'unmatched')
        self.assertEqual(q.outcome,Outcome())
        self.assertEqual(self.execute(q,'file_late',13).cue,'archived')
