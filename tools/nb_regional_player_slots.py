"""Existing hosts connected to the existing step menu, no new game transitions."""
from typing import NamedTuple

from nb_pirate_cache_choice import CacheCase, SEATS as PIRATE
from nb_scene_slice import Scope
from nb_valley_support import Valley, SEATS as VALLEY

ACTORS = {'francis': 'Фрэнсис', 'samuel': 'Самуэль', 'cache': 'У тайника',
          'garond': 'Гаронд', 'biff': 'Бифф', 'oric': 'Орик', 'cipher': 'Сайфер'}


class Option(NamedTuple):
    key: str
    label: str


def need(ok):
    if not ok:
        raise RuntimeError('existing host refused a prepared scene sequence')


class PirateSlot:
    labels = {
        'ask_samuel': 'Поговорить с Самуэлем',
        'ask_for_lead': 'Спросить, что он действительно слышал',
        'inspect_canyon_if_you_choose': 'Выбрать отдельную сцену осмотра каньона',
        'inspect_if_present': 'Проверить найденную здесь книгу на офлайн-стенде',
        'ask_francis_about_ledger': 'Вернуться к Фрэнсису с вопросом о книге',
        'return_without_evidence': 'Вернуться к Фрэнсису без находки',
        'repeat_hint': 'Пересказать слова Самуэля, не выдавая их за доказательство',
        'show_ledger': 'Показать книгу Фрэнсису',
        'keep_private': 'Не показывать книгу',
        'ask_about_entries': 'Спросить, что значат строки в книге',
        'leave_without_agreement': 'Закончить разговор без соглашения',
        'drop_topic': 'Не расспрашивать Самуэля дальше',
    }

    def __init__(self):
        self.obs = object()
        self.host = CacheCase(self.obs)
        need(self.host.load(1, observer=self.obs))
        self.serial = 0
        self.enter('francis')

    def enter(self, actor):
        self.actor = actor
        self.serial += 1
        self.turn = Scope(1, self.serial, self.serial, actor)
        need(self.host.observe(self.turn, PIRATE[actor], 2, observer=self.obs))
        self.row = self.host.talk(self.turn)

    def options(self):
        return [Option(key, self.labels[key]) for key in self.row['options'] if key in self.labels]

    def choose(self, key):
        if key not in {option.key for option in self.options()}:
            return False
        destinations = {
            'ask_samuel': 'samuel', 'inspect_canyon_if_you_choose': 'cache',
            'ask_francis_about_ledger': 'francis', 'return_without_evidence': 'francis',
        }
        if key in destinations:
            self.enter(destinations[key])
        elif key == 'inspect_if_present':
            need(self.host.observe_ledger(self.turn, observer=self.obs))
            self.row = self.host.talk(self.turn)
        elif key == 'keep_private' and self.actor == 'cache':
            self.enter('francis')
            self.row = self.host.talk(self.turn, 'keep_private')
        else:
            self.row = self.host.talk(self.turn, key)
        return True

    def suspend(self):
        # A disclosure belongs to the current moment; the player may retain the prior find locally.
        self.enter('francis')


class ReconSlot:
    destinations = {'garond': 'Вернуться к Гаронду', 'biff': 'Спросить Биффа об условиях найма',
                    'oric': 'Поговорить с Ориком о разведке', 'cipher': 'Перейти к отдельной сцене Сайфера'}
    checks = {
        'ask_for_terms': ('hire_terms_observed', 'Выяснить условия Биффа, не нанимать его'),
        'needs_scout': ('scout_report_read', 'Сверить сообщение разведки'),
        'needs_meeting': ('meeting_observed', 'Проверить встречу с Сайфером на офлайн-стенде'),
    }

    def __init__(self):
        self.obs = object()
        self.host = Valley(self.obs)
        self.epoch = self.serial = 0
        self.suspend()

    def enter(self, actor):
        self.actor = actor
        self.serial += 1
        self.turn = self.host.observe(Scope(self.epoch, self.serial, self.serial, actor),
                                      VALLEY[actor][2], 4, authority=self.obs)
        need(self.turn)
        self.row = self.host.ask(self.turn)

    def options(self):
        actions = []
        check = self.checks.get(self.row['result'])
        if check:
            actions.append(Option('observe_local', check[1]))
        actions.extend(Option(k, self.destinations[k]) for k in self.row['options'] if k in self.destinations)
        return actions

    def choose(self, key):
        if key not in {option.key for option in self.options()}:
            return False
        if key == 'observe_local':
            need(self.host.evidence(self.turn, self.checks[self.row['result']][0], authority=self.obs))
            self.row = self.host.ask(self.turn)
        else:
            need(self.host.follow(self.turn, key))
            self.enter(key)
        return True

    def suspend(self):
        self.epoch += 1
        need(self.host.load(self.epoch, authority=self.obs))
        self.serial = 0
        self.enter('garond')


REGIONS = (
    ('pirates', 'Яркендар: что показать Фрэнсису', PirateSlot),
    ('recon', 'Долина: выбрать разведку или выяснить условия Биффа', ReconSlot),
)
