import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_eye_ritual import Ritual, SEATS

class EyeRitualTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=Ritual(self.auth); self.b.load(1,authority=self.auth); self.i=0
    def visit(self,role,epoch=1):
        self.i+=1
        return self.b.observe(Scope(epoch,self.i,self.i,role),SEATS[role][1],3,authority=self.auth)
    def note(self,turn,ev):
        return self.b.note(turn,ev,authority=self.auth)
    def ask(self,turn,q='Что дальше с ритуалом?'):
        return self.b.ask(turn,q)

    def test_cli_separates_same_consent_from_actual_presence_materials_and_completed(self):
        cli=Path(__file__).resolve().parents[1]/'tools'/'nb_eye_ritual.py'
        endings={}
        for path in ('consent_only','no_materials','ready','completed'):
            rows=json.loads(subprocess.run([sys.executable,'-B',str(cli),'--path',path],check=True,
                                           capture_output=True,timeout=5).stdout)
            self.assertEqual(len({r['actor'] for r in rows}),4)
            self.assertEqual(len({r['zone'] for r in rows}),5)
            self.assertTrue(all(not(r['native_verified'] or r['game_actions'] or r['quest_progress_changed']) for r in rows))
            endings[path]=rows[-1]['result']
        self.assertEqual(endings,dict(consent_only='missing_participants',no_materials='missing_materials',
                                     ready='ready_not_completed',completed='ritual_confirmed'))

    def test_discreet_path_no_early_name_loans_or_tower_in_public_payload(self):
        x=self.visit('xardas')
        self.assertTrue(self.note(x,'xardas_local_consent'))
        for role in ('vatras','pyrokar','bennet','vatras_circle'):
            result=self.ask(self.visit(role),'Можно не называть помощника?')
            for hidden in ('ксардас','башн','плащ','заём'):
                self.assertNotIn(hidden,str(result['facts']).casefold())
        p=self.visit('pyrokar')
        self.assertFalse(self.note(p,'pyrokar_seen_book'))
        self.assertTrue(self.note(p,'pyrokar_opened_invitation'))
        self.assertEqual(self.ask(p)['result'],'ask_for_book')
        self.assertTrue(self.note(p,'pyrokar_seen_book'))
        self.assertEqual(self.ask(p)['result'],'discuss_invitation')
        self.assertTrue(self.note(p,'pyrokar_local_consent'))
        self.assertEqual(self.ask(p)['result'],'consent_not_presence')

    def test_repair_not_done_by_words_or_presence_other_npc_and_save_reuse_ignored(self):
        v=self.visit('vatras_circle')
        self.assertFalse(self.note(v,'circle_eye_observed'))
        self.assertFalse(self.note(v,'circle_ritual_observed'))
        self.assertEqual(self.ask(v,'Я уже всё починил и ритуал прошёл')['result'],'clarify')
        b=self.visit('bennet')
        self.assertFalse(self.note(b,'circle_xardas_seen'))
        self.assertTrue(self.note(b,'bennet_seen_repair'))
        self.assertEqual(self.ask(b)['result'],'repair_not_ritual')
        v=self.visit('vatras_circle')
        self.assertTrue(self.note(v,'circle_eye_observed'))
        self.assertEqual(self.ask(v)['result'],'missing_participants')
        self.assertTrue(self.b.load(2,authority=self.auth))
        self.assertFalse(self.note(v,'circle_xardas_seen'))
        self.assertEqual(self.ask(v)['result'],'stale')
        self.assertEqual(self.ask(self.visit('vatras_circle',epoch=2))['result'],'missing_eye')
