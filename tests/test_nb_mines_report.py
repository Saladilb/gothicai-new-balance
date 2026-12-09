import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_mines_report import Dossier,SEATS

class MineTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=Dossier(self.auth); self.i=0
        self.b.load(1,authority=self.auth)
    def enter(self,actor,epoch=1):
        self.i+=1
        return self.b.observe(Scope(epoch,self.i,self.i,actor),SEATS[actor][1],2,authority=self.auth)
    def note(self,turn,ev):
        return self.b.note(turn,ev,authority=self.auth)

    def test_cli_partial_conflict_hold_and_resolved_are_different(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_mines_report.py'
        result={}
        for path in ('partial','conflict','hold','resolved'):
            rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--path',path],text=True,
                                           capture_output=True,check=True,timeout=5).stdout)
            result[path]=rows[-1]
            self.assertTrue(all(not(r['native_verified'] or r['game_actions'] or r['quest_progress_changed']
                                    or r['letter_granted']) for r in rows))
        self.assertEqual(result['partial']['options'],['seek_silvestro'])
        self.assertEqual(result['conflict']['summary']['unresolved'],['marcos'])
        self.assertNotIn('marcos',result['conflict']['summary']['confirmed'])
        self.assertEqual(result['conflict']['options'],['recheck_marcos'])
        self.assertEqual(result['hold']['options'],['review_sources'])
        self.assertEqual(result['hold']['summary']['unknown'],['silvestro'])
        self.assertEqual(result['resolved']['options'],['ask_about_letter'])

    def test_conflict_requires_fresh_recheck_not_replaying_or_inventing_choice(self):
        g=self.enter('garond')
        self.assertTrue(self.note(g,'old_marcos_note'))
        m=self.enter('marcos')
        self.assertTrue(self.note(m,'marcos_report'))
        self.assertFalse(self.note(m,'marcos_rechecked'))
        self.assertEqual(self.b.ask(m)['result'],'recheck_moved_store')
        g=self.enter('garond')
        self.assertFalse(self.note(g,'marcos_rechecked'))
        self.assertFalse(self.note(m,'marcos_rechecked'))
        self.assertEqual(self.b.ask(g,'Маркос точно прав')['result'],'clarify')
        self.assertEqual(self.b.ask(g)['result'],'conflicting_marcos')
        m=self.enter('marcos')
        self.assertFalse(self.b.note(m,'marcos_rechecked',authority=object()))
        self.assertTrue(self.note(m,'marcos_rechecked'))
        self.assertEqual(self.b.ask(m)['result'],'storage_rechecked')

    def test_a_witness_cannot_fill_other_groups_and_reloading_drops_old_sources(self):
        f=self.enter('fajeth')
        self.assertFalse(self.note(f,'silvestro_report'))
        self.assertTrue(self.note(f,'fajeth_report'))
        g=self.enter('garond')
        self.assertEqual(self.b.ask(g)['summary']['confirmed'],['fajeth'])
        self.assertEqual(self.b.ask(g)['summary']['unknown'],['marcos','silvestro'])
        self.assertEqual(self.b.ask(g,hold=True)['result'],'hold_conclusion')
        self.assertEqual(self.b.ask(g)['result'],'partial_report')
        self.assertTrue(self.b.load(2,authority=self.auth))
        self.assertEqual(self.b.ask(g)['result'],'stale')
        self.assertIsNone(self.enter('garond'))
        self.assertEqual(self.b.ask(self.enter('garond',epoch=2))['summary']['confirmed'],[])
