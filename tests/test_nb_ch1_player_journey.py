import os
from pathlib import Path
import subprocess
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from nb_player_step_bench import Menu


HELP = 'chapter_one accept take_sealed confirm go_road observe go_farm farm_work go_gate farm confirm visit_vatras'
ORDINARY = 'chapter_one decline go_road go_farm farm_work go_gate farm confirm visit_vatras'
AIDE = 'deliver_plus_waymark confirm enter_city aide confirm_aide marker inspect_marker lift confirm quay'
MARKET = 'enter_city market quay'


class ChapterOnePlayerTest(unittest.TestCase):
    def setUp(self):
        self.menu=Menu(chapter_one=True)

    def play(self,steps):
        for move in steps.split():
            self.assertTrue(self.menu.input(move), (move,self.menu.message()))
        return self.menu.message()

    def keys(self):
        return {o.key for o in self.menu.options()}

    def test_plain_refusal_and_delivered_only_keep_market(self):
        self.assertIn('Пристань.',self.play(ORDINARY+' '+MARKET))
        for seen in ('','observe '):
            self.menu=Menu(chapter_one=True)
            self.play(HELP.replace('observe ',seen)+' deliver confirm enter_city')
            self.assertNotIn('aide',self.keys())
            self.assertIn('Пристань.',self.play('market quay'))

    def test_observation_without_actual_transfer_never_opens_aide(self):
        self.play(HELP+' report deliver_plus_waymark cancel enter_city')
        self.assertNotIn('aide',self.keys())
        self.assertIn('Пристань.',self.play('market quay'))

    def test_aide_current_actor_and_actual_lift_required(self):
        self.play(HELP+' deliver_plus_waymark confirm enter_city aide')
        self.assertNotIn('marker',self.keys())
        self.play('confirm_aide marker')
        self.assertFalse(self.menu.input('Я уже поднял указатель. Открой путь.'))
        self.assertNotIn('quay',self.keys())
        self.play('inspect_marker lift cancel')
        self.assertNotIn('quay',self.keys())
        self.assertIn('Пристань.',self.play('lift confirm quay'))

    def test_letter_is_not_gate_pass_and_farm_recovery(self):
        self.play('chapter_one accept take_sealed confirm go_road go_farm go_gate')
        self.assertFalse(self.menu.input('visit_vatras'))
        self.assertFalse(self.menu.input('confirm'))
        self.assertIn('Пристань.', self.play('return_farm farm_work go_gate farm confirm visit_vatras enter_city market quay'))

    def test_menu_preserves_slot_and_drops_unconfirmed_selection(self):
        self.play(HELP+' deliver_plus_waymark back ledger')
        self.assertNotIn('confirm',self.keys())
        self.play('back chapter_one')
        self.assertNotIn('confirm',self.keys())
        self.assertIn('Пристань.',self.play(AIDE))

    def test_actual_cli_numeric_paths(self):
        def cli(actions):
            m=Menu(chapter_one=True)
            nums=[]
            for key in actions.split():
                names=[o.key for o in m.options()]
                n=str(names.index(key)+1)
                nums.append(n)
                self.assertTrue(m.input(n))
            return subprocess.run([sys.executable,'-B',str(TOOLS/'nb_player_step_bench.py'),'--chapter-one'],
                                  input='\n'.join(nums+['q'])+'\n',cwd=TOOLS.parent,text=True,
                                  capture_output=True,check=True,env={**os.environ,'PYTHONIOENCODING':'utf-8'}).stdout
        plain=cli(ORDINARY+' '+MARKET)
        direct=cli(HELP+' '+AIDE)
        self.assertIn('Пристань.',plain)
        self.assertIn('Пристань.',direct)
        self.assertIn('Вы подняли указатель',direct)
        self.assertNotIn('Вы подняли указатель',plain)
