from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_ch1_road_network import ESCORT, FARM_WORK, GATE, ROAD, RoadNetwork


class GateReceiptExpiry(unittest.TestCase):
    def setUp(self):
        a = self.auth = object()
        n = self.net = RoadNetwork(world='fixture', branch='receipt-order', player='hero', authority=a)
        self.assertTrue(n.observe(n.scope,FARM_WORK,2,authority=a))
        self.assertTrue(n.visit(n.scope,ROAD,3,authority=a))
        self.assertTrue(n.observe(n.scope,ESCORT,6,authority=a))
        self.assertTrue(n.visit(n.scope,GATE,7,authority=a))
        self.ticket = n.reserve_check(n.scope,'farm',authority=a)
        self.assertIsNotNone(self.ticket)

    def transfer(self,ticket,serial,*,observer=None,admitted=True):
        return self.net.check_receipt(self.net.scope,ticket,serial,admitted=admitted,
                                      authority=observer if observer is not None else self.auth).code

    def test_expired_ticket_cannot_be_revived_at_earlier_serial(self):
        self.assertEqual(self.transfer(self.ticket,9),'expired_receipt')
        self.assertEqual(self.transfer(self.ticket,8),'unmatched_receipt')
        self.assertFalse(self.net.admitted)
        self.assertIsNone(self.net.admission(self.auth))
        self.assertFalse(self.net.visit(self.net.scope,ROAD,8,authority=self.auth))
        self.assertIsNone(self.net.reserve_check(self.net.scope,'farm',authority=self.auth))

    def test_other_still_fresh_route_does_not_get_blocked_or_consumed(self):
        self.transfer(self.ticket,9)
        self.assertEqual(self.net.reply(self.net.scope,'escort').code,'check_escort')
        other = self.net.reserve_check(self.net.scope,'escort',authority=self.auth)
        self.assertIsNotNone(other)
        self.assertEqual(self.transfer(self.ticket,10),'unmatched_receipt')
        self.assertEqual(self.transfer(other,10),'gate_admitted')
        _, route, stamp = self.net.admission(self.auth)
        self.assertEqual((route,stamp),('escort',10))

    def test_foreign_detached_and_malformed_receipts_do_not_age_clock(self):
        self.assertEqual(self.transfer(replace(self.ticket),100),'unmatched_receipt')
        self.assertEqual(self.transfer(self.ticket,100,observer=object()),'unmatched_receipt')
        self.assertEqual(self.transfer(self.ticket,100,admitted=1),'unmatched_receipt')
        self.assertEqual(self.transfer(self.ticket,8),'gate_admitted')

    def test_actual_cli_positive_and_negative(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_reload_acceptance.py'
        command = [sys.executable,'-B',str(script),'--track','gate','--mode']
        first = json.loads(subprocess.check_output([*command,'confirmed']))
        retry = json.loads(subprocess.check_output([*command,'retry']))
        self.assertEqual([x['receipt'] for x in first['points']],['gate_admitted'])
        self.assertEqual([x['receipt'] for x in retry['points']],
                         ['expired_receipt','unmatched_receipt','gate_admitted'])
        self.assertEqual([x['admitted'] for x in retry['points']],[False,False,True])
        self.assertFalse(retry['native_verified'])
        self.assertFalse(retry['actual_save_loaded'])
