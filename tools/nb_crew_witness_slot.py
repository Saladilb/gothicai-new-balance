"""Fictional Irdorath witness drill. No quest, native action, reward or gate change."""
from dataclasses import dataclass, replace
from enum import Enum

ACTORS = {'gorn': 'Горн', 'milten': 'Мильтен', 'lester': 'Лестер'}
TITLE = 'Ирдора́т: чьих показаний достаточно?'


class Decision(Enum):
    OPEN = ''
    PAUSED = 'pause'
    CHECKED = 'checked'


@dataclass(frozen=True)
class Evidence:
    heard_gorn: bool = False
    heard_milten: bool = False
    checked_stationary: bool = False
    checked_vantage: bool = False
    decision: Decision = Decision.OPEN


class CrewWitnessSlot:
    """The player chooses checks; only authored stand observations inform the scene."""

    def __init__(self):
        self.actor = 'gorn'
        self.state = Evidence()
        self.refresh()

    def refresh(self):
        s = self.state
        if self.actor == 'gorn':
            line = ('Я видел, как пятно на камне сместилось. Мне показалось, что там кто-то прошёл. '
                    'Самого человека я не видел.' if s.heard_gorn else 'Я заметил движение у стены. Хочешь уточнить, что именно?')
        elif self.actor == 'milten':
            line = ('С места, где я стоял, проход был пуст. Но дальний край скрыт за выступом. '
                    'Я не берусь говорить, что происходило там.' if s.heard_milten else 'Я стоял по другую сторону прохода; оттуда видно не всё.')
        elif s.decision is Decision.PAUSED:
            line = 'Я записал: ждём, причина движения не установлена. Если захочешь, вернёмся к проверке.'
        elif s.decision is Decision.CHECKED:
            line = ('Пятно действительно движется от огня. Это объясняет увиденное Горном, '
                    'но не показывает, что находится за выступом. Значит, прежнее предупреждение касается только дальнего края.')
        elif s.checked_stationary and s.checked_vantage:
            line = ('При неподвижном свете пятно не двигается, а при переносе огня снова смещается. '
                    'С обеих точек дальний край виден не полностью. Теперь можно сделать ограниченный вывод.')
        elif s.heard_gorn and s.heard_milten:
            line = 'Показания не опровергают друг друга. Проверим свет и сравним, что видно с двух мест?'
        else:
            line = 'Я готов выслушать оба рассказа. Пока я не знаю, какие места видел каждый.'
        self.row = {'text': line, 'native_verified': False, 'engine_changed': False}

    def options(self):
        from nb_player_step_bench import Option
        s = self.state
        if self.actor == 'gorn':
            opts = [] if s.heard_gorn else [Option('ask_gorn', 'Уточнить у Горна, что он видел сам')]
            return (*opts, Option('to_milten', 'К Мильтену на другую сторону'), Option('to_lester', 'К Лестеру сверить версии'))
        if self.actor == 'milten':
            opts = [] if s.heard_milten else [Option('ask_milten', 'Уточнить, что было видно с его места')]
            return (*opts, Option('to_gorn', 'Вернуться к Горну'), Option('to_lester', 'К Лестеру сверить версии'))
        opts = []
        if s.decision is Decision.PAUSED:
            opts.append(Option('reopen', 'Вернуться к проверке без преждевременного вывода'))
        elif s.decision is Decision.OPEN:
            if s.heard_gorn and s.heard_milten:
                if not s.checked_stationary:
                    opts.append(Option('check_light', 'Вместе с Лестером проверить пятно с неподвижным и подвижным светом'))
                if not s.checked_vantage:
                    opts.append(Option('check_views', 'С Лестером сверить границы обзора с обеих точек'))
                if s.checked_stationary and s.checked_vantage:
                    opts.append(Option('record_limited', 'Записать ограниченный вывод: пятно объяснено, дальний край не проверен'))
            opts.append(Option('hold', 'Не делать вывода и оставить предупреждение целиком'))
        return (*opts, Option('to_gorn','К Горну'), Option('to_milten','К Мильтену'))

    def choose(self, key):
        if type(key) is not str or key not in {opt.key for opt in self.options()}:
            return False
        if key.startswith('to_'):
            self.actor = key[3:]
        elif key == 'ask_gorn':
            self.state = replace(self.state, heard_gorn=True)
        elif key == 'ask_milten':
            self.state = replace(self.state, heard_milten=True)
        elif key == 'check_light':
            self.state = replace(self.state, checked_stationary=True)
        elif key == 'check_views':
            self.state = replace(self.state, checked_vantage=True)
        elif key == 'record_limited':
            self.state = replace(self.state, decision=Decision.CHECKED)
        elif key == 'hold':
            self.state = replace(self.state, decision=Decision.PAUSED)
        elif key == 'reopen':
            self.state = replace(self.state, decision=Decision.OPEN)
        self.refresh()
        return True

    def suspend(self):
        self.actor = 'gorn'
        self.refresh()
