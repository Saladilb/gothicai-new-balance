"""Step-menu adapter. The explicitly selected offline observer, not speech, supplies facts."""
from typing import NamedTuple

from nb_monastery_work_choice import JOBS, SEATS, Visit, WorkChoice


ACTORS = {'parlan': 'Парлан', 'gorax': 'Горакс', 'neoras': 'Неорас'}
PLACES = {'parlan': 'Перейти к Парлану', 'gorax': 'Перейти на склад к Гораксу',
          'neoras': 'Перейти в лабораторию к Неорасу'}
DECISIONS = {'store': 'Взяться за сверку ящиков', 'lab': 'Взяться за сверку ярлыков',
             'decline': 'Отказаться от необязательного дела'}


class Option(NamedTuple):
    key: str
    label: str


def need(ok):
    if not ok:
        raise RuntimeError('Prepared monastery observation rejected')


class MonasterySlot:
    def __init__(self):
        self.observer = object()
        self.host = WorkChoice(self.observer)
        self.epoch = 0
        self.reload()

    def reload(self):
        self.epoch += 1
        self.serial = 0
        self.note = self.shared = None
        need(self.host.load(self.epoch, observer=self.observer))
        self.enter('parlan')

    def enter(self, actor):
        self.actor = actor
        self.serial += 1
        self.visit = Visit(self.epoch, self.serial, actor, SEATS[actor])
        need(self.host.observe(self.visit, observer=self.observer))
        self.refresh()

    def refresh(self, choice='ask'):
        self.row = self.host.talk(self.visit, choice)

    def options(self):
        code = self.row['code']
        options = [Option(k, DECISIONS[k]) for k in self.row['options'] if k in DECISIONS]
        if code in {'supplies_intake', 'labels_intake'}:
            options.append(Option('observe_check', 'Выполнить сверку и отдельно проверить её на стенде'))
        elif code == 'checked_no_note':
            options.append(Option('receive_note', 'Дождаться появления записки на стенде'))
        elif code == 'needs_seen_note' and self.note is not None:
            options.append(Option('show_note', 'Предъявить записку и отдельно проверить, что Парлан её прочёл'))
        if code == 'note_ready' and self.shared == self.actor:
            options.append(Option('ask_method', 'Спросить, как разбирать такую ошибку в следующий раз'))
        options.extend(Option('visit_' + npc, label) for npc, label in PLACES.items() if npc != self.actor)
        options.append(Option('reload_monastery', 'Открыть чистый снимок монастыря (сбросить этот сеанс)'))
        return options

    def choose(self, key):
        if key.startswith('visit_'):
            self.enter(key.removeprefix('visit_'))
        elif key == 'reload_monastery':
            self.reload()
        elif key in {'observe_check', 'receive_note'}:
            owner, check, receipt = next(job for job in JOBS.values() if job[0] == self.actor)
            need(self.host.event(self.visit, check if key == 'observe_check' else receipt, observer=self.observer))
            if key == 'receive_note':
                self.note = (owner, receipt)
            self.refresh()
        elif key == 'show_note':
            owner, receipt = self.note
            need(self.host.event(self.visit, 'read_' + receipt, observer=self.observer))
            self.shared = owner
            self.refresh()
        else:
            self.refresh(key)

    def suspend(self):
        # Distinct slot, observer and fresh visit. Other slots never see anything we observe.
        self.enter(self.actor)
