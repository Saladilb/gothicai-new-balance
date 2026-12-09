"""Chapters 5–6, source-informed original NotR offline cards. Not a verified NB adapter."""

import argparse
import json
from types import MappingProxyType

from nb_scene_slice import Scope
from nb_world_response_cards import Bench, CARDS as EARLY_CARDS, Card, Case, PATTERNS

SCRIPT_TREE = 'https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/_work/Data/Scripts/Content/Story/Dialoge/'

def source(file, line):
    return 'Восстановленные сценарии NotR 2.7 EN, не подтверждение NB: ' + SCRIPT_TREE + file + '.d#L' + str(line)

CARDS = MappingProxyType({
    'jack': Card('Джек', 'khorinis_lighthouse', (5,), source('DIA_VLK_444_Jack', 398),
        'Хочет вернуться в море, но не бросит маяк без человека, которому доверяет.',
        'Знает свой маяк и Брайана. Не распоряжается долгами монастыря или паладинским кораблём.',
        'За паладинов не поручусь. Маяк и корабль — разные дела.',
        (Case('help', 'jack_handoff_observed',
              'Я бы снова вышел в море. Только маяк сам себя не охранит. Поговори с Брайаном из кузни Харада.',
              'Знаю, что Брайан согласился присмотреть за маяком. Теперь можно вернуться к разговору о капитане.'),
         Case('captain', 'jack_handoff_observed',
              'Капитаном? Сначала нужен сменщик на маяке. Спроси Брайана, согласен ли он.',
              'Если капитана ещё нет, давай обсудим мой выход в море. Один разговор о маяке меня капитаном не делает.'))),
    'jorgen': Card('Йорген', 'monastery_courtyard', (5,), source('DIA_VLK_4250_Jorgen', 385),
        'Хочет выйти в море, но не уйдёт, пока у него долг перед Пирокаром.',
        'Знает свои обязательства в монастыре. Не знает, почему другой кандидат отказался.',
        'Слово Пирокара не заменю. Если он тебя не принимал, спроси его сам.',
        (Case('help', 'jorgen_release_observed',
              'К морю я бы пошёл. Но у меня остался долг перед Пирокаром. Спроси его, что осталось уладить.',
              'С Пирокаром вопрос закрыт. Теперь можем поговорить о корабле, команде и твоём предложении.'),
         Case('captain', 'jorgen_release_observed',
              'Согласиться не могу, пока Пирокар меня не отпустил. За него я этого не решу.',
              'Из монастыря уйти могу. У тебя уже есть корабль и люди? Вот о чём теперь надо договориться.'))),
    'torlof': Card('Торлоф', 'onar_farm', (5,), source('DIA_SLD_801_Torlof', 1174),
        'Считает корабль и людей делом серьёзным. Его интересы расходятся с интересами паладинов.',
        'Знает, что просил сделать в Долине. Чужого слова за выполненное дело не примет.',
        'С кораблём паладинов разбирайся сам. От их имени я тебе ничего не обещал.',
        (Case('help', 'torlof_terms_observed',
              'Без корабля и людей о море не говорю. А если хочешь именно меня, сначала расспроси о моём условии в Долине.',
              'Твоё дело в Долине подтвердилось. Это повод вернуться к условиям, а не считать, что команда уже в сборе.'),
         Case('captain', 'torlof_terms_observed',
              'За красивые слова я в капитаны не нанимаюсь. И у меня есть своё условие. Если оно тебе не по душе, ищи другого.',
              'Я услышал подтверждение по Долине. Об остальных условиях поговорим отдельно; капитаном я ещё не стал.'))),
    'pedro_irdorath': Card('Педро на острове Ирдората', 'irdorath', (6,), source('DIA_NOV_600_Pedro_DI', 130),
        'Боится остаться на острове. Чем ближе к спасению, тем охотнее рассказывает, что видел лично.',
        'Помнит допрос и увиденное в зале. Точный порядок действий не запомнил.',
        'Ни за капитана, ни за монастырь я не отвечаю. Могу рассказать только то, что видел сам.',
        (Case('help', 'pedro_ship_arrival_observed',
              'Я могу рассказать об острове, но сперва выведи меня к кораблю.',
              'Когда меня водили на допрос, я видел потайной ход в зале. Спроси, что я запомнил.'),
         Case('information', 'pedro_ship_arrival_observed',
              'Сначала доберёмся до корабля. Тогда расскажу, что мне удалось увидеть.',
              'В том зале шаман приводил ход в действие настенными факелами. Порядок я точно не помню и не знаю, куда ведёт ход.'))),
    'girion_irdorath': Card('Гирион на острове Ирдората', 'irdorath_ship', (6,), source('DIA_PAL_207_Girion_DI', 270),
        'Следит за кораблём и его возвращением. Не подменяет разговор с капитаном своим согласием.',
        'Отталкивается от подтверждённого итога, не от слов героя. Не ведёт корабль вместо капитана.',
        'За других не говорю. Об отплытии спросишь капитана, когда закончишь дело на острове.',
        (Case('help', 'girion_island_outcome_observed',
              'Пока дело на острове не закончено, обсуждать отплытие рано.',
              'Главное дело на острове закончено. Об отплытии теперь говори с капитаном, не со мной.'),
         Case('departure', 'girion_island_outcome_observed',
              'Подтверждения с острова ещё нет. Просто подняться на борт недостаточно.',
              'Подтверждение есть. Корабль поведёт капитан; передай ему, что готов уходить.'))),
})

class CampaignBench(Bench):
    cards = MappingProxyType({**EARLY_CARDS, **CARDS})
    patterns = MappingProxyType({
        **PATTERNS,
        'captain': r'(?:станешь моим капитаном|можешь стать капитаном|можешь быть моим капитаном|мне нужен капитан)',
        'information': r'(?:что ты видел на острове|что ты знаешь об острове|как пройти вглубь острова)',
        'departure': r'(?:можем отплывать|когда мы отплываем|пора уходить с острова)',
    })


def walkthrough(question='Чем ты можешь помочь?', actor_filter=None, stage='both'):
    authority = object()
    bench = CampaignBench(fixture_observer=authority)
    rows = []
    for scene, (actor, card) in enumerate(CARDS.items(), 1):
        if actor_filter and actor != actor_filter:
            continue
        for witnessed in (False, True):
            if stage != 'both' and witnessed != (stage == 'after'):
                continue
            turn = bench.observe(Scope(1, card.chapters[0], scene, actor), card.zone, card.chapters[0],
                                 scene*2+int(witnessed),
                                 frozenset({card.cases[0].witness}) if witnessed else frozenset(),
                                 authority=authority)
            rows.append({'observed': witnessed, **bench.ask(turn, question)})
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--question', default='Чем ты можешь помочь?')
    parser.add_argument('--actor', choices=tuple(CARDS))
    parser.add_argument('--fixture-stage', choices=('before', 'after', 'both'), default='both',
                        help='Select a controlled fixture snapshot, not a New Balance quest state')
    args = parser.parse_args()
    print(json.dumps(walkthrough(args.question, args.actor, args.fixture_stage), ensure_ascii=False))
