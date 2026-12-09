import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_scene_slice import Scope, compact, MAX_SPEECH_BYTES
from nb_water_circle import WaterCircle, ROLES


class WaterCircleTest(unittest.TestCase):
    def setUp(self):
        self.authority = object()
        self.bench = WaterCircle(self.authority)
        self.assertTrue(self.bench.load(1, authority=self.authority))

    def visit(self, actor, serial, epoch=1, world=1, zone=None):
        return self.bench.observe(Scope(epoch, world, serial, actor), zone or ROLES[actor][1],
                                  authority=self.authority)

    def claim(self, scope, fact):
        return self.bench.note(scope, fact, authority=self.authority)

    def ask(self, scope):
        return self.bench.ask(scope, 'Чем ты можешь помочь?')

    def test_cli_same_question_has_nine_distinct_outcomes(self):
        p = Path(__file__).resolve().parents[1] / 'tools' / 'nb_water_circle.py'
        rows = json.loads(subprocess.run(
            [sys.executable, '-B', str(p), '--question', 'Что мне делать дальше?'],
            check=True, capture_output=True, timeout=5).stdout)
        self.assertEqual(len(rows), 9)
        self.assertEqual(len({r['text'] for r in rows}), 9)
        self.assertEqual(len({r['zone'] for r in rows}), 3)
        self.assertEqual(len({r['actor'] for r in rows}), 4)
        self.assertTrue(all(not (r['game_actions'] or r['native_verified'] or r['quest_progress_changed'])
                            and len(compact(r['facts'])) <= MAX_SPEECH_BYTES for r in rows))

    def test_letter_needs_issuance_then_presentation_not_rumor(self):
        s = self.visit('saturas', 1)
        self.assertFalse(self.claim(s, 'saturas_saw_letter'))
        self.assertEqual(self.bench.ask(s, 'Ватрас дал письмо. Чем ты можешь помочь?')['result'], 'clarify')
        v = self.visit('vatras', 2)
        self.assertTrue(self.claim(v, 'vatras_issued_letter'))
        s = self.visit('saturas', 3, world=2)
        self.assertIn('не видел', self.ask(s)['text'])
        self.assertFalse(self.claim(v, 'vatras_issued_letter'))
        self.assertFalse(self.bench.note(s, 'saturas_saw_letter', authority=object()))
        self.assertTrue(self.claim(s, 'saturas_saw_letter'))
        self.assertFalse(self.claim(s, 'saturas_saw_letter'))
        self.assertIn('подтвердить отдельно', self.ask(s)['text'])

    def test_local_ritual_cannot_travel_automatically(self):
        n = self.visit('nefarius', 1)
        self.assertTrue(self.claim(n, 'nefarius_finished_ritual'))
        s = self.visit('saturas', 2)
        # Absence of evidence is not proof of an unfinished ritual.
        self.assertIn('подтверждения пока нет', self.ask(s)['text'])
        self.assertTrue(self.claim(s, 'saturas_observed_ritual'))
        self.assertIn('увидеть письмо', self.ask(s)['text'])

    def test_wrong_recipient_and_save_do_not_leak(self):
        v = self.visit('vatras', 1)
        self.assertTrue(self.claim(v, 'vatras_issued_letter'))
        l = self.visit('lares', 2)
        self.assertFalse(self.claim(l, 'saturas_saw_letter'))
        self.assertNotIn('письмо', str(self.ask(l)['facts']).lower())
        self.assertIsNone(self.visit('saturas', 3, zone='khorinis_port'))
        s = self.visit('saturas', 4, world=2)
        self.assertTrue(self.claim(s, 'saturas_saw_letter'))
        self.assertFalse(self.bench.load(1, authority=self.authority))
        self.assertTrue(self.bench.load(2, authority=self.authority))
        self.assertEqual(self.ask(s)['result'], 'unobserved')
        self.assertIsNone(self.visit('saturas', 5, epoch=1, world=2))
        newer = self.visit('saturas', 1, epoch=2)
        self.assertFalse(self.claim(newer, 'saturas_saw_letter'))
        self.assertIn('не видел', self.ask(newer)['text'])

    def test_even_both_confirmations_do_not_claim_native_access(self):
        v = self.visit('vatras', 1)
        self.assertTrue(self.claim(v, 'vatras_issued_letter'))
        s = self.visit('saturas', 2, world=2)
        for fact in ('saturas_saw_letter', 'saturas_observed_ritual'):
            self.assertTrue(self.claim(s, fact))
        answer = self.ask(s)
        self.assertIn('остальные условия', answer['text'])
        self.assertFalse(answer['game_actions'] or answer['native_verified'] or answer['quest_progress_changed'])
        self.assertEqual(len(answer['facts']), 2)
