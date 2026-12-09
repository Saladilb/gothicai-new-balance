from dataclasses import replace
import unittest

from nb_ch1_road_network import FARM, ROAD, GATE, FARM_WORK, ESCORT, RoadNetwork


class ChapterOneRoad(unittest.TestCase):
    def play(self, start=FARM, branch='branch'):
        return RoadNetwork(world='world',branch=branch,player='hero',authority=self.auth,start=start)

    def setUp(self):
        self.auth = object()

    def move(self, n, place, rev):
        self.assertTrue(n.visit(n.scope,place,rev,authority=self.auth))

    def observe(self, n, kind, rev):
        return n.observe(n.scope,kind,rev,authority=self.auth)

    def test_worker_and_carrier_are_different_honest_routes(self):
        farm = self.play()
        self.assertEqual(farm.reply(farm.scope,'я работал').code,'farm_offer_work')
        self.assertTrue(self.observe(farm,FARM_WORK,2))
        self.assertEqual(farm.reply(farm.scope,'работа').code,'farm_can_vouch')
        self.move(farm,ROAD,3)
        self.assertEqual(farm.reply(farm.scope,'пройти').code,'carrier_offer')
        self.move(farm,GATE,4)
        self.assertEqual(farm.reply(farm.scope,'farm').code,'check_farm')
        self.assertEqual(farm.reply(farm.scope,'escort').code,'unverified')
        t=farm.reserve_check(farm.scope,'farm',authority=self.auth)
        self.assertFalse(farm.admitted)
        self.assertEqual(farm.check_receipt(farm.scope,t,5,admitted=True,authority=self.auth).code,'gate_admitted')

        road = self.play(ROAD)
        self.assertEqual(road.reply(road.scope,'пройти').code,'carrier_offer')
        self.assertTrue(self.observe(road,ESCORT,2))
        self.assertEqual(road.reply(road.scope,'пройти').code,'carrier_witnessed')
        self.move(road,GATE,5)
        self.assertEqual(road.reply(road.scope,'escort').code,'check_escort')
        self.assertEqual(road.reply(road.scope,'farm').code,'unverified')
        t=road.reserve_check(road.scope,'escort',authority=self.auth)
        self.assertFalse(road.admitted)
        self.assertEqual(road.check_receipt(road.scope,t,6,admitted=True,authority=self.auth).code,'gate_admitted')

    def test_claims_wrong_sources_and_shortcut_do_not_create_permission(self):
        n = self.play()
        self.assertFalse(self.observe(n,ESCORT,2))
        self.assertFalse(n.visit(n.scope,GATE,2,authority=self.auth))
        self.assertFalse(n.observe(n.scope,FARM_WORK,True,authority=self.auth))
        self.assertFalse(n.observe(n.scope,FARM_WORK,2,authority=object()))
        old=n.scope
        self.move(n,ROAD,2)
        self.assertEqual(n.reply(old,'work').code,'unknown_speaker')
        self.assertFalse(n.observe(old,FARM_WORK,3,authority=self.auth))
        self.assertFalse(self.observe(n,FARM_WORK,3))
        self.move(n,GATE,3)
        for option in ('farm','escort'):
            result = n.reply(n.scope,option)
            self.assertEqual(result.code,'unverified')
            self.assertIn('поручиться',result.line)
            self.assertIsNone(n.reserve_check(n.scope,option,authority=self.auth))
        self.assertFalse(n.admitted)

    def test_independent_gate_refusal_consumes_only_checked_reason(self):
        n = self.play()
        self.assertTrue(self.observe(n,FARM_WORK,2))
        self.move(n,ROAD,3)
        self.assertTrue(self.observe(n,ESCORT,4))
        self.move(n,GATE,5)
        t=n.reserve_check(n.scope,'escort',authority=self.auth)
        self.assertIsNotNone(t)
        self.assertEqual(n.check_receipt(n.scope,t,6,admitted=False,authority=self.auth).code,'gate_declined')
        self.assertFalse(n.admitted)
        self.assertIsNone(n.reserve_check(n.scope,'escort',authority=self.auth))
        farm=n.reserve_check(n.scope,'farm',authority=self.auth)
        self.assertEqual(n.check_receipt(n.scope,t,7,admitted=True,authority=self.auth).code,'unmatched_receipt')
        self.assertEqual(n.check_receipt(n.scope,farm,7,admitted=True,authority=self.auth).code,'gate_admitted')
        self.assertEqual(n.check_receipt(n.scope,farm,8,admitted=True,authority=self.auth).code,'unmatched_receipt')

    def test_stale_order_foreign_copy_and_delayed_escort_fail_closed(self):
        n=self.play(ROAD)
        self.assertTrue(self.observe(n,ESCORT,2))
        self.move(n,GATE,3)
        old=n.scope
        t=n.reserve_check(n.scope,'escort',authority=self.auth)
        self.assertEqual(n.check_receipt(n.scope,replace(t),4,admitted=True,authority=self.auth).code,'unmatched_receipt')
        self.assertEqual(n.check_receipt(n.scope,t,4,admitted=True,authority=object()).code,'unmatched_receipt')
        self.assertEqual(n.check_receipt(n.scope,t,9,admitted=True,authority=self.auth).code,'unmatched_receipt')
        self.move(n,ROAD,10)
        self.move(n,GATE,11)
        self.assertFalse(n.admitted)
        self.assertIsNone(n.reserve_check(n.scope,'escort',authority=self.auth))
        self.assertEqual(n.check_receipt(old,t,12,admitted=True,authority=self.auth).code,'unmatched_receipt')
        self.move(n,ROAD,12)
        self.assertEqual(n.reply(n.scope,'escort').code,'carrier_offer')
        self.assertTrue(self.observe(n,ESCORT,13))
        self.assertFalse(self.observe(n,ESCORT,14))
        self.move(n,GATE,15)
        self.assertIsNotNone(n.reserve_check(n.scope,'escort',authority=self.auth))


    def test_cross_branch_cannot_use_another_route(self):
        a,b=self.play(branch='A'),self.play(branch='B')
        self.assertTrue(self.observe(a,FARM_WORK,2))
        for n in (a,b):
            self.move(n,ROAD,3)
            self.move(n,GATE,4)
        t=a.reserve_check(a.scope,'farm',authority=self.auth)
        self.assertEqual(b.reply(a.scope,'farm').code,'unknown_speaker')
        self.assertEqual(b.reply(b.scope,'farm').code,'unverified')
        self.assertEqual(b.check_receipt(b.scope,t,5,admitted=True,authority=self.auth).code,'unmatched_receipt')
        self.assertFalse(b.admitted)
