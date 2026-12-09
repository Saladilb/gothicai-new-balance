import subprocess
from pathlib import Path
import sys
import unittest

from nb_player_step_bench import Menu


CLI = Path(__file__).resolve().parents[1] / 'tools' / 'nb_player_step_bench.py'


class MonasteryEntryTest(unittest.TestCase):
    def run_cli(self, *keys, regional=False):
        cmd = [sys.executable, '-B', str(CLI), '--monastery']
        if regional:
            cmd.append('--regional')
        return subprocess.run(cmd, input='\n'.join((*keys, 'q', '')), text=True,
                              capture_output=True, check=True).stdout

    def test_two_player_chosen_routes_via_actual_numeric_menu(self):
        for task, owner, next_fact in [('1', 'Горакс', 'пересчитай одну полку'),
                                       ('2', 'Неорас', 'две разные настойки')]:
            # Index 3 at home opens monastery; travel follows the two remaining decisions once a task is selected.
            owner_index = '3' if task == '1' else '4'
            # On either specialist's uninspected step, check is first. After receipt,
            # there is no check/method yet; first travel returns to Parlan.
            output = self.run_cli('3', task, owner_index, '1', '1', '1', '1',
                                  '1' if task == '1' else '2', '1')
            self.assertIn(owner + ' подтвердил', output)
            self.assertIn(next_fact, output)
            self.assertNotIn('Этот ход сейчас недоступен', output)

    def test_private_note_and_spoken_claim_do_not_become_a_handoff(self):
        output = self.run_cli('monastery', 'store', 'visit_gorax', 'receive_note', 'observe_check',
                              'receive_note', 'visit_parlan', 'Я уже передал записку', 'back',
                              'ledger', 'back', 'monastery')
        self.assertEqual(output.count('Этот ход сейчас недоступен'), 2)
        self.assertIn('когда увижу записку', output)
        self.assertIn('Ханна:', output)
        self.assertNotIn('Горакс подтвердил сверку', output)

    def test_switch_discards_old_check_and_refusal_remains_available(self):
        output = self.run_cli('monastery', 'store', 'visit_gorax', 'observe_check', 'visit_parlan',
                              'lab', 'visit_gorax', 'receive_note', 'visit_parlan', 'decline',
                              'visit_neoras', 'observe_check', 'visit_parlan')
        self.assertIn('не отказ от вступления', output)
        self.assertIn('двое взялись за одну сверку', output)
        self.assertEqual(output.count('Этот ход сейчас недоступен'), 2)
        self.assertNotIn('подтвердил сверку', output)

    def test_changed_mind_can_finish_only_new_job(self):
        output = self.run_cli('monastery', 'store', 'visit_gorax', 'observe_check', 'visit_parlan',
                              'lab', 'visit_neoras', 'observe_check', 'receive_note', 'visit_parlan',
                              'show_note', 'visit_gorax', 'ask_method', 'visit_neoras', 'ask_method')
        self.assertEqual(output.count('Этот ход сейчас недоступен'), 1)
        self.assertIn('Неорас подтвердил', output)
        self.assertIn('две разные настойки', output)
        self.assertNotIn('Горакс подтвердил', output)

    def test_reload_clears_even_completed_facts_and_other_slots_are_isolated(self):
        m = Menu(monastery=True)
        for key in ['monastery', 'lab', 'visit_neoras', 'observe_check', 'receive_note',
                    'visit_parlan', 'show_note']:
            self.assertTrue(m.choose(key), key)
        slot = m.slots['monastery']
        self.assertEqual(slot.row['code'], 'alchemy_followup')
        old_visit = slot.visit
        self.assertTrue(m.choose('back'))
        self.assertTrue(m.choose('hunters'))
        self.assertIn('Тальбин:', m.message())
        self.assertFalse(m.choose('show_note'))
        self.assertTrue(m.choose('back'))
        self.assertTrue(m.choose('monastery'))
        self.assertEqual(slot.row['code'], 'alchemy_followup')
        self.assertTrue(m.choose('reload_monastery'))
        self.assertEqual(slot.row['code'], 'choose')
        self.assertFalse(slot.host.event(old_visit, 'read_label_note', observer=slot.observer))

    def test_default_slots_are_unchanged(self):
        self.assertEqual([o.key for o in Menu().options()], ['ledger', 'hunters'])
