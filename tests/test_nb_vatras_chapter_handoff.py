import subprocess
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from nb_player_step_bench import Menu

OPEN = ('vatras_handoff',)
ISSUE = ('vatras_issued_letter', 'confirm')
INDIRECT = ('lares','to_excavations','oral_retelling','skip_to_ch2')
LETTER = ('lares','to_excavations','saturas_saw_letter','confirm')
RITUAL = ('nefarius','nefarius_finished_ritual','saturas_letter','saturas_observed_ritual')
HOME = ('patrick_remote','departure_observed','to_mainland','hero_departure_account')


class HandoffTests(unittest.TestCase):
    def flow(self, *keys):
        menu = Menu(vatras_handoff=True)
        self.run_keys(menu, *keys)
        return menu

    def run_keys(self, menu, *keys):
        for key in keys:
            self.assertTrue(menu.choose(key), (key,menu.message()))
            if menu.active == 'vatras_handoff':
                flags = menu.slots[menu.active].row
                for effect in ('native_verified','game_actions','quest_progress_changed'):
                    self.assertIs(flags[effect],False)

    def test_handoff_opt_in_and_laress_role(self):
        self.assertFalse(Menu().choose('vatras_handoff'))
        menu = self.flow(*OPEN,'lares','lares_ornament_ready','to_excavations')
        self.assertIn('Письма Ватраса я не видел', menu.message())
        self.assertFalse(menu.choose('saturas_saw_letter'))

    def test_retelling_is_not_presentation_even_if_held(self):
        menu = self.flow(*OPEN,*ISSUE,*INDIRECT)
        self.assertIn('Сатурас не видел письма',menu.message())
        self.assertFalse(menu.choose('joint_debrief'))

    def test_cancelled_receipt_never_becomes_possession(self):
        menu=self.flow(*OPEN,'vatras_issued_letter','cancel','lares','to_excavations')
        self.assertFalse(menu.choose('saturas_saw_letter'))
        self.assertFalse(menu.choose('confirm'))

    def test_one_recipient_does_not_inherit_other_persons_sighting(self):
        menu=self.flow(*OPEN,*ISSUE,*LETTER,'nefarius','nefarius_finished_ritual','saturas_letter')
        self.assertIn('нужно подтвердить отдельно',menu.message())
        self.run_keys(menu,'skip_to_ch2')
        self.assertIn('ещё не сверил ритуал',menu.message())
        self.assertFalse(menu.choose('joint_debrief'))

    def test_both_firsthand_events_change_the_next_choice(self):
        menu=self.flow(*OPEN,*ISSUE,*LETTER,*RITUAL,'skip_to_ch2','joint_debrief')
        self.assertIn('Не смешивай эти ответы',menu.message())
        self.assertFalse(menu.choose('joint_debrief'))
        self.run_keys(menu,'patrick_remote')
        self.assertIn('Сначала выясни',menu.message())

    def test_report_requires_own_observation_and_not_omniscient(self):
        menu=self.flow(*OPEN,*INDIRECT,'patrick_remote','to_mainland','hero_departure_account')
        self.assertIn('не подтвердил',menu.message())
        self.assertFalse(menu.choose('departure_observed'))
        self.run_keys(menu,'cord')
        self.assertIn('недостаточно',menu.message())

    def test_report_never_promotes_departure_to_home_or_group_to_cord(self):
        menu=self.flow(*OPEN,*ISSUE,*LETTER,*RITUAL,'skip_to_ch2',*HOME)
        self.assertIn('нужно проверить отдельно',menu.message())
        self.run_keys(menu,'townspeople_home_observed','cord')
        self.assertIn('недостаточно',menu.message())
        self.assertFalse(menu.choose('cord_saw_patrick'))
        self.run_keys(menu,'patrick_home','patrick_home_observed','cord')
        self.assertIn('недостаточно',menu.message())
        self.run_keys(menu,'cord_saw_patrick')
        self.assertIn('Патрика я видел сам',menu.message())
        self.assertIn('других пропавших не отвечаю',menu.message())

    def test_separate_single_home_sighting_does_not_conclude_group(self):
        menu=self.flow(*OPEN,*INDIRECT,'patrick_remote','to_mainland','patrick_home','patrick_home_observed',
                       'cord','cord_saw_patrick','vatras')
        self.assertIn('где остальные, ещё неизвестно',menu.message())

    def test_menu_switch_revokes_pending_only_and_does_not_teach_other_slot(self):
        menu=self.flow(*OPEN,*ISSUE,'lares','to_excavations','saturas_saw_letter','back','hunters')
        self.assertNotIn('письмо Ватраса',menu.message())
        self.run_keys(menu,'back','vatras_handoff')
        self.assertIn('Пауза',menu.message())
        self.assertFalse(menu.choose('confirm'))
        self.run_keys(menu,'saturas_saw_letter','confirm')
        self.assertIn('Письмо Ватраса я видел',menu.message())

    def numeric_trace(self, keys):
        menu=Menu(vatras_handoff=True)
        digits=[]
        for key in keys:
            digits.append(str([o.key for o in menu.options()].index(key)+1))
            self.assertTrue(menu.input(digits[-1]))
        p=subprocess.run([sys.executable,'-B',str(TOOLS/'nb_player_step_bench.py'),'--vatras-handoff'],
                         input='\n'.join((*digits,'q','')),text=True,capture_output=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertNotIn('Этот ход сейчас недоступен',p.stdout)
        return p.stdout

    def test_exact_numeric_cli_documented_route_and_ordinary_route(self):
        direct=self.numeric_trace((*OPEN,*ISSUE,*LETTER,*RITUAL,'skip_to_ch2','joint_debrief',*HOME,
                                   'patrick_home','patrick_home_observed','cord','cord_saw_patrick'))
        for phrase in ('может дать точную зацепку','Не смешивай эти ответы','ушёл из шахты','Патрика я видел сам'):
            self.assertIn(phrase,direct)
        ordinary=self.numeric_trace((*OPEN,*INDIRECT,'patrick_remote','to_mainland','hero_departure_account','cord'))
        for phrase in ('Пересказ не заменяет','не станет подтверждать поручение','Уход Патрика ты не подтвердил',
                       'Слуха о возвращении группы мне недостаточно'):
            self.assertIn(phrase,ordinary)
        self.assertNotIn('может дать точную зацепку',ordinary)


if __name__ == '__main__':
    unittest.main()
