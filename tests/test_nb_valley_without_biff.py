import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_valley_without_biff import play


class ValleyWithoutBiff(unittest.TestCase):
    def test_choice_without_penalty_has_distinct_executed_paths(self):
        direct = play('recon')
        decline = play('decline_biff')
        self.assertEqual(direct['transitions'], ['oric', 'cipher'])
        self.assertEqual(decline['transitions'], ['biff', 'garond', 'oric', 'cipher'])
        self.assertIsNone(direct['refusal'])
        self.assertIn('Нанимать не буду', decline['refusal']['player'])
        self.assertIn('ни о чём не договорились', decline['refusal']['biff'])
        terms, = [r for r in decline['rows'] if r['stage'] == 'heard_terms']
        self.assertEqual((terms['actor'], terms['result']), ('Бифф', 'paid_candidate'))
        after, = [r for r in decline['rows'] if r['stage'] == 'returned_after_refusal']
        self.assertEqual(after['options'], direct['rows'][0]['options'])
        self.assertIn('biff', after['options'])
        self.assertEqual(terms['result'], 'paid_candidate')
        self.assertEqual([r['result'] for r in decline['rows'][-2:]], ['scout_lead', 'local_support'])
        for key in ('actor', 'outcome', 'next_step'):
            self.assertEqual(decline[key], direct[key])
        self.assertEqual(direct['outcome'], 'local_support')

    def test_unavailable_step_does_not_consume_ordinary_retry(self):
        trace = play('retry_recon')
        before, = [r for r in trace['rows'] if r['stage'] == 'missing_recon']
        self.assertEqual(before['result'], 'needs_scout')
        self.assertNotIn('cipher', before['options'])
        self.assertEqual(trace['transitions'], ['oric', 'cipher'])
        self.assertEqual(trace['rows'][-1], play('recon')['rows'][-1])

    def test_actual_cli_has_no_authority_flags(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_valley_without_biff.py'
        command = [sys.executable, '-B', str(script), '--path', 'decline_biff']
        trace = json.loads(subprocess.check_output([*command, '--json']))
        for key in ('game_actions', 'native_verified', 'quest_progress_changed', 'hire_or_payment_simulated'):
            self.assertIs(trace[key], False)
        text = subprocess.check_output(command, text=True)
        for word in ('Бифф', 'Орик', 'Сайфер', 'Нанимать не буду'):
            self.assertIn(word, text)
