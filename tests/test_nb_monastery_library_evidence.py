from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_monastery_library_evidence import LibraryEvidence, Scope, SEATS

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_monastery_library_evidence.py'

class LibraryEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.obs=object(); self.b=LibraryEvidence(self.obs); self.i=0
        self.assertTrue(self.b.load(1,observer=self.obs))

    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],5,observer=self.obs))
        return s

    def test_book_is_neither_door_nor_delivered_report(self):
        book=self.go('reading')
        self.assertTrue(self.b.note(book,'line_read',observer=self.obs))
        p=self.go('pyrokar')
        self.assertEqual(self.b.talk(p)['code'],'pyrokar_no_source')
        self.assertEqual(self.b.talk(p,'cite_read_line')['options'],('verify_local_observation',))
        self.assertFalse(self.b.note(p,'report_delivered',observer=self.obs))
        t=self.go('talamon')
        self.assertEqual(self.b.talk(t,'report_door',player_words='Я прочитал, значит дверь нашлась.')['code'],'talamon_no_door')

    def test_read_and_heard_are_separate_positive_provenance(self):
        d=self.go('doorway')
        self.assertFalse(self.b.note(replace(d),'door_seen',observer=self.obs))
        self.assertFalse(self.b.note(d,'door_seen',observer=object()))
        self.assertTrue(self.b.note(d,'door_seen',observer=self.obs))
        t=self.go('talamon')
        self.assertEqual(self.b.talk(t,'keep_private')['code'],'not_shared')
        p=self.go('pyrokar')
        self.assertFalse(self.b.note(p,'report_delivered',observer=self.obs))
        t=self.go('talamon')
        self.assertEqual(self.b.talk(t,'report_door')['options'],('ask_door_detail',))
        self.assertEqual(self.b.talk(t,'ask_inside')['code'],'talamon_door_report')
        p=self.go('pyrokar')
        self.assertEqual(self.b.talk(p,player_words='Таламон уже всё рассказал')['code'],'pyrokar_no_source')
        self.assertTrue(self.b.note(p,'report_delivered',observer=self.obs))
        self.assertEqual(self.b.talk(p,'compare_sources')['options'],('ask_report_scope',))
        self.assertEqual(self.b.talk(p,'ask_report_scope')['code'],'door_report_scope')
        self.assertTrue(self.b.load(2,observer=self.obs))
        self.assertEqual(self.b.talk(p)['code'],'stale')
        new=Scope(2,1,1,'pyrokar')
        self.assertTrue(self.b.observe(new,SEATS['pyrokar'],5,observer=self.obs))
        self.assertEqual(self.b.talk(new)['code'],'pyrokar_no_source')

    def test_seven_real_cli_paths(self):
        goals={'rumor':'pyrokar_no_source','book_only':'knows_book_mention','door_private':'not_shared',
               'talamon_only':'door_detail','pyrokar_heard':'separate_reports','vault_seen':'inside_debrief','reload':'stale'}
        for path,goal in goals.items():
            with self.subTest(path=path):
                data=subprocess.check_output([sys.executable,'-B',str(CLI),'--path',path],text=True)
                rows=[json.loads(line) for line in data.splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                if path!='vault_seen':
                    self.assertNotIn('inside_debrief',[r['code'] for r in rows])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] and not r['transfers_item'] and
                                    not r['quest_progress_changed'] for r in rows))
