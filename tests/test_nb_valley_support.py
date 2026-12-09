import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_valley_support import Valley, SEATS

class ValleySupportTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=Valley(self.auth); self.i=0
        self.b.load(1,authority=self.auth)
    def visit(self,role,epoch=1):
        self.i+=1
        return self.b.observe(Scope(epoch,self.i,self.i,role),SEATS[role][2],4,authority=self.auth)
    def note(self,turn,key):
        return self.b.evidence(turn,key,authority=self.auth)

    def test_existing_distinct_hooks_cli_and_no_game_effects(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_valley_support.py'
        result={}
        for path in ('recon','hire','report_pending','report_accepted'):
            rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--path',path],text=True,
                                           capture_output=True,check=True,timeout=5).stdout)
            result[path]=rows[-1]['result']
            self.assertTrue(all(not (r['game_actions'] or r['native_verified'] or r['quest_progress_changed']) for r in rows))
        self.assertEqual(result,dict(recon='local_support',hire='paid_candidate',
                                     report_pending='needs_report',report_accepted='new_recon'))

    def test_terms_are_not_hire_and_no_fabricated_shortcut(self):
        g=self.visit('garond')
        self.assertFalse(self.note(g,'swamp_outcome_received'))
        self.assertFalse(self.b.follow(g,'cipher'))
        self.assertTrue(self.b.follow(g,'biff'))
        b=self.visit('biff')
        self.assertTrue(self.note(b,'hire_terms_observed'))
        answer=self.b.ask(b)
        self.assertIn('не нанят',answer['text'])
        self.assertNotIn('cipher',answer['options'])
        self.assertEqual(self.b.ask(b,'Я уже заплатил, иди за мной.')['result'],'clarify')

    def test_scout_and_witness_must_be_scoped_and_recipient_separate(self):
        g=self.visit('garond')
        self.assertTrue(self.b.follow(g,'oric'))
        o=self.visit('oric')
        self.assertFalse(self.b.follow(o,'cipher'))
        self.assertFalse(self.b.evidence(o,'scout_report_read',authority=object()))
        self.assertTrue(self.note(o,'scout_report_read'))
        self.assertTrue(self.b.follow(o,'cipher'))
        c=self.visit('cipher')
        self.assertFalse(self.note(o,'swamp_outcome_observed'))
        self.assertFalse(self.note(c,'swamp_outcome_observed'))
        self.assertTrue(self.note(c,'meeting_observed'))
        self.assertTrue(self.note(c,'swamp_outcome_observed'))
        self.assertFalse(self.note(c,'swamp_outcome_received'))
        self.assertTrue(self.b.follow(c,'garond'))
        g=self.visit('garond')
        self.assertEqual(self.b.ask(g)['result'],'needs_report')
        self.assertTrue(self.note(g,'swamp_outcome_received'))
        self.assertEqual(self.b.ask(g)['result'],'report_accepted')
        self.assertTrue(self.b.load(2,authority=self.auth))
        self.assertEqual(self.b.ask(g)['result'],'stale')
        self.assertIsNone(self.visit('garond'))
        self.assertEqual(self.b.ask(self.visit('garond',epoch=2))['result'],'needs_evidence')
