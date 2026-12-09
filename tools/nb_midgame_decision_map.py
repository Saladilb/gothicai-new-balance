"""Generate a player decision map from two executed middle-game fixtures."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path

from nb_missing_people import walkthrough as investigate
from nb_jharkendar_return import walkthrough as homecoming

WINDOWS = {
    'investigation':'Хоринис: из чего получается зацепка',
    'jharkendar':'Яркендар: выйти из шахты не значит вернуться',
    'mainland':'Хоринис и ферма: кто действительно вернулся',
}
LABELS = {
    'follow_lucia':'Уточнить след Люсии у Эльвриха',
    'farm':'Спросить Корда на ферме',
    'witness':'Поговорить с очевидцем',
    'camp':'Вернуться к материалам в лагере Декстера',
    'verify_destination':'Сверить направление по документу',
    'ask_patrick':'Спросить Патрика',
    'check_departure':'Проверить возможность ухода из шахты',
    'ask_water_mages':'Расспросить магов Воды о дороге',
    'seek_home_witness':'Искать свидетеля уже на этой стороне',
    'check_farm':'Отдельно проверить ферму',
    'ask_vatras':'О судьбе остальных спросить Ватраса',
    'check_patrick':'Отдельно проверить встречу с Патриком',
}

@dataclass(frozen=True)
class Case:
    key:str
    window:str
    bench:str
    path:str
    node_or_result:str
    sight:str
    boundary:str
    alternative:str
    options:tuple[str,...]

CASES=(
    Case('witness','investigation','missing','witness','report',
         'Эльврих лично рассказывает, как схватили его и Люсию. Это свидетельство одного человека.',
         'Открывается отдельный разговор о следе Люсии, не доказательство судьбы всей группы.',
         'О других пропавших можно спросить Корда: его собственное дело — Патрик.',
         ('follow_lucia','farm')),
    Case('statement','investigation','missing','statement','report',
         'Есть только слова Декстера; бумаги в разговоре не предъявлено.',
         'Ватрас просит проверить слова. Вариант сверить направление по документу ещё отсутствует.',
         'Поговорить с очевидцем или вернуться к материалам лагеря.',
         ('witness','camp')),
    Case('unpresented','investigation','missing','unpresented','report',
         'Герой осмотрел бумагу, но Ватрас её не видел.',
         'При себе иметь бумагу недостаточно: исполняемая карта этого снимка не даёт варианта сверять направление.',
         'В отдельном подтверждённом варианте предъявленная Ватрасу бумага меняет ответ. Это не переход из этой карточки.',
         ()),
    Case('document','investigation','missing','document','report',
         'Ватрас сам видел предъявленную бумагу из лагеря.',
         'Можно разбирать направление, но не считать, что люди уже вернулись или что открыт переход.',
         'Если нет предъявления, отдельно проверять очевидцев и материалы, а не угадывать направление.',
         ('verify_destination',)),
    Case('mine_wait','jharkendar','return','rumor','needs_safe_departure',
         'Патрик ещё не подтверждал уход из шахты.',
         'Доступна проверка возможности ухода; разговор о дальней дороге пока не предлагается.',
         'Не принимать общие слова о свободе за результат; начать с местной проверки.',
         ('check_departure',)),
    Case('mine_left','jharkendar','return','hero_returned','left_not_arrived',
         'Патрик подтверждает уход из шахты; прибытие домой не наблюдалось.',
         'Можно спросить магов Воды о дороге. Это тема разговора, не запуск перехода.',
         'Дальше отдельно проверить, кого видели на материке. Присутствие героя никого за собой не подтягивает.',
         ('ask_water_mages',)),
    Case('hero_here','mainland','return','hero_returned','needs_home_witness',
         'Стенд отдельно наблюдал прибытие героя на материк; других здесь ещё не наблюдали.',
         'У Ватраса остаётся поиск местного свидетеля, не вывод о вернувшейся группе.',
         'Проверить конкретного очевидца. Не переносить сюда отчёт из шахты как факт присутствия.',
         ('seek_home_witness',)),
    Case('group_here','mainland','return','group_home','townspeople_home',
         'У Ватраса подтверждено прибытие горожан. Патрика на ферме ещё отдельно не наблюдали.',
         'Становится уместно проверить ферму, но факт о группе не засчитывается за Патрика.',
         'Корд просит проверить именно местную встречу с Патриком; можно оставить его судьбу открытой.',
         ('check_farm',)),
    Case('cord_saw','mainland','return','patrick_home','cord_own_witness',
         'На ферме наблюдали Патрика; Корд сам подтверждает эту встречу.',
         'Это подтверждение именно Патрика. Круг наблюдения Корда не расширяется на остальных пленников.',
         'О прочих отдельно спросить Ватраса.',
         ('ask_vatras',)),
)

def model(window=None):
    if window is not None and window not in WINDOWS:
        raise ValueError('unknown map window')
    runs={}
    cards=[]
    for case in CASES:
        if window is not None and case.window!=window:
            continue
        key=(case.bench,case.path)
        if key not in runs:
            runs[key]=(investigate if case.bench=='missing' else homecoming)(case.path)
        trace=runs[key]
        live=[r for r in trace if r.get('node',r['result'])==case.node_or_result]
        if len(live)!=1:
            raise ValueError('scene drift: '+case.key)
        row=live[0]
        if tuple(row['options'])!=case.options or row['source_kind']!='reconstructed_notr_not_live_nb':
            raise ValueError('decision drift: '+case.key)
        if row['native_verified'] is not False or row['game_actions'] is not False or row['quest_progress_changed'] is not False:
            raise ValueError('unsafe scope: '+case.key)
        successor=None
        if case.bench=='missing':
            index=trace.index(row)
            if index+1<len(trace):
                nxt=trace[index+1]
                if nxt['node'] not in row['options']:
                    raise ValueError('unsupported local transition: '+case.key)
                successor={'option':nxt['node'],'npc':nxt['actor'],'text':nxt['text']}
        cards.append(dict(id=case.key,window=case.window,bench=case.bench,path=case.path,
                          npc=row['actor'],source=row['source'],source_kind=row['source_kind'],
                          control='local_fixture_option' if case.bench=='missing' else 'conversation_topic_only',
                          sight=case.sight,options=[{'id':k,'label':LABELS[k]} for k in row['options']],
                          boundary=case.boundary,alternative=case.alternative,text=row['text'],successor=successor))
    return {'native_verified':False,'fixture_continuation_across_benches':False,'cards':cards}

def render(data):
    lines=['# Кого действительно нашли? Карта решений по пропавшим',
           '',
           'Читайте нужное окно по тому, что **уже подтверждено**, а не по тому, что персонажи предполагают. '
           'Это практические карточки двух независимых офлайн-стендов. Между ними нет доступного маршрута, '
           'переноса фактов, общих сохранений или квестовых прав.',
           '',
           '**Как читать:** у Ватраса в первом окне перечислены разрешённые локальные ветки задачи. '
           'Дальше перечислены только темы разговора или проверки; ни одна не перемещает героя или других NPC. '
           'Запасной ход бывает сравнением с другим снимком, не скрытой кнопкой.',
           '']
    previous=None
    for card in data['cards']:
        if card['window']!=previous:
            lines+=['## '+WINDOWS[card['window']],'']
            previous=card['window']
        options=', '.join(o['label'] for o in card['options']) or 'Нет перехода из этого снимка.'
        if card['control']=='conversation_topic_only':
            options+=' (разговор или наблюдение, не переход)'
        cli='nb_missing_people.py' if card['bench']=='missing' else 'nb_jharkendar_return.py'
        lines += [f"### {card['npc']}: {card['sight']}", '',
                  '- **Что можно сейчас:** '+options,
                  '- **Что изменится или нет:** '+card['boundary'],
                  '- **Запасной ход:** '+card['alternative'], '',
                  'Реплика стенда: «'+card['text']+'»', '']
        if card['successor'] is not None:
            follow=card['successor']
            lines += [f"Следующий исполненный шаг ({follow['npc']}): «{follow['text']}»", '']
        lines += [f"[Сюжетная опора NotR]({card['source']}) · проверка: `python -B tools/{cli} --path {card['path']}`", '']
    lines+=['## Где заканчивается доказательство','',
            '**NotR:** ссылки ведут на закреплённые реконструированные оригинальные скрипты, а не на NB. '
            '**Офлайн:** варианты и реплики получены фактическим исполнением двух синтетических стендов. '
            '**Дизайн:** объяснения, запасные ходы и границы доказательства предложены для проекта. '
            '**Live NB:** не проверялся. Карта ничего не открывает, не пересылает наблюдения между ветками и не подтверждает игровой прогресс.','']
    return '\n'.join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--window',choices=tuple(WINDOWS))
    p.add_argument('--format',choices=('md','json'),default='md')
    p.add_argument('--check',type=Path,help='check an existing rendered Markdown rather than emit it')
    args=p.parse_args()
    rendered=render(model(args.window))
    if args.check is not None:
        if args.format!='md':
            p.error('--check verifies Markdown')
        if args.check.read_bytes()!=rendered.encode('utf-8'):
            raise SystemExit('decision map drift')
        print('decision map exact match')
    elif args.format=='json':
        print(json.dumps(model(args.window),ensure_ascii=False))
    else:
        import sys
        sys.stdout.buffer.write(rendered.encode('utf-8'))

if __name__=='__main__':
    main()
