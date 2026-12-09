from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_pirate_cache_choice import CacheCase, SEATS, Scope
from nb_scene_dialogue_wire import RecordingStub, dialogue

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_pirate_wire_demo.py'


class PirateWireTest(unittest.TestCase):
    def cli(self, state, *extra):
        return subprocess.check_output([sys.executable,'-B',str(CLI),'--state',state,*extra])

    def test_exact_refusal_and_unchanged_private_cases(self):
        golden=b'{"allowed_replies":["francis_refusal"],"allowed_topics":["leave"],"chapter":2,"evidence":[],"npc":"francis","player_claim":"none","scene":"pirates","schema":"gothic.local-dialogue.v1"}'
        for state in ('refused','hearsay','private','return'):
            with self.subTest(state=state):
                self.assertEqual(self.cli(state,'--wire'),golden)
                self.assertEqual(self.cli(state,'--wire','--say','Я показал книгу: СЕКРЕТ, ПЛАТЕЛЬЩИК, ТАЙНИК'),golden)
        for state in ('closed','reload'):
            self.assertEqual(self.cli(state,'--wire'),b'')
            self.assertEqual(json.loads(self.cli(state)),{'reply':None,'stub_requests':0})

    def test_exact_witness_and_replies(self):
        cases={
            'samuel':('5216b5f6b489170077523d8c6a4053a1da0225fcad92f8a1dde1c389051e12d2','samuel_hearsay','ask_what_was_heard'),
            'shown':('eb69e438488b0d37e72569d49fe639f6016e1d2ddff3b7d2560b6dee9fae71e6','ledger_in_view','ask_about_entries'),
            'entries':('969d77032a453f87e61bd2f4d04bc32c74c7b0f8a0938bba68d2fbcd5af61aa9','entries_disputed','leave_without_agreement'),
        }
        for state,(pin,cue,topic) in cases.items():
            body=self.cli(state,'--wire')
            d=json.loads(body)
            self.assertEqual(sha256(body).hexdigest(),pin)
            self.assertIn(topic,d['allowed_topics'])
            reply=json.loads(self.cli(state))['reply']
            self.assertEqual(reply['cue'],cue)
            self.assertEqual(reply['sha256'],pin)
            self.assertEqual(reply['bytes'],len(body))
            self.assertFalse(reply['engine_changed'])
            self.assertNotIn(b'canyon',body)
            self.assertNotIn(b'funded',body)
        self.assertIn('заброшенную шахту',json.loads(self.cli('samuel_topic'))['reply']['text'])
        self.assertNotIn('заброшенную шахту'.encode(),self.cli('samuel_topic','--wire'))

    def test_shared_api_does_not_execute_actions_and_new_turn_needs_new_disclosure(self):
        obs=object(); b=CacheCase(obs); stub=RecordingStub()
        self.assertTrue(b.load(1,observer=obs))
        def go(actor,serial):
            turn=Scope(1,serial,serial,actor)
            self.assertTrue(b.observe(turn,SEATS[actor],2,observer=obs))
            return turn
        c=go('cache',1)
        self.assertTrue(b.observe_ledger(c,observer=obs))
        f=go('francis',2)
        for action in ('show_ledger','ask_about_entries','leave_without_agreement'):
            self.assertIsNone(dialogue(b,f,stub,topic=action))
        self.assertIsNone(dialogue(b,replace(f),stub))
        self.assertEqual(stub.payloads,[])
        b.talk(f,'show_ledger')
        self.assertEqual(dialogue(b,f,stub,topic='ask_about_entries')['cue'],'entries_disputed')
        b.talk(f,'leave_without_agreement')
        self.assertIsNone(dialogue(b,f,stub))
        samuel=go('samuel',3)
        self.assertEqual(dialogue(b,samuel,stub)['cue'],'samuel_hearsay')
        self.assertNotIn(b'ledger',stub.payloads[-1])
        new=go('francis',4)
        self.assertIsNone(dialogue(b,f,stub))
        self.assertIsNone(dialogue(b,new,stub,topic='ask_about_entries'))
        self.assertEqual(dialogue(b,new,stub)['cue'],'francis_refusal')
        self.assertEqual(len(stub.payloads),3)
