"""Refusal with an actionable local alternative. Offline NotR-informed fixture, not installed NB."""
import argparse
from dataclasses import dataclass
import json
from types import MappingProxyType
import unicodedata

from nb_scene_slice import Fact, Group, Scope, context_slice

ROLES = MappingProxyType({
    'harad': ('Харад', 'khorinis_workshops', 'Кузнец различает своё одобрение и готовность всех мастеров.'),
    'bosper': ('Боспер', 'khorinis_workshops', 'Лукодел смотрит на охотничье ремесло, а не на воинское звание.'),
    'andre': ('Андре', 'khorinis_barracks', 'Принимает в ополчение по основаниям, а не по заверениям.'),
    'martin': ('Мартин', 'khorinis_port', 'Отвечает за припасы и за собственную рекомендацию, не за набор.'),
    'cord': ('Корд', 'onar_farm', 'Хочет товарищей, на которых можно положиться; отвечает только за свой голос.'),
    'lee': ('Ли', 'onar_farm', 'Сверяет испытание, голоса товарищей и решение Онара по отдельности.'),
})
PROOFS = MappingProxyType({
    'harad': frozenset({'harad_orc_task', 'harad_trial_ok', 'harad_other_masters_ok'}),
    'bosper': frozenset({'bosper_hides_ok', 'bosper_other_masters_ok'}),
    'andre': frozenset({'andre_citizen_seen', 'andre_recommendation_seen', 'andre_thieves_outcome', 'andre_other_guild'}),
    'martin': frozenset({'martin_crates_known', 'martin_crates_resolved'}),
    'cord': frozenset({'cord_training_seen'}),
    'lee': frozenset({'lee_trial_ok', 'lee_votes_ok', 'lee_onar_ok', 'lee_other_guild'}),
})
GENERAL = frozenset(('что мне делать дальше', 'что мне теперь делать', 'можно у вас остаться', 'чем ты можешь помочь'))
ALTERNATE = frozenset(('есть другой путь', 'можно иначе', 'что если я откажусь', 'что делать если я не хочу'))
FLAGS = dict(game_actions=False, native_verified=False, quest_progress_changed=False, proof_kind='fixture_observation_only')

def route(actor, p, alternate):
    if actor == 'harad':
        if 'harad_trial_ok' in p:
            if 'harad_other_masters_ok' in p:
                return 'discuss_apprenticeship', 'Свою пробу ты выдержал, и мастера не возражают. Хочешь в мою кузню — продолжим разговор.'
            return 'ask_masters', 'Меня ты убедил. Но сначала узнай, кто из остальных мастеров ещё не дал согласия.'
        if alternate and 'harad_orc_task' in p:
            return 'ask_hakon', 'Орк тебе не по силам? Можно поговорить о деле торговца Хакона. Узнай у него, что случилось.'
        return 'ask_harad_trial', 'Сначала обсудим, чем ты можешь доказать, что на тебя можно положиться. В ученики просто так не возьму.'
    if actor == 'bosper':
        if 'bosper_hides_ok' in p:
            if 'bosper_other_masters_ok' in p:
                return 'choose_workshop', 'Шкуры я принял, мастера согласны. Можешь обсудить мою мастерскую или выбрать другую.'
            return 'ask_masters_bosper', 'По шкурам всё в порядке. Согласие других мастеров всё равно нужно, хоть ты и хочешь работать у меня.'
        return 'learn_hunting', 'Мне нужны шкуры, а не рассказы о дружбе с ополчением. Если не умеешь снимать их, спроси — объясню.'
    if actor == 'andre':
        if 'andre_other_guild' in p:
            return 'already_committed_city', 'Ты уже служишь другой гильдии. Обычный набор в ополчение для тебя не открыт.'
        if p & {'andre_citizen_seen', 'andre_recommendation_seen', 'andre_thieves_outcome'}:
            return 'discuss_militia', 'Основание для разговора о приёме есть. Обсудим сам приём отдельно.'
        if alternate:
            return 'ask_city_exception', 'Без гражданства спроси о рекомендации Мартина. Есть и отдельное дело о гильдии воров; одно обещание его не закрывает.'
        return 'ask_citizenship', 'Для обычного приёма нужно гражданство. Его можно получить через ученичество у городских мастеров.'
    if actor == 'martin':
        if 'martin_crates_resolved' in p:
            return 'ask_martin_letter', 'С моими припасами дело улажено. Спроси о моей рекомендации и потом показывай её Андре.'
        if 'martin_crates_known' in p:
            return 'inspect_crate_job', 'Сначала разберись с моими припасами. Просто пересказать подозрение недостаточно.'
        return 'ask_martin_terms', 'Поручиться за незнакомого не могу. Спроси, есть ли для тебя дело у меня на складе.'
    if actor == 'cord':
        if 'cord_training_seen' in p:
            return 'cord_one_vote', 'Навык я видел. Теперь можно поговорить о моём голосе. Это не решение Ли и не голоса остальных.'
        return 'learn_weapon', 'Пока я не вижу, что ты владеешь оружием. Потренируйся и возвращайся. Чужой голос я не заменю.'
    if 'lee_other_guild' in p:
        return 'already_committed_farm', 'Ты уже в другой гильдии. Не обещаю тебе место у нас вопреки этому.'
    if 'lee_trial_ok' not in p:
        return 'ask_torlof_trial', 'Сначала поговори с Торлофом об испытании. Один знакомый здесь тебя не примет.'
    if 'lee_votes_ok' not in p:
        return 'check_votes', 'Испытание пройдено, но ещё нужны голоса. Торлоф знает, кто на чьей стороне.'
    if 'lee_onar_ok' not in p:
        return 'ask_onar', 'Испытание и голоса есть. Теперь поговори с Онаром: его согласие и условия найма — отдельное дело.'
    return 'discuss_mercenaries', 'Испытание, голоса и согласие Онара подтверждены. Теперь можно отдельно договориться о приёме.'

