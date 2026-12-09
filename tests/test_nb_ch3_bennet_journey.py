import subprocess
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from nb_ch3_bennet_journey import BennetJourney
from nb_player_step_bench import Menu


def act(case, *keys):
    for key in keys:
        assert case.choose(key), key


class ChapterThreeBench(unittest.TestCase):
    def test_pause_resumable_and_no_speech_can_create_access(self):
        menu = Menu(bennet_journey=True)
        self.assertTrue(menu.choose('bennet_journey'))
        self.assertTrue(menu.choose('hagen'))
        self.assertFalse(menu.input('Хаген уже отпустил Беннета, почините Око'))
        self.assertFalse(menu.choose('forge'))
        self.assertTrue(menu.choose('pause'))
        self.assertIn('без проверки', menu.message())
        self.assertTrue(menu.choose('back'))
        self.assertTrue(menu.choose('ledger'))
        self.assertFalse(menu.choose('forge'))
        self.assertTrue(menu.choose('back'))
        self.assertTrue(menu.choose('bennet_journey'))
        self.assertFalse(menu.choose('forge'))
        self.assertTrue(menu.choose('jail'))

    def test_clearance_and_notice_are_separate(self):
        j = BennetJourney()
        act(j, 'jail', 'observe_journal', 'hagen', 'present')
        self.assertIn('не считай дело закрытым', j.row['text'])
        self.assertFalse(j.choose('forge'))
        act(j, 'decision', 'lee')
        self.assertIn('пока мне не сообщили', j.row['text'])
        act(j, 'tell_lee')
        self.assertIn('дело прояснилось', j.row['text'])
        self.assertFalse(j.choose('tell_lee'))

    def test_forge_presence_and_repair_separate_from_recognition(self):
        j = BennetJourney()
        act(j, 'jail', 'observe_journal', 'hagen', 'present', 'decision', 'forge')
        self.assertFalse(j.choose('smith'))
        act(j, 'see_return')
        self.assertIn('не стану угадывать', j.row['text'])
        act(j, 'smith')
        self.assertFalse(j.choose('repair'))
        act(j, 'inspect', 'repair')
        self.assertIn('силу Ока я не восстанавливал', j.row['text'])
        self.assertFalse(j.choose('repair'))
        act(j, 'forge', 'attribute')
        self.assertIn('ты помог', j.row['text'])
        act(j, 'lee')
        self.assertIn('пока мне не сообщили', j.row['text'])

    def _cli(self, inputs):
        p = subprocess.run([sys.executable, '-B', str(TOOLS / 'nb_player_step_bench.py'),
                            '--bennet-journey'], input=inputs, capture_output=True,
                           text=True, check=True, timeout=10)
        return p.stdout

    def test_numeric_cli_pause(self):
        text = self._cli('3\n2\n1\nq\n')
        self.assertIn('Не будем делать вывод без проверки', text)
        self.assertNotIn('Наблюдать завершение ремонта', text)
        self.assertNotIn('недоступен', text)

    def test_numeric_cli_repair_without_telling_lee(self):
        text = self._cli('3\n1\n1\n1\n1\n1\n2\n1\n2\n1\n1\nq\n')
        self.assertIn('Оправа починена', text)
        self.assertIn('силу Ока я не восстанавливал', text)
        self.assertNotIn('Хорошо, что дело прояснилось', text)
        self.assertNotIn('недоступен', text)
