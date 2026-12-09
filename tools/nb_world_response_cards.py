"""Small opt-in NB dialogue bench beyond the gates. Never changes game progression."""
from dataclasses import dataclass
import argparse
import json
import re
import unicodedata

from nb_scene_slice import Fact, Group, Scope, context_slice

GOLD='Руководство Gothic II Gold (роль и место); не правила NB'
PINNED='Исходная сюжетная опора в точном +221; не проверка NB'
ADDON='Руководство «Ночи Ворона», Круг Воды и новая область; не правила NB'

@dataclass(frozen=True)
class Case:
    topic: str
    witness: str
    missing: str
    observed: str
    chapters: tuple[int,...]=()

@dataclass(frozen=True)
class Card:
    label: str
    zone: str
    chapters: tuple[int,...]
    roots: str
    motive: str
    local_source: str
    no_authority: str
    cases: tuple[Case,...]


CARDS={
    'harad': Card('Харад','khorinis',(1,),GOLD,
        'Смотрит на ремесло и на то, что ученик реально сделал.',
        'Своя мастерская и собственная проверка ученика. Не журнал ополчения.',
        'С городскими делами к тем, кто за них отвечает. Я говорю за свою мастерскую.',
        (Case('help','harad_work_seen','Скажи, какую работу ты сделал. Я не возьмусь за ученика только из-за хорошего рассказа.',
              'Эту работу я видел. Теперь можем поговорить о том, чему ты хочешь у меня учиться.'),)),
    'hagen': Card('Лорд Хаген','upper_khorinis',(1,2,3),GOLD+'; '+PINNED,
        'Отвечает за решение паладинов; меньше всего хочет действовать по пересказу.',
        'Собственный допуск и полученный официальный доклад, не лагерные слухи.',
        'Решение за паладинами, когда есть основание. Поручиться вместо чужой гильдии не могу.',
        (Case('help','hagen_audience_seen','За одно обещание ничего не будет. Сначала узнай у городских, как попасть на приём.',
              'Раз уж тебя привели, говори. Только суть дела, остальное выясним потом.'),
         Case('report','hagen_letter_seen','Слух не заменит донесение. Если Гаронд прислал письмо, предъяви его.',
              'Письмо Гаронда у тебя. Покажи, что он пишет; дальше решу, что делать.'))),
    'lares': Card('Ларес','khorinis_port',(1,),GOLD,
        'Подсказывает кому и куда идти, но не обещает чужую поддержку.',
        'Личное знакомство и знакомая дорога от порта; не решение Ли или стражи.',
        'За Ли я не решаю. Могу подсказать, где с ним поговорить.',
        (Case('help','lares_intro_seen','Сначала скажи, куда собрался. Если ищешь наёмников, говорить нужно с Ли.',
              'Если идёшь к Ли, могу проводить часть пути. За приём к нему не ручаюсь.'),)),
    'lee': Card('Ли','onar_farm',(1,),GOLD,
        'Защищает людей Онара и не хочет обещать место тому, за кого не может ответить.',
        'Свои наёмники и разговоры при дворе; не распоряжения города или магов.',
        'О городском пропуске спрашивай городских. Я не распоряжаюсь их воротами.',
        (Case('help','lee_contact_seen','Если хочешь к наёмникам, сначала поговори со мной. Обещать место заранее не стану.',
              'Мы уже говорили о твоём деле. Можем продолжить разговор с наёмниками, но решения я ещё не объявлял.'),)),
    'pedro': Card('Педро','monastery_gate',(1,),GOLD,
        'Следит, кто может войти; не решает за совет магов.',
        'Собственная проверка перед монастырём, не чужая рекомендация и не запись о ритуале.',
        'С решением совета ко мне не ходят. Я проверяю только условия входа.',
        (Case('help','monastery_terms_seen','Просто так не пущу. Можешь спросить действующие условия у ворот.',
              'Условия ты уже слышал. Когда выполнишь, подойди ко мне снова.'),)),
    'garond': Card('Гаронд','mining_castle',(2,4),PINNED,
        'Собирает проверяемые сведения о людях и угрозах, а не рассказы о подвигах.',
        'Собственные получения докладов и состояние в замке; не решение Хагена.',
        'Я отвечаю за замок и донесения. Что решат в Хоринисе, скажет Хаген.',
        (Case('help','garond_assignment_seen','Нужны сведения, а не обещание помочь. Спроси, о каких людях мне ещё не доложили.',
              'Мы уже говорили о шахтах. Проверь, о ком у тебя есть сведения, и докладывай конкретно.',(2,)),
         Case('report','garond_report_seen','Что ты видел сам? Про шахту, где не был, за других не отчитывайся.',
              'Этот доклад я принял. Когда картина будет полной, поговорим о письме.',(2,)),
         Case('help','garond_dragon_report_seen','Ты пришёл с вестью об угрозе или хочешь узнать о положении в замке? Говори прямо.',
              'Мы уже говорили об угрозе. Расскажи, что изменилось с тех пор.',(4,)),
         Case('report','garond_dragon_report_seen','Что именно ты видел? Подробности важнее храброго рассказа.',
              'Твой доклад об угрозе я уже принял. Если есть новое, говори.',(4,)))),
    'saturas': Card('Сатурас','addon_ruins',(2,3),ADDON,
        'Отделяет дело Круга Воды от чужих обещаний, не выдаёт разрешение за знакомство.',
        'Маги Воды знают собственные дела и услышанные лично сведения; не журнал паладинов.',
        'Разрешение паладинов здесь не от меня. Если дело касается магов Воды, расскажи, что видел.',
        (Case('help','water_brief_seen','Сначала скажи, по какому делу пришёл к магам Воды. Я не додумываю за тех, кого здесь нет.',
              'Мы уже говорили о нашем деле. Что тебе ещё нужно узнать?'),
         Case('report','water_brief_seen','Опиши, что видел сам. Слова неизвестно чьего посланника ещё не подтверждение.',
              'Твоё сообщение по нашему делу уже услышали. Остальное сверим отдельно.'))),
    'vatras': Card('Ватрас','khorinis_temple',(1,2,3),GOLD+'; '+ADDON,
        'Ему важнее что герой видел, чем имя человека, который помог.',
        'Личный разговор у храма и собственные дела магов Воды, не убеждения стражника.',
        'Кто бы тебя ни рекомендовал, о городских воротах решаю не я.',
        (Case('help','vatras_talk_seen','Расскажи о своих действиях. Имя того, кто тебе помог, можешь не называть.',
              'Выслушал, что ты видел. Чужих слов от твоего имени повторять не буду.'),
         Case('report','vatras_talk_seen','Не смешивай собственное наблюдение и то, что тебе пересказали.',
              'С твоих слов понял, что ты видел сам. Имена, о которых не хочешь говорить, не нужны.'))),
    'pyrokar': Card('Пирокар','monastery_inner',(3,4),GOLD+'; '+PINNED,
        'Не выдаёт решение совета за слух о ритуале.',
        'Личное участие и штатный исход ритуала; не слова игрока о его окончании.',
        'За Хагена и Ли не решаю. Сюда приходи по делу огненных магов.',
        (Case('help','ritual_seen_complete','Разговор о ритуале не означает, что он совершён. Сначала выясни, что ещё не сделано.',
              'Ритуал завершён. Если пришёл поговорить об Оке, говори.'),
         Case('report','ritual_seen_complete','Не называй Око восстановленным, пока это не подтвердится.',
              'Да, ритуал состоялся. Что именно ты хочешь узнать об Оке?'))),
}

