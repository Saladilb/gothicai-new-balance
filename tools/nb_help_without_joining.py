"""One player goal, three independent executions of inherited local rules."""
import argparse
import json

from nb_city_choices import CityBench
from nb_herb_errand import Errand
from nb_missing_people import Investigation, NODES
from nb_scene_slice import Scope

SLOTS = {
    'masters': ('Городские мастера', 'Хараду важна конкретная работа и отдельно согласие мастеров.'),
    'farm': ('Двор Онара', 'Текле нужен помощник на одно поручение, а не новый наёмник.'),
    'water': ('Дело магов Воды', 'Ватрасу нужно не громкое обещание, а сведения о конкретных пропавших.'),
}
MODES = ('continue', 'step_back', 'unconfirmed')
GOAL = 'Чем я могу помочь, не вступая ни в чью гильдию?'
MASTER_SOURCE = 'DIA_VLK_412_Harad.d#L119-L260 (прежний пин nb_campaign_route)'


def run(slot, mode):
    if not __debug__:
        raise RuntimeError('fixture checks require Python without optimization')
    if slot not in SLOTS or mode not in MODES:
        raise ValueError('unknown fixture or decision')
    auth = object()
    if slot == 'masters':
        host = CityBench(auth)
        assert host.load(1, authority=auth)
        facts = {
            'continue': ('harad_trial_ok',),
            'step_back': ('harad_orc_task',),
            'unconfirmed': ('harad_orc_task',),
        }[mode]
        initial = host.observe(Scope(1, 1, 1, 'harad'), 'khorinis_workshops', 1,
                               frozenset(facts), authority=auth)
        first = host.ask(initial, 'Что мне делать дальше?')
        question = {
            'continue': 'Что мне делать дальше?',
            'step_back': 'Есть другой путь?',
            'unconfirmed': 'Я уже выполнил твою пробу.',
        }[mode]
        final = host.ask(initial, question)
        return first, final, [final['response']], MASTER_SOURCE

    if slot == 'farm':
        host = Errand(auth)
        assert host.load(1, 'farm-bench', authority=auth)
        turn = host.observe(Scope(1, 1, 1, 'thekla'), 'onar_farm', authority=auth)
        first = host.ask(turn)
        if mode == 'unconfirmed':
            assert not host.task_choice(turn, True, authority=object())
            final = host.ask(turn, 'Я уже всё принёс.')
        else:
            assert host.task_choice(turn, mode == 'continue', authority=auth)
            final = host.ask(turn)
        return first, final, final['options'], final['source']

    host = Investigation(auth)
    assert host.load(1, authority=auth)

    def visit(node, serial):
        actor, _, zone, _ = NODES[node]
        return host.observe(Scope(1, serial, serial, actor), zone, authority=auth)

    initial = visit('harbor', 1)
    first = host.inspect(initial)
    if mode == 'step_back':
        assert host.advance(initial, 'farm')
        final = host.inspect(visit('farm', 2))
    else:
        assert host.advance(initial, 'witness')
        turn = visit('witness', 2)
        assert host.evidence(turn, 'elvrich_testimony',
                             authority=auth if mode == 'continue' else object()) == (mode == 'continue')
        if mode == 'continue':
            assert host.advance(turn, 'report')
            turn = visit('report', 3)
        else:
            assert not host.advance(turn, 'report')
        final = host.inspect(turn)
    return first, final, final['options'], final['source']


ACTION_LABELS = {
    'ask_masters': 'узнать, кто из мастеров ещё не дал согласия',
    'ask_hakon': 'спросить Хакона, что произошло',
    'clarify': 'уточнить вопрос о работе, не утверждать, что проба пройдена',
    'ask_sagitta': 'спросить Сагитту о поручении для Теклы',
    'decline': 'отказаться от поручения',
    'ask_for_errand': 'вернуться к Текле за поручением позже',
    'follow_lucia': 'расспросить о следе Люсии',
    'farm': 'спросить Корда о Патрике',
    'camp': 'проверить направление горного лагеря',
}


def compare(slot, mode):
    first, final, options, source = run(slot, mode)
    protected = ('native_verified', 'game_actions', 'quest_progress_changed')
    if any(row[key] is not False for key in protected for row in (first, final)):
        raise ValueError('comparison must stay read-only')
    label, motive = SLOTS[slot]
    return {
        'slot': slot, 'title': label, 'player_goal': GOAL, 'scope': 'independent_offline_fixture',
        'motive': motive, 'mode': mode, 'initial': first['text'], 'actor': final['actor'],
        'result': final.get('response', final.get('result')), 'reply': final['text'],
        'next': [{'id': key, 'label': ACTION_LABELS[key]} for key in options],
        'source': source, 'native_verified': False, 'game_actions': False,
        'quest_progress_changed': False, 'membership_changed': False,
    }


OUTCOMES = {
    'continue': 'проверенная возможность помочь',
    'step_back': 'другая возможность, когда первый путь не подходит',
    'unconfirmed': 'неподтверждённое заявление или наблюдение',
}


def render(rows):
    blocks = [GOAL, 'Три независимых слота стенда. Это не переход между локациями игры.']
    for row in rows:
        nxt = '; '.join(x['label'] for x in row['next']) or 'нет подтверждённого следующего хода в этой сцене'
        blocks.extend((f"\n{row['title']} / {OUTCOMES[row['mode']]}",
                       row['motive'], f"Начало: {row['initial']}",
                       f"{row['actor']}: {row['reply']}", f"Дальше: {nxt}", f"Опора: {row['source']}"))
    return '\n'.join(blocks)


def main(argv=None):
    cli = argparse.ArgumentParser(description='Сравнение помощи без вступления. Только локальные независимые сцены.')
    cli.add_argument('--scene', choices=(*SLOTS, 'all'), default='all')
    cli.add_argument('--choice', choices=(*MODES, 'all'), default='all')
    cli.add_argument('--json', action='store_true')
    cmd = cli.parse_args(argv)
    rows = [compare(slot, mode) for slot in (SLOTS if cmd.scene == 'all' else (cmd.scene,))
            for mode in (MODES if cmd.choice == 'all' else (cmd.choice,))]
    print(json.dumps(rows, ensure_ascii=False) if cmd.json else render(rows))


if __name__ == '__main__':
    main()
