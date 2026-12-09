from pathlib import Path
import subprocess
import sys
import unittest

from nb_harbor_martin_handoff import HarborHandoff


class HandoffTest(unittest.TestCase):
    def prepared(self, who):
        h = HarborHandoff()
        for key in ('inspect', who, 'share', 'prepare'):
            h.select(key)
        return h

    def test_committed_sort_enables_only_method(self):
        h = self.prepared('baltram')
        h.select('confirm')
        h.select('back')
        h.select('martin')
        h.select('terms')
        self.assertIn('apply_sort', h.options())
        self.assertNotIn('reconcile', h.options())
        self.assertNotIn('collect', h.options())
        h.select('apply_sort')
        self.assertIn('reconcile', h.options())
        self.assertEqual(h.stock, 3)
        self.assertNotIn('collect', h.options())

    def test_each_non_sort_or_cancel_still_has_ordinary_route(self):
        for whom, commit in (('baltram', 'cancel'), ('matteo','confirm'), ('lares','confirm')):
            with self.subTest(who=whom):
                h = self.prepared(whom)
                for step in (commit,'back','martin','terms'):
                    h.select(step)
                self.assertNotIn('apply_sort', h.options())
                h.select('covers')
                self.assertNotIn('reconcile', h.options())
                h.select('count')
                self.assertIn('рекомендации', h.select('reconcile'))
                self.assertIn('collect', h.options())

    def test_retelling_and_collection_are_not_presentation(self):
        h = HarborHandoff()
        self.assertIn('Без гражданства', h.select('andre'))
        self.assertNotIn('present', h.options())
        for k in ('quay','martin','terms','count','covers','reconcile','collect','quay'):
            h.select(k)
        self.assertIn('Без гражданства', h.select('andre'))
        self.assertIn('обсудить', h.select('present').lower().replace('обсудим','обсудить'))
        self.assertNotIn('present', h.options())
        self.assertEqual(h.stock, 4)

    def test_letters_do_not_cross_independent_offline_runs(self):
        a = HarborHandoff()
        for k in ('martin','terms','count','covers','reconcile','collect'):
            a.select(k)
        b = HarborHandoff()
        b._letter = a._letter  # Simulate internal handoff mix-up, never exposed as input.
        b.select('andre')
        self.assertIn('не относится', b.select('present'))
        self.assertIn('Без гражданства', b.select('ask_route'))

    def test_actual_numeric_cli_two_complete_paths(self):
        script = Path(__file__).resolve().parents[1] / 'tools/nb_player_step_bench.py'
        # Legacy inspect→Balthram→share→prepare→confirm→back, then Martin and Andre.
        paths = [
            ('4 2 2 2 2 2 5 3 3 3 3 2 6 3 q', 'знакомый приём'),
            ('6 3 3 3 3 3 2 7 3 q', 'Пересчитаны'),
        ]
        for sequence, verb in paths:
            with self.subTest(sequence=sequence):
                p = subprocess.run([sys.executable, '-B', str(script), '--harbor-allocation'],
                                   input='\n'.join(sequence.split())+'\n', capture_output=True,
                                   text=True, check=True, timeout=5)
                self.assertIn(verb, p.stdout)
                self.assertIn('Основание для разговора о приёме есть', p.stdout)
                self.assertNotIn('сейчас недоступен', p.stdout)
