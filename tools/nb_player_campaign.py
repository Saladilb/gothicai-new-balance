"""Playable shell for four independently scoped, existing GothicAI fixtures."""
import argparse
import json
from dataclasses import asdict

from nb_cavalorn_vatras_letter import Courier, PATH, VAT
from nb_ch1_road_network import FARM, ROAD, GATE, FARM_WORK, RoadNetwork
from nb_mines_report import demo as mines
from nb_bennet_release import demo as bennet
from nb_voyage_transition import demo as voyage

STAGES = (
    (1, 'Послание Кавалорна', ('deliver', 'archive', 'decline')),
    (2, 'Сводка из рудников', ('partial', 'hold', 'conflict', 'resolved')),
    (3, 'Дело Беннета', ('hold', 'rumor', 'review', 'released', 'recognized', 'reload')),
    (5, 'Корабль и Ирдората', ('declined', 'selected', 'quay', 'arrived')),
)
LABELS = (
    ('Передать лично', 'Сдать просроченное письмо в архив', 'Не брать письмо'),
    ('Доложить неполное', 'Отложить вывод', 'Оставить разночтение', 'Перепроверить'),
    ('Отложить дело', 'Услышать слух', 'Предъявить дневник', 'Проверить освобождение',
     'Узнать реакцию Беннета на помощь', 'Сменить сейв после освобождения'),
    ('Капитан отказался', 'Кандидат выбран', 'Проверен причал', 'Засвидетельствовано прибытие'),
)


def must(ok):
    if not ok:
        raise RuntimeError('Несогласованный вход синтетической сцены')


def letter(route):
    auth = object()
    road = RoadNetwork(world='fixture-chapter-1', branch='independent', player='hero', authority=auth, start=FARM)
    q = Courier(road=road, authority=auth)

    def transfer(action, rev):
        ticket = q.reserve(q.snapshot, action, authority=auth)
        must(ticket is not None)
        return q.receipt(q.snapshot, ticket, rev, outcome='committed', authority=auth)

    offer = q.discuss_terms(q.snapshot)
    if route == 'decline':
        must(not q.accept(q.snapshot, offer, agree=False))
    else:
        must(q.accept(q.snapshot, offer, agree=True))
        must(transfer('take_sealed', 2).cue == 'in_custody')
    must(q.visit(q.snapshot, PATH, 3, authority=auth))
    must(road.observe(road.scope, FARM_WORK, 2, authority=auth))
    must(road.visit(road.scope, ROAD, 3, authority=auth))
    must(road.visit(road.scope, GATE, 4, authority=auth))
    gate = road.reserve_check(road.scope, 'farm', authority=auth)
    must(gate is not None and road.check_receipt(road.scope, gate, 5, admitted=True, authority=auth).code == 'gate_admitted')
    rev = 12 if route == 'archive' else 6
    must(q.visit(q.snapshot, VAT, rev, authority=auth))
    turn = q.talk(q.snapshot)
    if route != 'decline':
        turn = transfer('file_late' if route == 'archive' else 'deliver', rev + 1)
    return [{'result': turn.cue, 'text': turn.line, 'actor': 'Ватрас',
             'options': list(q.input_choices(q.snapshot)), 'fixture_outcome': asdict(q.outcome),
             'ordinary_gate_fixture': road.admitted}]


class Run:
    def __init__(self):
        self.cursor = 0

    def choose(self, choice, *, captain='jack'):
        if self.cursor >= len(STAGES):
            raise ValueError('Проход уже закончился')
        chapter, title, allowed = STAGES[self.cursor]
        if choice not in allowed:
            raise ValueError(f'В главе {chapter} доступны: {", ".join(allowed)}')
        if captain not in {'jack', 'jorgen'}:
            raise ValueError('Выберите Джека или Йоргена')
        play = (letter, mines, bennet, lambda c: voyage(captain, c))[self.cursor]
        trace = play(choice)
        self.cursor += 1
        return {'chapter': chapter, 'title': title, 'choice': choice, 'trace': trace,
                'next_is_manual_snapshot': self.cursor < len(STAGES), 'imports_previous_facts': False,
                'changes_engine': False, 'native_verified': False,
                'checkpoint': 'Отдельный синтетический снимок, не открытие главы.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--choices', nargs='+', help='Одна или несколько последовательных локальных веток; без аргумента — меню')
    parser.add_argument('--captain', default='jack', choices=('jack', 'jorgen'))
    args = parser.parse_args()
    run = Run()
    if args.choices is not None:
        if len(args.choices) > len(STAGES) or any(c not in STAGES[i][2] for i, c in enumerate(args.choices)):
            parser.error('Недопустимая последовательность. Без --choices доступно меню.')
        for choice in args.choices:
            print(json.dumps(run.choose(choice, captain=args.captain), ensure_ascii=False))
        return
    print('Офлайн-проход. Следующая глава — независимый снимок. Допуски и знания не переносятся.')
    while run.cursor < len(STAGES):
        chapter, title, allowed = STAGES[run.cursor]
        print(f'\nГлава {chapter}. {title}')
        for number, label in enumerate(LABELS[run.cursor], 1):
            print(f'{number}. {label}')
        try:
            choice = input('Выбор (q — выйти): ').strip()
        except EOFError:
            break
        if choice == 'q':
            break
        if choice in tuple(str(n) for n in range(1, len(allowed)+1)):
            choice = allowed[int(choice)-1]
        try:
            row = run.choose(choice, captain=args.captain)
        except ValueError as exc:
            print(exc)
            continue
        for line in row['trace']:
            print(f"{line.get('actor', '')}: {line.get('text') or line['result']}")
            if line.get('options'):
                print('Можно обсудить: ' + ', '.join(line['options']))
        print(row['checkpoint'])


if __name__ == '__main__':
    main()
