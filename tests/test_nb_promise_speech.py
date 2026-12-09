import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_promise_reactions import PromiseBench
from nb_promise_speech import reply

class PromiseSpeechTests(unittest.TestCase):
    def setUp(self):
        self.auth = object()
        self.b = PromiseBench(self.auth)
        self.b.load(1,authority=self.auth)
        self.turn = self.b.observe(Scope(1,1,1,'jack'),'khorinis_lighthouse',5,authority=self.auth)

    def test_cli_matrix_same_policy_in_three_scenes(self):
        p = Path(__file__).resolve().parents[1]/'tools'/'nb_promise_speech.py'
        rows = json.loads(subprocess.run([sys.executable,'-B',str(p)],check=True,capture_output=True,timeout=5).stdout)
        self.assertEqual(len(rows),30)
        routes = dict(generic='local_status',local='local_status',quoted='no_local_status',
                      denied='no_local_status',negative_question='no_local_status',
                      claim='fallback',unrelated='fallback',conflict='ask_repeat',
                      matching_transcript='local_status',observed='local_status')
        for r in rows:
            self.assertEqual(r['route'],routes[r['case']])
            self.assertFalse(r['native_verified'] or r['game_actions'] or r['quest_progress_changed'])
            if r['route']=='local_status':
                self.assertEqual(r['state'],'kept' if r['case']=='observed' else 'pending')
            else:
                self.assertEqual(r['facts'],[])

    def test_normal_phrasings_request_status_not_choice(self):
        for text in ('Как там с моим обещанием?', 'Что же я тебе обещал?',
                     'На чём мы договорились?', 'Наш уговор всё ещё в силе?',
                     'Ну, как там со сменщиком маяка?'):
            with self.subTest(text=text):
                self.assertEqual(reply(self.b,self.turn,text)['state'],'none')
        self.assertEqual(reply(self.b,self.turn,'Я обещаю найти сменщика.')['route'],'fallback')
        self.assertEqual(self.b.ask(self.turn)['state'],'none')

    def test_other_scene_and_reload_deny_stale_tokens(self):
        self.assertEqual(reply(self.b,self.turn,'Как там с доставкой фрагментов?')['route'],'fallback')
        self.b.load(2,authority=self.auth)
        status = reply(self.b,self.turn,'О чём мы договорились?')
        self.assertEqual((status['route'],status['facts']),('stale',[]))

    def test_metadata_cannot_raise_authority_or_leak_data(self):
        for asr in ({'confidence':'unknown','alternatives':[]}, {'confidence':'low','alternatives':[]},
                    {'confidence':'high','alternatives':['Я обещал.']}, {'confidence':'high'}):
            status = reply(self.b,self.turn,'Что с обещанием?',asr=asr)
            self.assertEqual((status['route'],status['facts']),('ask_repeat',[]))
        status = reply(self.b,self.turn,'Я уже всё отдал.',asr={'confidence':'high','alternatives':[]})
        self.assertEqual(status['route'],'fallback')
        self.assertEqual(self.b.ask(self.turn)['state'],'none')
