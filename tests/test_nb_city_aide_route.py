from dataclasses import replace
import unittest

from nb_cavalorn_vatras_letter import PATH
from nb_city_aide_route import AIDE, MARKER, SQUARE, QUAY, MARKET, CityAide
import test_nb_cavalorn_vatras_letter as courier_cases


class AideRoute(unittest.TestCase):
    def setUp(self):
        self.errand=courier_cases.LetterChoices()
        self.errand.setUp()
        self.auth=self.errand.auth

    def prepare(self,help_open=True):
        x=self.errand
        n,q=x.create()
        if help_open:
            x.visit(q,PATH,2)
            self.assertTrue(q.observe_waymark(q.snapshot,3,authority=self.auth))
            from nb_cavalorn_vatras_letter import CAV
            x.visit(q,CAV,4)
        x.accept(q,'firsthand_waymark' if help_open else 'voluntary_errand')
        x.execute(q,'take_sealed',5)
        x.visit(q,PATH,6)
        x.enter(n)
        from nb_cavalorn_vatras_letter import VAT
        x.visit(q,VAT,7)
        x.execute(q,'deliver_plus_waymark' if help_open else 'deliver',8)
        return q,CityAide(courier=q,authority=self.auth)

    def travel(self,a,to,rev):
        self.assertTrue(a.travel(a.cursor,to,rev,authority=self.auth))

    def aid(self,a):
        self.travel(a,AIDE,9)
        self.assertNotIn(MARKER,a.options(a.cursor))
        self.assertTrue(a.confirm_aide(a.cursor,10,authority=self.auth))
        self.travel(a,MARKER,11)

    def inspect(self,a,serial,*,fallen,source='firsthand'):
        return a.observe_marker(a.cursor,serial,source=source,fallen=fallen,authority=self.auth)

    def test_real_two_routes_and_opt_out_no_penalty(self):
        _,a=self.prepare(False)
        self.assertEqual(a.options(a.cursor),(MARKET,))
        self.travel(a,MARKET,9)
        self.travel(a,QUAY,10)
        self.assertEqual(a.talk(a.cursor).code,'reached_quay')
        _,a=self.prepare()
        self.assertIn(MARKET,a.options(a.cursor))
        self.aid(a)
        self.assertNotIn(QUAY,a.options(a.cursor))
        self.assertTrue(self.inspect(a,12,fallen=True))
        t=a.reserve_lift(a.cursor,authority=self.auth)
        self.assertIsNotNone(t)
        self.assertEqual(a.lift_receipt(a.cursor,t,13,status='committed',authority=self.auth).code,'lifted')
        self.travel(a,QUAY,14)

    def test_rumor_never_acts_and_already_clear_needs_no_lift(self):
        _,a=self.prepare()
        self.aid(a)
        self.assertFalse(self.inspect(a,12,fallen=False,source='rumor'))
        self.assertFalse(self.inspect(a,12,fallen=True,source='aide_retold'))
        self.assertIsNone(a.reserve_lift(a.cursor,authority=self.auth))
        self.assertNotIn(QUAY,a.options(a.cursor))
        self.assertTrue(self.inspect(a,12,fallen=False))
        self.assertIsNone(a.reserve_lift(a.cursor,authority=self.auth))
        self.travel(a,QUAY,13)

    def test_rollback_revokes_copied_order_and_requires_fresh_actor(self):
        _,a=self.prepare()
        start=a.cursor
        checkpoint=a.checkpoint(start,authority=self.auth)
        self.aid(a)
        self.assertTrue(self.inspect(a,12,fallen=True))
        t=a.reserve_lift(a.cursor,authority=self.auth)
        self.assertEqual(a.lift_receipt(a.cursor,replace(t),13,status='committed',
                         authority=self.auth).code,'unmatched')
        c=a.cursor
        self.assertFalse(a.rollback(c,replace(checkpoint),13,authority=self.auth))
        self.assertTrue(a.rollback(c,checkpoint,13,authority=self.auth))
        self.assertEqual(a.cursor.place,SQUARE)
        self.assertGreater(a.cursor.epoch,c.epoch)
        self.assertEqual(a.lift_receipt(c,t,14,status='committed',authority=self.auth).code,'unmatched')
        self.travel(a,AIDE,14)
        self.assertNotIn(MARKER,a.options(a.cursor))
        self.assertFalse(a.confirm_aide(c,15,authority=self.auth))
        self.assertTrue(a.confirm_aide(a.cursor,15,authority=self.auth))
        self.travel(a,MARKER,16)
        self.assertNotIn(QUAY,a.options(a.cursor))

    def test_same_actor_expired_or_blocked_does_not_open_graph(self):
        _,a=self.prepare()
        self.aid(a)
        self.assertTrue(self.inspect(a,12,fallen=True))
        t=a.reserve_lift(a.cursor,authority=self.auth)
        self.assertEqual(a.lift_receipt(a.cursor,t,13,status='blocked',authority=self.auth).code,'blocked')
        t=a.reserve_lift(a.cursor,authority=self.auth)
        self.assertEqual(a.lift_receipt(a.cursor,t,16,status='committed',authority=self.auth).code,'expired')
        self.assertNotIn(QUAY,a.options(a.cursor))
        self.assertIsNone(a.reserve_lift(a.cursor,authority=self.auth))

    def test_no_admission_or_rotated_courier_cannot_drive_city_route(self):
        _,q=self.errand.create()
        with self.assertRaises(ValueError):
            CityAide(courier=q,authority=self.auth)
        q,a=self.prepare()
        with self.assertRaises(ValueError):
            CityAide(courier=q,authority=object())
        self.errand.visit(q,PATH,10)
        self.assertEqual(a.options(a.cursor),())
        self.assertFalse(a.travel(a.cursor,MARKET,11,authority=self.auth))