@dataclass(frozen=True)
class Snapshot:
    scope: Scope
    zone: str
    witness: frozenset

class CityBench:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer, self._active = observer, None
        self._epoch = self._world = self._serial = 0

    def load(self, epoch, *, authority):
        if authority is not self._observer or type(epoch) is not int or epoch <= self._epoch:
            return False
        self._epoch, self._world, self._serial, self._active = epoch, 0, 0, None
        return True

    def observe(self, scope, zone, chapter, witness, *, authority):
        if authority is not self._observer:
            return None
        card = ROLES.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (card and card[1] == zone and type(chapter) is int and chapter == 1
                and scope.branch_epoch == self._epoch and scope.world_epoch >= self._world
                and scope.scene > self._serial and type(witness) is frozenset and witness <= PROOFS[scope.actor]):
            self._active = None
            return None
        self._world, self._serial = scope.world_epoch, scope.scene
        self._active = Snapshot(scope, zone, witness)
        return self._active

    def ask(self, snapshot, question):
        if snapshot is None or snapshot is not self._active:
            return dict(FLAGS, response='unobserved', text='Не подтверждено, с кем ты говоришь.', facts=[])
        if (type(question) is str and len(question) <= 160
                and not any(unicodedata.category(c).startswith('C') for c in question)):
            q = ' '.join(unicodedata.normalize('NFC', question).casefold().replace('ё','е').split()).removesuffix('?').removesuffix('.')
        else:
            q = ''
        scope = snapshot.scope
        role, _, motive = ROLES[scope.actor]
        if q in GENERAL or q in ALTERNATE:
            step, line = route(scope.actor, snapshot.witness, q in ALTERNATE)
        else:
            step, line = 'clarify', 'Уточни, что хочешь узнать. Рассказ о прошлом не считаю доказательством.'
        facts = context_slice(scope, scope, ('speech',), (
            Fact(scope, 'local.role', Group.PERSONA, motive),
            Fact(scope, 'local.reply', Group.LOCAL, line),
        )).model_payload()
        return dict(FLAGS, response=step, text=line, actor=role, zone=snapshot.zone, facts=facts)

# Deliberately alternatives, not an automatically completed progression.
# An independent synthetic observation is injected for each selected scene.
SAMPLES = (
    ('harad', ('harad_orc_task',), 'Есть другой путь?'),
    ('harad', ('harad_trial_ok',), 'Что мне делать дальше?'),
    ('bosper', (), 'Можно иначе?'),
    ('bosper', ('bosper_hides_ok', 'bosper_other_masters_ok'), 'Что мне делать дальше?'),
    ('andre', (), 'Что мне делать дальше?'),
    ('andre', (), 'Есть другой путь?'),
    ('martin', (), 'Что мне делать дальше?'),
    ('martin', ('martin_crates_known',), 'Что мне делать дальше?'),
    ('martin', ('martin_crates_resolved',), 'Что мне делать дальше?'),
    ('andre', ('andre_recommendation_seen',), 'Что мне делать дальше?'),
    ('cord', (), 'Можно иначе?'),
    ('cord', ('cord_training_seen',), 'Что мне делать дальше?'),
    ('lee', (), 'Что мне делать дальше?'),
    ('lee', ('lee_trial_ok',), 'Что мне делать дальше?'),
    ('lee', ('lee_trial_ok', 'lee_votes_ok'), 'Что мне делать дальше?'),
    ('lee', ('lee_other_guild',), 'Что мне делать дальше?'),
)

def walkthrough(question=None):
    authority = object()
    bench = CityBench(authority)
    bench.load(1, authority=authority)
    rows = []
    for i, (actor, witness, sample) in enumerate(SAMPLES, 1):
        turn = bench.observe(Scope(1, 1, i, actor), ROLES[actor][1], 1, frozenset(witness), authority=authority)
        rows.append(bench.ask(turn, sample if question is None else question))
    return rows

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--question', default=None)
    print(json.dumps(walkthrough(parser.parse_args().question), ensure_ascii=False))
