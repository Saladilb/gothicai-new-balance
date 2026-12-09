from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from nb_ru_dialogue_route import route_hints
from nb_scene_slice import choose_lane, Lane


CASES = (
    ("Как дела?", Lane.SPEECH), ("ПРИВЕТ!", Lane.SPEECH), ("Доброе утро.", Lane.SPEECH),
    ("Как у тебя дела?", Lane.SPEECH), ("Кто ты?", Lane.SPEECH), ("Спасибо тебе.", Lane.SPEECH),
    ("Как пройти к магам?", Lane.SPEECH), ("Как открыть храм?", Lane.SPEECH), ("Что за жетон на стойке?", Lane.SPEECH),
    ("Подойди к пентаграмме.", Lane.ACTION), ("Можешь подойти поближе?", Lane.ACTION),
    ("НЕ подходи.", Lane.ACTION), ("Ты почему ещё не подошёл?", Lane.ACTION),
    ("Куда ты идёшь?", Lane.ACTION), ("Идите к двери, пожалуйста.", Lane.ACTION),
    ("Дай мне плащ.", Lane.ACTION), ("Не мог бы дать плащ?", Lane.ACTION),
    ("Одолжи мантию.", Lane.ACTION), ("Не отдавай, а покажи.", Lane.ACTION),
    ("Привет, открой дверь.", Lane.ACTION), ("Сначала встань.", Lane.ACTION),
    ("Я обещаю вернуть плащ.", Lane.OBLIGATION), ("Я верну плащ.", Lane.OBLIGATION),
    ("Я верну тебе мантию.", Lane.OBLIGATION), ("Ты обещал помочь.", Lane.OBLIGATION),
    ("Даю тебе слово.", Lane.OBLIGATION), ("Клянусь.", Lane.OBLIGATION),
    ("Подойди, обещаю вернуть плащ.", Lane.UNCERTAIN), ("Я обещал, отдай мантию.", Lane.UNCERTAIN),
    ("Он сказал: «подойди»", Lane.UNCERTAIN), ("Она говорила 'я верну плащ'.", Lane.UNCERTAIN),
    ("Страж попросил подойти.", Lane.UNCERTAIN), ("Я слышал: «открой сундук».", Lane.UNCERTAIN),
    ("Подойди к «пентаграмме.", Lane.UNCERTAIN), ("подай-те", Lane.UNCERTAIN),
    ("Что ты вообще об этом думаешь?", Lane.UNCERTAIN), ("Нужна ли мне мантия?", Lane.UNCERTAIN),
    ("привет\u200d", Lane.UNCERTAIN), ("approach и иди", Lane.UNCERTAIN),
    ("подойди" + "а" * 500, Lane.UNCERTAIN), ("", Lane.UNCERTAIN),
)


class RussianRoutes(unittest.TestCase):
    def test_phrase_matrix(self):
        for phrase,want in CASES:
            with self.subTest(phrase=phrase):self.assertIs(choose_lane(route_hints(phrase)),want)

    def test_non_string_is_not_language(self):
        for bad in (None, {}, [], True, 45):
            self.assertIs(choose_lane(route_hints(bad)), Lane.UNCERTAIN)
