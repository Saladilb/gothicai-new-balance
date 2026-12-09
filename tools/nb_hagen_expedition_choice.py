"""Chapter five: ask about the expedition, or understand the separate claim on the ship."""
import argparse
import json
from types import MappingProxyType

from nb_late_world_response_cards import CampaignBench, source
from nb_world_response_cards import Card, Case
from nb_scene_slice import Scope

ACTOR = 'hagen_expedition'
ZONE = 'upper_khorinis'
BRIEF = 'heard_late_briefing'
ASSAULT = 'confirmed_castle_assault'
BOOK = 'halls_of_irdorath_read_observed'
FLAGS = dict(native_verified=False, game_actions=False, quest_progress_changed=False, ship_permission=False)
PATHS = ('supplies', 'recheck', 'ship', 'both', 'rumor', 'reload')
TOPICS = {
    'ask_supplies': 'Чего ждёт экспедиция?',
    'ask_extra_supplies': 'Что изменилось с припасами?',
    'ask_ship': 'Зачем паладинам судно?',
}


class LateBriefing(CampaignBench):
    cards = MappingProxyType({**CampaignBench.cards, ACTOR: Card(
        'Лорд Хаген', ZONE, (5,), source('DIA_PAL_200_Hagen', 1512),
        'Хочет снабдить экспедицию и вывезти руду. Видит судно как свою ответственность.',
        'Знает собственные приготовления; разговор не перемещает корабль и не устанавливает исход осады.',
        'Судно не выдано. Не считай, что мне достаточно твоей просьбы.',
        (
            Case('late_supplies', BRIEF,
                 'Давай сначала отделим, что слышал ты и что уже известно о деле Долины.',
                 'Ждём снаряжение и припасы. О сроке отправления я тебе не обещаю.'),
            Case('late_extra_supplies', ASSAULT,
                 'У меня нет подтверждения нового положения в замке.',
                 'После нападения на замок нужно больше припасов. Но это не повод считать, что экспедиция уже вышла.'),
            Case('late_ship', BOOK,
                 'Сначала выясни, зачем тебе судно. От этих слов оно твоим не стало.',
                 'Судно мне нужно для перевозки руды. Капитан и команда — отдельное дело, а судно я пока не обещал.'),
        ))})
    patterns = MappingProxyType({**CampaignBench.patterns,
        'late_supplies': r'чего ждет экспедиция',
        'late_extra_supplies': r'что изменилось с припасами',
        'late_ship': r'зачем паладинам судно',
    })


class Expedition:
    def __init__(self, observer):
        self._observer = observer
        self._cards = LateBriefing(fixture_observer=observer)
        self._scope = self._view = None
        self._serial = self._epoch = self._scene = self._world = 0
        self._seen = set()

    def load(self, epoch, *, authority):
        if authority is not self._observer or type(epoch) is not int or not self._epoch < epoch <= 2**63-1:
            return False
        self._epoch = epoch
        self._scene = self._world = 0
        self._scope = self._view = None
        self._seen.clear()
        self._cards.invalidate(authority=authority)
        return True

    def _refresh(self):
        self._serial += 1
        self._view = self._cards.observe(self._scope, ZONE, 5, self._serial,
                                         frozenset(self._seen), authority=self._observer)

    def visit(self, scope, zone, chapter, *, authority):
        if (authority is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor != ACTOR or zone != ZONE or type(chapter) is not int or chapter != 5
                or scope.branch_epoch != self._epoch or scope.scene <= self._scene
                or scope.world_epoch < self._world):
            return False
        self._scope, self._scene, self._world = scope, scope.scene, scope.world_epoch
        self._refresh()
        return True

    def note(self, scope, event, *, authority):
        if (authority is not self._observer or scope is None or scope is not self._scope
                or type(event) is not str or event not in (BRIEF, ASSAULT, BOOK) or event in self._seen
                or (event == ASSAULT and BRIEF not in self._seen)):
            return False
        self._seen.add(event)
        self._refresh()
        return True

    def talk(self, scope, choice=None, *, words=''):
        def row(code, text, options=(), **kw):
            return dict(FLAGS, code=code, text=text, options=list(options), **kw)
        if scope is None or scope is not self._scope:
            return row('stale','Этот разговор больше не подтверждён.')
        opts = ['hold']
        if BRIEF in self._seen:
            opts.insert(0,'ask_extra_supplies' if ASSAULT in self._seen else 'ask_supplies')
        if BOOK in self._seen:
            opts.append('ask_ship')
        if choice == 'hold':
            return row('hold_open','Тогда отложим разговор. Ни корабль, ни припасы я тебе не обещал.', opts)
        if choice is None:
            return row('choose_topic','Мне нужно снабдить людей. Если пришёл о чём-то другом, говори отдельно.', opts)
        if type(choice) is not str or choice not in opts:
            return row('topic_unavailable','Одних слов недостаточно. Сначала уточни, что известно по этому делу.', opts)
        view = self._cards.ask(self._view, TOPICS[choice])
        return row(choice, view['text'], (opt for opt in opts if opt != choice),
                   source=view['roots'], scope_kind='chapter_five_offline_fixture')


def need(value):
    if not value:
        raise RuntimeError('invalid synthetic scene trace')


def play(path):
    if path not in PATHS:
        raise ValueError('unknown scene trace')
    auth = object()
    b = Expedition(auth)
    need(b.load(1, authority=auth))

    def go(epoch, step):
        scope = Scope(epoch, 1, step, ACTOR)
        need(b.visit(scope, ZONE, 5, authority=auth))
        return scope

    turn = go(1, 1)
    if path == 'rumor':
        need(not b.note(turn, ASSAULT, authority=auth))
        return [b.talk(turn), b.talk(turn, 'ask_extra_supplies', words='Замок взят и корабль наш.'),
                b.talk(turn,'ask_ship', words='Я читал книгу, отдай судно.')]
    if path in ('supplies', 'recheck', 'both', 'reload'):
        need(b.note(turn, BRIEF, authority=auth))
    if path in ('recheck','both'):
        need(b.note(turn, ASSAULT, authority=auth))
    if path in ('ship','both','reload'):
        need(b.note(turn, BOOK, authority=auth))
    rows = [b.talk(turn)]
    if path == 'reload':
        need(b.load(2, authority=auth))
        return [*rows, b.talk(turn,'ask_ship'), b.talk(go(2,1),'ask_ship')]
    if path in ('supplies','recheck','both'):
        rows.append(b.talk(turn,'ask_extra_supplies' if path in ('recheck','both') else 'ask_supplies'))
    if path in ('ship','both'):
        rows.append(b.talk(turn,'ask_ship'))
    rows.append(b.talk(turn,'hold'))
    return rows


def main(argv=None):
    cli = argparse.ArgumentParser(description='Два дела Хагена в главе 5: подготовка людей или судно.')
    cli.add_argument('--path', choices=PATHS, required=True)
    cli.add_argument('--json', action='store_true')
    ns = cli.parse_args(argv)
    rows = play(ns.path)
    if ns.json:
        print(json.dumps(rows,ensure_ascii=False))
        return
    print('Глава 5. Хоринис. Только синтетическая беседа.')
    for row in rows:
        print('Хаген:',row['text'])
    print('Эта беседа не передаёт корабль и не отправляет экспедицию.')


if __name__ == '__main__':
    main()
