from pathlib import Path
import subprocess
import sys
import unittest

from nb_player_step_bench import Menu
from nb_regional_player_speech import apply, resolve


class RegionalSpeechTest(unittest.TestCase):
    def setUp(self):
        self.menu = Menu(regional=True)

    def inputs(self, *steps):
        for step in steps:
            self.assertTrue(self.menu.input(step), (step,self.menu.message()))

    def assert_rejected(self, *steps):
        before = (self.menu.message(), self.menu.options(), self.menu.turn_revision)
        for step in steps:
            self.assertFalse(self.menu.input(step), step)
            self.assertEqual(before, (self.menu.message(), self.menu.options(), self.menu.turn_revision))

    def test_jharkendar_talk_only_current_choices(self):
        self.inputs('pirates')
        self.assert_rejected('Хочу показать тебе книгу!', 'Спроси Самуэля или покажи книгу')
        self.inputs('Хочу поговорить с Самуэлем.', 'О чём говорил Фрэнсис?')
        self.inputs('inspect_canyon_if_you_choose')
        self.assert_rejected('Я осмотрел книгу', 'Вот книга, дай ключ', 'Что означают эти строки?')
        self.inputs('1', 'Хочу спросить Фрэнсиса о книге')
        self.assert_rejected('Я не хочу показать книгу', 'Он сказал: «Хочу показать книгу»',
                             'Хочу показать книгу или оставить у себя', 'Что означают эти строки?',
                             'Хочу показать книгу…', 'Можно ли показать книгу?')
        self.inputs('Пожалуйста, я хочу показать тебе расчётную книгу.', 'Что значат эти записи?')
        self.assertIn('записи мои', self.menu.message())

    def test_valley_recon_needed_and_figure_specific_questions(self):
        self.inputs('recon', 'Хочу узнать условия Биффа')
        self.assert_rejected('Поговорим с Сайфером?', 'Мне сказали, что мы уже наняли Биффа')
        self.inputs('1', 'Вернёмся к Гаронду.', 'Давай поговорим с Ориком о разведке')
        self.assert_rejected('Поговорим с Сайфером?', 'Я уже сверил сообщение разведки.')
        self.inputs('1', 'Поговорим с Сайфером?')
        self.assert_rejected('Поговорим с Ориком', 'Я уже встретил Сайфера')
        self.inputs('1')
        self.assertIn('Мы с Родом', self.menu.message())

    def test_resolution_cannot_be_applied_after_same_slot_reopen_or_other_menu(self):
        self.inputs('pirates')
        d = resolve(self.menu, 'Хочу поговорить с Самуэлем.')
        self.assertIsNotNone(d)
        other = Menu(regional=True)
        other.choose('pirates')
        self.assertFalse(apply(other,d))
        self.inputs('back', 'recon', 'back', 'pirates')
        self.assertFalse(apply(self.menu,d))
        self.assertIn('Грега нет', self.menu.message())

    def test_negative_does_not_close_shown_book_or_open_a_different_action(self):
        self.inputs('pirates', 'ask_samuel', 'ask_for_lead', 'inspect_canyon_if_you_choose',
                    'inspect_if_present', 'ask_francis_about_ledger', 'show_ledger')
        self.assert_rejected('Не хочу спрашивать о записях', 'Давай покажу книгу, а потом спросим',
                             'Я не покажу книгу.', 'Никогда не спрашивай о строках.')
        self.assertIn('ask_about_entries', [option.key for option in self.menu.options()])

    def test_actual_cli_keeps_numeric_validation_and_meaning(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_player_step_bench.py'
        result = subprocess.run([sys.executable, '-B', str(script), '--regional'],
                                input='4\nДавай поговорим с Ориком\nПоговорим с Сайфером?\n1\nПоговорим с Сайфером?\n1\nq\n',
                                text=True, capture_output=True, check=True, timeout=5).stdout
        self.assertEqual(result.count('Этот ход сейчас недоступен'),1)
        self.assertIn('Сайфер: Мы с Родом',result)
