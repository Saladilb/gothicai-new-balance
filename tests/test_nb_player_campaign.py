import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_player_campaign import Run, STAGES

CLI = Path(__file__).resolve().parents[1] / 'tools' / 'nb_player_campaign.py'


class PlayerCampaignTest(unittest.TestCase):
    def play(self, *choices):
        p = subprocess.run([sys.executable, '-B', str(CLI), '--choices', *choices],
                           capture_output=True, check=True, text=True)
        return [json.loads(row) for row in p.stdout.splitlines()]

    def test_four_real_cli_walks(self):
        matrix = {
            'deliver resolved recognized arrived': ('delivered', 'discuss_letter', 'thanks_for_help', 'arrived_not_finished'),
            'archive hold review selected': ('archived', 'hold_conclusion', 'evidence_pending', 'needs_quay_checks'),
            'decline conflict rumor quay': ('no_letter', 'conflicting_marcos', 'crew_rumor', 'quay_ready_not_departed'),
            'deliver partial reload declined': ('delivered', 'partial_report', 'crew_concern', 'needs_captain'),
        }
        for args, results in matrix.items():
            with self.subTest(path=args):
                rows = self.play(*args.split())
                self.assertEqual(tuple(r['trace'][-1]['result'] for r in rows), results)
                self.assertEqual([r['chapter'] for r in rows], [1, 2, 3, 5])
                self.assertEqual([r['next_is_manual_snapshot'] for r in rows], [True, True, True, False])
                self.assertTrue(all(not r['changes_engine'] and not r['native_verified'] and
                                    not r['imports_previous_facts'] for r in rows))

    def test_letter_never_unlocks_another_chapter_or_blocks_the_gate(self):
        a = self.play('deliver','partial','hold','selected')
        b = self.play('decline','partial','hold','selected')
        self.assertEqual(a[1:], b[1:])
        self.assertTrue(b[0]['trace'][0]['ordinary_gate_fixture'])
        self.assertEqual(b[0]['trace'][0]['fixture_outcome']['received'], 0)

    def test_bad_choice_cannot_advance_and_interactive_recovers(self):
        r = Run()
        with self.assertRaises(ValueError):
            r.choose('recognized')
        self.assertEqual(r.cursor, 0)
        p = subprocess.run([sys.executable,'-B',str(CLI)], input='recognized\n3\nq\n',
                           capture_output=True, text=True, check=True)
        self.assertIn('В главе 1 доступны', p.stdout)
        self.assertIn('Глава 2', p.stdout)
        self.assertNotIn('Глава 3', p.stdout)

    def test_every_registered_choice_executes_in_correct_scene(self):
        defaults = ('decline','partial','hold')
        for index, (_, _, options) in enumerate(STAGES):
            for choice in options:
                with self.subTest(choice=choice, stage=index):
                    r = Run()
                    for previous in defaults[:index]:
                        r.choose(previous)
                    row = r.choose(choice, captain='jorgen')
                    self.assertTrue(row['trace'])
                    self.assertTrue(all(x['result'] != 'stale' for x in row['trace']))
