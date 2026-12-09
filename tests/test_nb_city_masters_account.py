from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_city_masters_account import Account, SEATS, Visit

CLI = Path(__file__).resolve().parents[1] / 'tools' / 'nb_city_masters_account.py'


class MastersTest(unittest.TestCase):
    def setUp(self):
        self.obs = object()
        self.a = Account(self.obs)
        self.assertTrue(self.a.load('a',1,observer=self.obs))
        self.i = 0

    def go(self, actor):
        self.i += 1
        visit = Visit('a',1,self.i,actor,SEATS[actor],1)
        self.assertTrue(self.a.observe(visit,observer=self.obs))
        return visit

    def test_scoped_news_changes_topics_not_orders_or_approvals(self):
        g = self.go('gritta')
        self.assertEqual(self.a.talk(g,'offer_help')['code'],'offer_only')
        self.assertFalse(self.a.heard_matteo(g,'matteo',observer=self.obs))
        m = self.go('matteo')
        self.assertTrue(self.a.payment(m,'hero',observer=self.obs))
        self.assertFalse(self.a.payment(m,'gritta',observer=self.obs))
        g = self.go('gritta')
        before = self.a.talk(g, player_words='Я уже всё заплатил')
        self.assertEqual(before['code'],'dispute')
        self.assertFalse(self.a.heard_matteo(g,'harad',observer=self.obs))
        self.assertTrue(self.a.heard_matteo(g,'matteo',observer=self.obs))
        self.assertFalse(self.a.heard_matteo(g,'matteo',observer=self.obs))
        after = self.a.talk(g)
        self.assertEqual(after['code'],'thanks')
        self.assertNotEqual(before['topics'],after['topics'])
        h = self.go('harad')
        before = self.a.talk(h)
        self.assertFalse(self.a.heard_matteo(replace(h),'matteo',observer=self.obs))
        self.assertFalse(self.a.heard_matteo(h,'matteo',observer=object()))
        self.assertTrue(self.a.heard_matteo(h,'matteo',observer=self.obs))
        after = self.a.talk(h)
        self.assertNotEqual(before['topics'],after['topics'])
        b = self.go('bosper')
        before = self.a.talk(b)
        self.assertEqual(before['code'],'bosper_local')
        self.assertFalse(self.a.heard_matteo(h,'matteo',observer=self.obs))
        self.assertTrue(self.a.heard_matteo(b,'matteo',observer=self.obs))
        self.assertNotEqual(before['topics'],self.a.talk(b)['topics'])
        self.assertFalse(after['world_changed'])
        self.assertFalse(after['new_approval'])

    def test_scope_and_loaded_save(self):
        with self.assertRaises(ValueError):
            Account(None)
        self.assertFalse(self.a.observe(Visit("a",1,1,[],"smithy",1),observer=self.obs))
        self.assertEqual(self.a.talk(object())["code"],"outside")
        m = self.go('matteo')
        self.assertFalse(self.a.payment(m,'hero',observer=object()))
        self.assertFalse(self.a.payment(replace(m),'hero',observer=self.obs))
        self.assertTrue(self.a.payment(m,'hero',observer=self.obs))
        h = self.go('harad')
        self.assertTrue(self.a.heard_matteo(h,'matteo',observer=self.obs))
        self.assertTrue(self.a.load('b',2,observer=self.obs))
        self.assertFalse(self.a.observe(h,observer=self.obs))
        self.assertFalse(self.a.observe(Visit('b',2,1,'harad','shop',1),observer=self.obs))
        self.assertFalse(self.a.observe(Visit('b',2,1,'harad','smithy',2),observer=self.obs))
        v = Visit('b',2,1,'harad','smithy',1)
        self.assertTrue(self.a.observe(v,observer=self.obs))
        self.assertEqual(self.a.talk(v)['code'],'harad_local')
        self.assertFalse(self.a.heard_matteo(v,'matteo',observer=self.obs))

    def test_six_cli_paths_and_repeat(self):
        def run(route):
            taken = subprocess.check_output([sys.executable,'-B',str(CLI),'--path',route], text=True)
            return [json.loads(row) for row in taken.splitlines()]
        expected = {'offer':('dispute','harad_local','bosper_local'),
                    'decline':('dispute','harad_local','bosper_local'),
                    'hero_paid':('thanks','harad_heard','bosper_heard'),
                    'gritta_paid':('own_payment','harad_heard','bosper_heard'),
                    'unshared':('dispute','harad_local','bosper_local'),
                    'reload':('dispute','harad_local','bosper_local')}
        paths = {route:run(route) for route in expected}
        for route, results in expected.items():
            with self.subTest(route=route):
                self.assertEqual(tuple(r['code'] for r in paths[route][-3:]),results)
                self.assertTrue(all(not r['world_changed'] and not r['native_verified'] and
                                    not r['new_approval'] for r in paths[route]))
        self.assertEqual(paths['hero_paid'],run('hero_paid'))
        self.assertEqual(paths['hero_paid'][-2:],paths['gritta_paid'][-2:])
        self.assertEqual(paths['unshared'][2]['code'],'accepted')
        self.assertNotEqual(paths['decline'][1]['topics'],paths['offer'][1]['topics'])