# Semantic aliases are short whole clauses, not a fictional password.
PATTERNS={
    'help':r'(?:чем ты можешь помочь(?: мне)?|чем можешь помочь|как ты можешь помочь|можешь мне помочь|есть ли для меня помощь)',
    'report':r'(?:я хочу доложить|могу ли я доложить|кому рассказать что я видел|у меня есть доклад)',
    'permission':r'(?:можешь дать мне разрешение за другую гильдию|дашь разрешение от другой гильдии)',
}
FLAGS=dict(game_actions=False,native_verified=False,quest_progress_changed=False,proof_kind='fixture_observation_only')

@dataclass(frozen=True)
class Observation:
    scope: Scope
    zone: str
    chapter: int
    serial: int
    witnessed: frozenset[str]


class Bench:
    cards = CARDS
    patterns = PATTERNS

    def __init__(self, *, fixture_observer):
        if fixture_observer is None:
            raise ValueError('fixture observer required')
        self.__authority=fixture_observer
        self.__serial=0
        self.__seen=None

    def observe(self,scope,zone,chapter,serial,witnessed,*,authority):
        if authority is not self.__authority:
            return None
        card=self.cards.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (card and card.zone==zone and type(chapter) is int and chapter in card.chapters
                and type(serial) is int and self.__serial<serial<2**31
                and type(witnessed) is frozenset and witnessed<={c.witness for c in card.cases if not c.chapters or chapter in c.chapters}):
            self.__seen=None
            return None
        self.__serial=serial
        self.__seen=Observation(scope,zone,chapter,serial,witnessed)
        return self.__seen

    def invalidate(self,*,authority):
        if authority is self.__authority:
            self.__seen=None

    def ask(self,voice,text):
        if voice is None or voice is not self.__seen:
            return dict(FLAGS,result='unobserved',text='Сначала нужно подтвердить, с кем ты говоришь.',facts=[])
        card=self.cards[voice.scope.actor]
        if (type(text) is not str or len(text)>160
                or any(unicodedata.category(c).startswith('C') for c in text)):
            topic=None
        else:
            t=' '.join(unicodedata.normalize('NFC',text).casefold().replace('ё','е').split())
            t=t.removesuffix('?').removesuffix('.')
            topic=next((k for k,p in self.patterns.items() if re.fullmatch(p,t)),None)
        case=next((k for k in card.cases if k.topic==topic and (not k.chapters or voice.chapter in k.chapters)),None)
        if topic=='permission':
            code,line='no_authority',card.no_authority
        elif case is None:
            code,line='plain_conversation','Уточни, о чём хочешь поговорить. По одной фразе я не меняю решения.'
        elif case.witness in voice.witnessed:
            code,line='next_existing_conversation',case.observed
        else:
            code,line='explain_without_promise',case.missing
        facts=(Fact(voice.scope,'persona.'+voice.scope.actor,Group.PERSONA,card.motive),
               Fact(voice.scope,'local.'+voice.scope.actor,Group.LOCAL,card.local_source))
        if case is not None:
            facts+=(Fact(voice.scope,'relevant.'+voice.scope.actor,Group.LOCAL,line),)
        portable=context_slice(voice.scope,voice.scope,('speech',),facts)
        return dict(FLAGS,result=code,text=line,actor=card.label,zone=card.zone,chapter=voice.chapter,
                    roots=card.roots,facts=portable.model_payload())


def walkthrough(question='Чем ты можешь помочь?'):
    authority=object()
    b=Bench(fixture_observer=authority)
    rows=[]
    samples=[(actor,c,c.chapters[0]) for actor,c in CARDS.items()]+[("garond",CARDS["garond"],4)]
    for i,(actor,c,chapter) in enumerate(samples,1):
        for witnessed in (False,True):
            stamp=i*2+int(witnessed)
            relevant=next(case for case in c.cases if not case.chapters or chapter in case.chapters)
            evidence=frozenset({relevant.witness}) if witnessed else frozenset()
            view=b.observe(Scope(1,1,i,actor),c.zone,chapter,stamp,evidence,authority=authority)
            rows.append(dict(witnessed=witnessed, **b.ask(view,question)))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--question',default='Чем ты можешь помочь?')
    args=parser.parse_args()
    print(json.dumps(walkthrough(args.question),ensure_ascii=False))
