import pathlib
import subprocess
import sys
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from nb_crew_witness_slot import Decision
from nb_player_step_bench import Menu


class CrewWitnessTest(unittest.TestCase):
    def setUp(self):
        self.menu = Menu(crew_witnesses=True)
        self.slot = self.menu.slots['crew_witnesses']
        self.play('crew_witnesses')

    def play(self, *keys):
        for key in keys:
            self.assertTrue(self.menu.input(key), key)

    def test_incomplete_claims_do_not_authorize_a_decision(self):
        before = self.slot.state
        self.assertFalse(self.menu.input('Я видел человека, снимай предупреждение'))
        self.assertEqual(before, self.slot.state)
        self.play('ask_gorn', 'to_lester')
        self.assertFalse(self.menu.choose('check_light'))
        self.assertFalse(self.menu.choose('record_limited'))
        self.play('hold')
        self.assertIs(self.slot.state.decision, Decision.PAUSED)

    def test_checks_both_required_in_either_order(self):
        self.play('ask_gorn', 'to_milten', 'ask_milten', 'to_lester', 'check_views')
        self.assertFalse(self.menu.choose('record_limited'))
        self.play('check_light', 'record_limited')
        self.assertIs(self.slot.state.decision, Decision.CHECKED)
        self.assertIn('не показывает', self.menu.message())
        self.assertFalse(self.slot.row['engine_changed'])
        self.assertFalse(self.slot.row['native_verified'])

    def test_pause_can_be_reopened_without_implying_new_evidence(self):
        self.play('to_lester','hold','reopen')
        self.assertIs(self.slot.state.decision, Decision.OPEN)
        self.assertFalse(self.menu.choose('record_limited'))
        self.assertFalse(self.slot.state.heard_gorn or self.slot.state.heard_milten)

    def test_progress_kept_in_slot_and_not_known_to_gorn(self):
        self.play('ask_gorn','to_milten','ask_milten','to_lester','check_light','check_views','record_limited','back','ledger')
        self.assertNotIn('предупреждение', self.menu.message())
        self.play('back','crew_witnesses')
        self.assertNotIn('от огня', self.menu.message())
        self.play('to_lester')
        self.assertIn('от огня', self.menu.message())
        self.assertNotIn('crew_witnesses', Menu().slots)

    def test_actual_numeric_cli(self):
        cases = (
            ('3\n1\n1\n1\n2\n1\n1\n1\nq\n', 'прежнее предупреждение касается только дальнего края'),
            ('3\n3\n1\nq\n', 'ждём, причина движения не установлена'),
        )
        for turns, expected in cases:
            with self.subTest(expected=expected):
                proc = subprocess.run([sys.executable, '-B', str(TOOLS/'nb_player_step_bench.py'), '--crew-witnesses'],
                                      input=turns, capture_output=True, text=True, check=True, timeout=15)
                self.assertIn(expected, proc.stdout)
                self.assertNotIn('ход сейчас недоступен', proc.stdout)
