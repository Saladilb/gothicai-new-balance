from dataclasses import replace
import unittest

from nb_ch1_road_network import FARM, ROAD, GATE, FARM_WORK, RoadNetwork
from nb_farm_sheep_incident import MALETH, VINO, FENCE, FIELD, EXIT, GUIDED_FORK, FarmIncident, Payoff


class SheepChoices(unittest.TestCase):
    def setUp(self):
        self.auth = object()

    def farm(self,start=MALETH):
        return FarmIncident(world='world',branch='branch',player='hero',incident='lamb',
                            authority=self.auth,start=start)

    def move(self,n,where,rev):
        self.assertTrue(n.visit(n.snapshot,where,rev,authority=self.auth))

    def observe(self,n,what,rev):
        self.assertTrue(n.observe(n.snapshot,what,rev,authority=self.auth))

    def choose(self,n,action,rev,*,outcome='committed'):
        t=n.reserve(n.snapshot,action,authority=self.auth)
        self.assertIsNotNone(t)
        return n.receipt(n.snapshot,t,rev,outcome=outcome,authority=self.auth)

    def test_inspect_first_then_compare_both_voices_and_repair(self):
        n=self.farm(FENCE)
        self.assertEqual(n.talk(n.snapshot).cue,'inspect')
        self.observe(n,'gap',2)
        self.assertEqual(n.talk(n.snapshot).cue,'gap_seen')
        self.assertEqual(n.choices(n.snapshot),('leave',))
        self.move(n,MALETH,3)
        self.assertEqual(n.talk(n.snapshot).cue,'shepherd_partial')
        self.move(n,VINO,4)
        self.assertEqual(n.talk(n.snapshot).cue,'repair_fence')
        self.move(n,FENCE,5)
        self.assertEqual(n.choices(n.snapshot),('repair','leave'))
        self.assertEqual(self.choose(n,'repair',6).cue,'fence_repaired')
        self.assertEqual(n.payoff,Payoff(fence_fixed=True,vino_fence_shortcut_open=True))
        self.move(n,VINO,7)
        self.assertEqual(n.talk(n.snapshot).cue,'fence_shortcut')
        self.assertIn(FIELD,n.destinations(n.snapshot))
        self.move(n,FIELD,8)
        self.move(n,FENCE,9)
        self.move(n,MALETH,10)
        self.assertEqual(n.talk(n.snapshot).cue,'shepherd_partial')

    def test_ask_first_then_inspect_and_guide_actual_sheep(self):
        n=self.farm()
        self.assertEqual(n.talk(n.snapshot).cue,'shepherd_partial')
        self.assertNotIn(GUIDED_FORK,n.destinations(n.snapshot))
        self.move(n,VINO,2)
        self.assertEqual(n.talk(n.snapshot).cue,'vineyard_partial')
        self.move(n,FENCE,3)
        self.assertEqual(n.choices(n.snapshot),('leave',))
        self.observe(n,'gap',4)
        self.move(n,FIELD,5)
        self.assertEqual(n.choices(n.snapshot),('leave',))
        self.observe(n,'sheep_seen',6)
        self.assertEqual(n.choices(n.snapshot),('guide','leave'))
        self.assertEqual(self.choose(n,'guide',7,outcome='blocked').cue,'try_again')
        self.assertEqual(n.payoff,Payoff())
        self.assertEqual(self.choose(n,'guide',8).cue,'sheep_home')
        self.assertEqual(n.payoff,Payoff(sheep_back=True,maleth_can_guide_to_fork=True))
        self.move(n,FENCE,9)
        self.move(n,MALETH,10)
        self.assertEqual(n.talk(n.snapshot).cue,'fork_guide')
        self.move(n,GUIDED_FORK,11)

    def test_refutation_beats_suspicion_but_not_an_independent_broken_fence(self):
        n=self.farm()
        self.assertEqual(n.talk(n.snapshot).cue,'shepherd_partial')
        self.assertFalse(n.witness_public_accusation(n.snapshot,2,authority=object()))
        self.assertEqual(n.payoff,Payoff())
        self.observe(n,'pen_complete',2)
        self.assertEqual(n.talk(n.snapshot).cue,'pen_count')
        self.assertEqual(n.payoff,Payoff()) # even a verified refutation punishes nothing by itself
        self.assertFalse(n.witness_public_accusation(n.snapshot,3,authority=object()))
        self.assertTrue(n.witness_public_accusation(n.snapshot,3,authority=self.auth))
        self.assertFalse(n.payoff.trusted_to_report)
        self.assertEqual(n.talk(n.snapshot).cue,'report_not_relayed')
        self.assertFalse(n.witness_public_accusation(n.snapshot,4,authority=self.auth))
        self.move(n,VINO,4)
        n.talk(n.snapshot)
        self.move(n,FENCE,5)
        self.observe(n,'gap',6)
        self.assertEqual(n.choices(n.snapshot),('repair','leave'))
        self.move(n,FIELD,7)
        self.assertFalse(n.observe(n.snapshot,'sheep_seen',8,authority=self.auth))
        self.assertEqual(n.choices(n.snapshot),('leave',))
        self.move(n,FENCE,8)
        self.assertTrue(n.payoff == Payoff(trusted_to_report=False))

    def test_witnessed_accusation_before_refutation_does_not_prejudge_player(self):
        n = self.farm()
        self.assertTrue(n.witness_public_accusation(n.snapshot,2,authority=self.auth))
        self.assertEqual(n.payoff,Payoff())
        self.observe(n,'pen_complete',3)
        self.assertFalse(n.payoff.trusted_to_report)
        self.assertEqual(n.talk(n.snapshot).cue,'report_not_relayed')

    def test_stale_reservation_later_counterevidence_and_copy_do_nothing(self):
        n=self.farm(VINO)
        n.talk(n.snapshot)
        self.move(n,FENCE,2)
        self.observe(n,'gap',3)
        t=n.reserve(n.snapshot,'repair',authority=self.auth)
        self.assertEqual(n.receipt(n.snapshot,replace(t),4,outcome='committed',authority=self.auth).cue,'unmatched')
        self.observe(n,'intact',4) # latest real inspection contradicts the outdated sign
        self.assertEqual(n.receipt(n.snapshot,t,5,outcome='committed',authority=self.auth).cue,'unmatched')
        self.assertIsNone(n.reserve(n.snapshot,'repair',authority=self.auth))
        self.assertEqual(n.payoff,Payoff())

    def test_ignore_sheep_and_keep_regular_gate_route(self):
        n=self.farm()
        n.talk(n.snapshot)
        self.move(n,EXIT,2)
        self.assertEqual(n.talk(n.snapshot).cue,'leave')
        self.assertEqual(n.payoff,Payoff())
        road=RoadNetwork(world='world',branch='branch',player='hero',authority=self.auth,start=FARM)
        self.assertTrue(road.observe(road.scope,FARM_WORK,2,authority=self.auth))
        self.assertTrue(road.visit(road.scope,ROAD,3,authority=self.auth))
        self.assertTrue(road.visit(road.scope,GATE,4,authority=self.auth))
        order=road.reserve_check(road.scope,'farm',authority=self.auth)
        self.assertIsNotNone(order)
        self.assertEqual(road.check_receipt(road.scope,order,5,admitted=True,authority=self.auth).code,'gate_admitted')
        self.assertEqual(n.payoff,Payoff())
