from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_monastery_work_choice import SEATS, Visit, WorkChoice


class WorkChoiceTest(unittest.TestCase):
    def setUp(self):
        self.auth = object()
        self.work = WorkChoice(self.auth)
        self.assertTrue(self.work.load(1, observer=self.auth))
        self.serial = 0

    def go(self, actor):
        self.serial += 1
        v = Visit(self.work.epoch, self.serial, actor, SEATS[actor])
        self.assertTrue(self.work.observe(v, observer=self.auth))
        return v

    def event(self, v, e):
        return self.work.event(v, e, observer=self.auth)

    def test_only_literal_player_intent_and_local_receipts(self):
        p = self.go('parlan')
        self.assertEqual(self.work.talk(p, player_words='Я всё сдал')['code'], 'choose')
        self.work.talk(p, 'store')
        self.assertFalse(self.event(p, 'read_stock_note'))
        g = self.go('gorax')
        self.assertFalse(self.event(g, 'stock_note'))
        self.assertFalse(self.event(replace(g), 'stock_checked'))
        self.assertFalse(self.work.event(g, 'stock_checked', observer=object()))
        self.assertFalse(self.event(g, 'labels_checked'))
        self.assertTrue(self.event(g, 'stock_checked'))
        self.assertFalse(self.event(g, 'stock_checked'))
        self.assertEqual(self.work.talk(g)['code'], 'checked_no_note')
        self.assertTrue(self.event(g, 'stock_note'))
        self.assertFalse(self.event(g, 'stock_note'))
        self.assertFalse(self.event(g, 'read_stock_note'))
        self.assertEqual(self.work.talk(g, 'ask_method')['code'], 'note_ready')
        self.assertEqual(self.work.talk(self.go('neoras'))['code'], 'unassigned')
        self.assertEqual(self.work.talk(p)['code'], 'outside')
        p = self.go('parlan')
        self.assertEqual(self.work.talk(p, 'lab')['code'], 'needs_seen_note')
        self.assertFalse(self.event(p, 'read_label_note'))
        self.assertTrue(self.event(p, 'read_stock_note'))
        self.assertFalse(self.event(p, 'read_stock_note'))
        self.assertEqual(self.work.talk(p)['code'], 'supply_followup')
        self.assertEqual(self.work.talk(self.go('gorax'), 'ask_method')['code'], 'supply_method')

    def test_switch_removes_partial_old_work(self):
        self.work.talk(self.go('parlan'), 'store')
        self.assertTrue(self.event(self.go('gorax'), 'stock_checked'))
        self.work.talk(self.go('parlan'), 'lab')
        self.assertFalse(self.event(self.go('gorax'), 'stock_note'))
        self.work.talk(self.go('parlan'), 'store')
        self.assertFalse(self.event(self.go('gorax'), 'stock_note'))

    def test_loaded_world_and_location_are_not_inferred(self):
        p = self.go('parlan')
        self.work.talk(p, 'lab')
        n = self.go('neoras')
        self.assertTrue(self.event(n, 'labels_checked'))
        self.assertTrue(self.event(n, 'label_note'))
        self.assertFalse(self.work.load(True, observer=self.auth))
        self.assertFalse(self.work.load(2, observer=object()))
        self.assertTrue(self.work.load(2, observer=self.auth))
        self.assertFalse(self.work.observe(n, observer=self.auth))
        self.assertFalse(self.work.observe(Visit(2, 1, 'parlan', 'monastery_lab'), observer=self.auth))
        self.assertFalse(self.work.observe(Visit(2, 1, 'parlan', SEATS['parlan'], 2), observer=self.auth))
        p = self.go('parlan')
        self.assertFalse(self.event(p, 'read_label_note'))
        self.assertEqual(self.work.talk(p)['code'], 'choose')

    def test_cli_player_outcomes(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_monastery_work_choice.py'
        for route, last in dict(supplies='supply_method', labels='label_method',
                                switch='label_method', decline='choose',
                                kept_private='needs_seen_note', reload='choose').items():
            with self.subTest(route=route):
                output = subprocess.check_output([sys.executable, '-B', str(script), '--path', route], text=True)
                rows = [json.loads(line) for line in output.splitlines()]
                self.assertEqual(rows[-1]['code'], last)
                self.assertTrue(all(not any(r[k] for k in ('world_changed','payment_granted',
                                                           'novice_joined','native_verified')) for r in rows))
                if route not in ('decline', 'reload'):
                    self.assertLess([r['code'] for r in rows].index('checked_no_note'),
                                    [r['code'] for r in rows].index('note_ready'))
