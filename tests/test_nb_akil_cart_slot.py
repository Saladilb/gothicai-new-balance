"""Actual shared menu and state consequences for the invented farm transport."""
import subprocess
import sys
from pathlib import Path
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from nb_player_step_bench import Menu


class FarmCartTests(unittest.TestCase):
    def play(self, *keys):
        menu = Menu(farm_carts=True)
        for key in ('farm_carts', *keys):
            self.assertTrue(menu.input(key), key)
        return menu, menu.slots['farm_carts']

    def test_repair_requires_check_and_consumes_the_only_board(self):
        m, slot = self.play('visit_egill')
        self.assertFalse(m.input('use_board'))
        for key in ('check_axle','use_board','visit_akil','run_delivery'):
            self.assertTrue(m.input(key))
        self.assertEqual(slot.state.boards, 0)
        self.assertTrue(slot.state.repaired and slot.state.delivered)
        self.assertFalse(m.input('run_delivery'))
        self.assertIn('своя телега', m.message())
        self.assertTrue(m.input('visit_ehnim'))
        self.assertFalse(m.input('borrow_cart'))
        self.assertIn('ещё не давал', m.message())

    def test_borrowed_cart_leaves_obligation_and_preserves_board(self):
        m, slot = self.play('visit_ehnim','borrow_cart','visit_akil','run_delivery')
        self.assertTrue(slot.state.borrowed and slot.state.delivered)
        self.assertFalse(slot.state.returned or slot.state.repaired)
        self.assertEqual(slot.state.boards, 1)
        self.assertIn('спроси Энима', m.message())
        self.assertFalse(m.input('я уже вернул'))
        self.assertTrue(m.input('visit_ehnim'))
        self.assertTrue(m.input('bring_cart_back'))
        self.assertIn('Больше ничего не должен', m.message())
        self.assertFalse(m.input('bring_cart_back'))
        self.assertTrue(m.input('visit_akil'))
        self.assertIn('доска осталась', m.message())
        self.assertTrue(slot.state.returned)

    def test_other_actors_do_not_know_borrow_or_return_without_observation(self):
        m, slot = self.play('visit_egill','check_axle')
        egill_line = m.message()
        for key in ('visit_akil','visit_ehnim','borrow_cart','visit_akil','visit_egill'):
            self.assertTrue(m.input(key))
        self.assertEqual(egill_line, m.message())
        for key in ('visit_akil','run_delivery'):
            self.assertTrue(m.input(key))
        akil_line = m.message()
        for key in ('visit_ehnim','bring_cart_back','visit_akil'):
            self.assertTrue(m.input(key))
        self.assertEqual(akil_line, m.message())
        self.assertTrue(slot.state.returned)

    def test_return_before_trip_enables_repair_instead(self):
        m, slot = self.play('visit_ehnim','borrow_cart','bring_cart_back','visit_akil','visit_egill')
        self.assertFalse(slot.state.borrowed or slot.state.delivered)
        self.assertTrue(m.input('check_axle'))
        self.assertTrue(m.input('use_board'))
        self.assertEqual(slot.state.plan, 'repair')

    def test_decline_and_slot_isolation(self):
        m, slot = self.play('decline_cart_work')
        self.assertEqual(slot.state.boards, 1)
        self.assertFalse(slot.state.delivered)
        self.assertTrue(m.input('back'))
        self.assertTrue(m.input('ledger'))
        self.assertNotIn('доска', m.message())
        self.assertTrue(m.input('back'))
        self.assertTrue(m.input('farm_carts'))
        self.assertIn('передумаешь', m.message())
        self.assertFalse(slot.row['native_verified'] or slot.row['engine_changed'])
        self.assertNotIn('farm_carts', {o.key for o in Menu().options()})

    def test_numeric_player_entry_real_cli(self):
        scenarios = [
            ('3\n2\n1\n1\n1\n1\nq\n', 'своя телега'),
            ('3\n3\n1\n2\n1\n2\n1\n1\nq\n', 'Больше ничего не должен'),
            ('3\n1\nq\n', 'Если передумаешь'),
        ]
        for stdin, endpoint in scenarios:
            with self.subTest(endpoint=endpoint):
                p = subprocess.run([sys.executable,'-B',str(TOOLS/'nb_player_step_bench.py'),'--farm-carts'],
                                   input=stdin,text=True,capture_output=True,check=True)
                self.assertIn(endpoint,p.stdout)
                self.assertNotIn('ход сейчас недоступен',p.stdout)
