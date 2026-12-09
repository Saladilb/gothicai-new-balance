from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_scene_dialogue_wire import RecordingStub, scenario
from nb_scene_dialogue_speech import speech

CLI = Path(__file__).resolve().parents[1] / 'tools' / 'nb_scene_dialogue_speech.py'
OLD_CLI = CLI.with_name('nb_scene_dialogue_wire.py')


class SpeechTest(unittest.TestCase):
    def cli(self,scene,state,text,*args):
        return subprocess.check_output([sys.executable,'-B',str(CLI),'--scene',scene,'--state',state,
                                        '--say',text,*args])

    def test_exact_bytes_from_normal_phrases_and_current_outcome(self):
        rows = {
            'masters': (['Маттео уже получил оплату?', 'Слушай, этот долг уже погасили?'],
                        'Я сама заплатила по долгу Маттео.', 'bosper_heard',
                        '7d5c72d6e32d2c8ad20be8e240d71865027cddf3d9998494fa92637a865846c4'),
            'bennet': (['Ты знаешь, кто помог тебе выйти?', 'Кто помог Беннету выбраться из тюрьмы?'],
                       'Я помог тебе выйти из тюрьмы.', 'thanks_for_help',
                       '9ccbd09fa3ad1c06d2198f64e462f7d928231b3b5580bd76671649dd6ab3be9e'),
        }
        for scene,(questions,assertion,cue,golden) in rows.items():
            with self.subTest(scene=scene):
                q, q2 = (self.cli(scene,'confirmed',t,'--wire') for t in questions)
                c = self.cli(scene,'confirmed',assertion,'--wire')
                self.assertEqual(q,q2)
                self.assertEqual(sha256(q).hexdigest(),golden)
                old = subprocess.check_output([sys.executable,'-B',str(OLD_CLI),'--scene',scene,
                                               '--state','confirmed','--wire'])
                self.assertEqual(c,old)
                d1,d2=json.loads(q),json.loads(c)
                self.assertEqual(d1.pop('player_claim'),'none')
                self.assertNotEqual(d2.pop('player_claim'),'none')
                self.assertEqual(d1,d2)
                self.assertNotIn(assertion.encode(),c)
                answer=json.loads(self.cli(scene,'confirmed',questions[0]))
                self.assertEqual(answer['reply']['cue'],cue)
                self.assertTrue(answer['reply']['topics'])
                self.assertEqual(answer['reply']['sha256'],golden)

    def test_uncertain_speech_never_dispatches_even_when_facts_exist(self):
        cases = {
            'masters': {'Долг не оплатили?':'negative','Ли сказал: «Долг закрыт»':'reported',
                        'Долг вроде закрыли?':'uncertain','Что с ритуалом?':'other_topic',
                        'Я заплатил за ужин.':'clarify','Долг Маттео? Где Хаген?':'other_topic',
                        'Долг Маттео или долг Гритты?':'clarify'},
            'bennet': {'Я не помог Беннету.':'negative','Ли говорил, что помог Беннету.':'reported',
                       'Вроде я помог выйти из тюрьмы.':'uncertain','Где доспех Беннета?':'other_topic',
                       'Я помог поменять колесо.':'clarify','О Беннете. Что дальше?':'clarify'},
        }
        for scene,questions in cases.items():
            b,turn=scenario(scene,'confirmed')
            for q,kind in questions.items():
                with self.subTest(scene=scene,q=q):
                    stub=RecordingStub()
                    reply=speech(b,turn,q,stub)
                    self.assertEqual(reply['route'],kind)
                    self.assertEqual(stub.payloads,[])
                    self.assertIsNone(reply['reply'])

    def test_claim_never_promotes_unshared_evidence_or_stale_handle(self):
        cases=(('masters','Я оплатил долг Маттео.','bosper_local',[]),
               ('bennet','Я помог тебе выйти из тюрьмы.','back_not_attributed',['local:returned_to_forge']))
        for kind,words,cue,evidence in cases:
            b,t=scenario(kind,'unshared')
            stub=RecordingStub()
            answer=speech(b,t,words,stub)
            self.assertEqual(answer['route'],'claim')
            self.assertEqual(answer['reply']['cue'],cue)
            self.assertEqual(json.loads(stub.payloads[-1])['evidence'],evidence)
            old,turn=scenario(kind,'reload')
            self.assertEqual(speech(old,turn,words,stub)['route'],'stale')
            self.assertEqual(len(stub.payloads),1)
            self.assertEqual(self.cli(kind,'reload',words,'--wire'),b'')

    def test_conflicting_transcript_and_wrong_scene_do_not_dispatch(self):
        b,t=scenario('bennet','confirmed')
        s=RecordingStub()
        words='Ты знаешь, кто помог тебе выйти?'
        self.assertEqual(speech(b,t,words,s,asr={'confidence':'high','alternatives':['Ты знаешь, кто не помог тебе выйти?']})['route'],'uncertain')
        self.assertEqual(speech(b,t,words,s,asr={'confidence':'low','alternatives':[]})['route'],'uncertain')
        m,m_turn=scenario('masters','confirmed')
        self.assertEqual(speech(b,m_turn,words,s)['route'],'stale')
        self.assertEqual(speech(m,t,words,s)['route'],'stale')
        self.assertEqual(s.payloads,[])
