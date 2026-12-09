from pathlib import Path
import subprocess
import sys
import unittest

from nb_player_step_bench import Menu


def keys(menu):
    return [option.key for option in menu.options()]


class RegionalPlayerSlots(unittest.TestCase):
    def setUp(self):
        self.menu = Menu(regional=True)
        self.menu.choose('pirates')

    def take(self, *steps):
        for step in steps:
            self.assertTrue(self.menu.choose(step), (step, keys(self.menu)))

    def find_book(self):
        self.take('ask_samuel', 'ask_for_lead', 'inspect_canyon_if_you_choose', 'inspect_if_present')

    def test_pirate_disclosure_depends_on_actual_player_choice_and_local_observation(self):
        self.assertFalse(self.menu.choose('show_ledger'))
        self.find_book()
        self.take('keep_private')
        self.assertNotIn('ask_about_entries', keys(self.menu))
        self.take('back', 'pirates', 'show_ledger', 'ask_about_entries')
        self.assertIn('записи мои', self.menu.message())
        self.take('back', 'pirates')
        self.assertNotIn('ask_about_entries', keys(self.menu))
        self.assertIn('show_ledger', keys(self.menu))

    def test_scope_and_reset_in_other_region(self):
        self.find_book()
        self.take('ask_francis_about_ledger', 'show_ledger', 'back', 'recon', 'oric')
        self.assertFalse(self.menu.choose('cipher'))
        self.assertFalse(self.menu.choose('show_ledger'))
        self.take('observe_local', 'cipher', 'observe_local')
        self.assertIn('Мы с Родом', self.menu.message())
        self.take('back', 'recon', 'oric')
        self.assertFalse(self.menu.choose('cipher'))
        self.take('back', 'pirates')
        self.assertIn('show_ledger', keys(self.menu))
        self.assertNotIn('ask_about_entries', keys(self.menu))

    def test_actual_numbered_cli_keeps_invalid_move_in_place(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_player_step_bench.py'
        result = subprocess.run([sys.executable, '-B', str(script), '--regional'],
                                input='4\n1\ncipher\n1\n1\n1\nq\n',
                                text=True, capture_output=True, check=True, timeout=5).stdout
        self.assertIn('Яркендар: что показать Фрэнсису', result)
        self.assertIn('Этот ход сейчас недоступен', result)
        self.assertIn('Мы с Родом', result)
        self.assertEqual(keys(Menu()), ['ledger', 'hunters'])

    def test_numeric_pirate_cli_performs_the_player_choices(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_player_step_bench.py'
        result = subprocess.run([sys.executable, '-B', str(script), '--regional'],
                                input='3\n1\n1\n1\n1\n1\n1\n1\nq\n',
                                text=True, capture_output=True, check=True, timeout=5).stdout
        self.assertIn('Самуэль:', result)
        self.assertIn('В тайнике осмотрена расчётная книга', result)
        self.assertIn('Фрэнсис: Книга передо мной', result)
        self.assertNotIn('Этот ход сейчас недоступен', result)
