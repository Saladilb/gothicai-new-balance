from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_city_masters_account import Account, SEATS, Visit
from nb_scene_dialogue_wire import RecordingStub, dialogue

CLI = Path(__file__).resolve().parents[1] / 'tools' / 'nb_scene_dialogue_wire.py'


class DialogueWireTest(unittest.TestCase):
    def cli(self,scene,state,*args):
        return subprocess.check_output([sys.executable,'-B',str(CLI),'--scene',scene,'--state',state,*args])

    def test_exact_golden_and_returned_fingerprint(self):
        for scene, literal in {
            'masters':'{"allowed_replies":["bosper_heard"],"allowed_topics":["о ремесле","чему Боспер может научить"],"chapter":1,"evidence":["heard:matteo_settled"],"npc":"bosper","player_claim":"payment_claimed","scene":"masters","schema":"gothic.local-dialogue.v1"}',
            'bennet':'{"allowed_replies":["thanks_for_help"],"allowed_topics":["talk_about_work"],"chapter":3,"evidence":["local:returned_to_forge","local:your_help_recognized"],"npc":"bennet_forge","player_claim":"help_claimed","scene":"bennet","schema":"gothic.local-dialogue.v1"}',
        }.items():
            with self.subTest(scene=scene):
                actual = self.cli(scene,'confirmed','--wire')
                self.assertEqual(actual,literal.encode('utf-8'))
                self.assertEqual(actual,self.cli(scene,'confirmed','--wire'))
                summary = json.loads(self.cli(scene,'confirmed'))
                self.assertEqual(summary['stub_requests'],1)
                self.assertEqual(summary['reply']['bytes'],len(actual))
                self.assertEqual(summary['reply']['sha256'],sha256(actual).hexdigest())
                self.assertTrue(summary['reply']['text'])
                self.assertFalse(summary['reply']['engine_changed'])

    def test_cli_separates_claim_unshared_and_confirmed(self):
        for scene, expectation in {
            'masters': [([], 'bosper_local'), ([], 'bosper_local'), (['heard:matteo_settled'], 'bosper_heard')],
            'bennet': [([], 'need_local_confirmation'), (['local:returned_to_forge'], 'back_not_attributed'),
                       (['local:returned_to_forge','local:your_help_recognized'], 'thanks_for_help')],
        }.items():
            for state, (facts, cue) in zip(('claim','unshared','confirmed'),expectation):
                with self.subTest(scene=scene,state=state):
                    data = self.cli(scene,state,'--wire')
                    p = json.loads(data)
                    self.assertNotEqual(p['player_claim'],'none')
                    self.assertEqual(p['evidence'],facts)
                    self.assertEqual(p['allowed_replies'],[cue])
                    self.assertNotIn(b'private-save',data)
                    self.assertNotIn(b'funded',data)
                    self.assertNotIn(b'journal_presented',data)
            self.assertEqual(self.cli(scene,'reload','--wire'),b'')
            self.assertEqual(json.loads(self.cli(scene,'reload')),{'reply':None,'stub_requests':0})

    def test_recipient_bound_and_claim_counterfactual(self):
        auth=object(); a=Account(auth); stub=RecordingStub()
        self.assertTrue(a.load('sandbox-private',1,observer=auth))
        def go(npc,serial):
            v=Visit('sandbox-private',1,serial,npc,SEATS[npc],1)
            self.assertTrue(a.observe(v,observer=auth))
            return v
        m=go('matteo',1); self.assertTrue(a.payment(m,'hero',observer=auth))
        g=go('gritta',2); self.assertTrue(a.heard_matteo(g,'matteo',observer=auth))
        self.assertEqual(dialogue(a,g,stub)['cue'],'thanks')
        self.assertIn(b'heard:matteo_hero_funded',stub.payloads[-1])
        h=go('harad',3); self.assertTrue(a.heard_matteo(h,'matteo',observer=auth))
        self.assertEqual(dialogue(a,h,stub)['cue'],'harad_heard')
        self.assertEqual(dialogue(a,h,stub,claim='payment_claimed')['cue'],'harad_heard')
        without, with_claim = map(json.loads,stub.payloads[-2:])
        self.assertEqual(with_claim.pop('player_claim'),'payment_claimed')
        self.assertEqual(without.pop('player_claim'),'none')
        self.assertEqual(without,with_claim)
        self.assertEqual(without['evidence'],['heard:matteo_settled'])
        self.assertEqual(without['allowed_topics'],['что Харад ценит в работнике','отдельные условия Харада'])
        for bad in (g,replace(h),replace(h,save='different')):
            self.assertIsNone(dialogue(a,bad,stub))
        self.assertIsNone(dialogue(a,h,stub,claim='сырой текст'))
        self.assertEqual(len(stub.payloads),3)
        b=go('bosper',4)
        self.assertEqual(dialogue(a,b,stub)['cue'],'bosper_local')
        self.assertNotIn(b'funded',stub.payloads[-1])
