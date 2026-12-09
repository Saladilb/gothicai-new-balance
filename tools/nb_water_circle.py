"""One witnessed handoff among four Water Ring characters, offline only."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Fact, Group, Scope, context_slice

ROLES = MappingProxyType({
    'vatras': ('Ватрас', 'khorinis_temple', 'Отвечает за собственное поручение и письмо.'),
    'lares': ('Ларес', 'khorinis_port', 'Знает дорогу и орнамент, но не решает за магов.'),
    'nefarius': ('Нефариус', 'addon_ruins', 'Отвечает за фрагменты и окончание ритуала.'),
    'saturas': ('Сатурас', 'addon_ruins', 'Сверяет собственные основания перед разговором о кольце и раскопках.'),
})
FLAGS = dict(game_actions=False, native_verified=False, quest_progress_changed=False,
             proof_kind='fixture_observation_only')
HELP = frozenset({'чем ты можешь помочь', 'можешь мне помочь', 'что мне делать дальше'})
FACTS = MappingProxyType({
    'vatras_issued_letter': 'vatras',
    'saturas_saw_letter': 'saturas',
    'nefarius_finished_ritual': 'nefarius',
    'saturas_observed_ritual': 'saturas',
    'lares_ornament_ready': 'lares',
})


class WaterCircle:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._authority = observer
        self._epoch = self._serial = self._world = 0
        self._scene = None
        self._seen = set()

    def load(self, epoch, *, authority):
        if authority is not self._authority or type(epoch) is not int or not self._epoch < epoch <= 2**63 - 1:
            return False
        self._epoch, self._serial, self._world, self._scene = epoch, 0, 0, None
        self._seen.clear()
        return True

    def observe(self, scope, zone, *, authority):
        if authority is not self._authority:
            return None
        if not (type(scope) is Scope and scope.valid() and scope.branch_epoch == self._epoch
                and scope.world_epoch >= self._world and scope.scene > self._serial
                and scope.actor in ROLES and ROLES[scope.actor][1] == zone):
            self._scene = None
            return None
        self._serial, self._world, self._scene = scope.scene, scope.world_epoch, scope
        return scope

    def note(self, scope, fact, *, authority):
        if (authority is not self._authority or scope is None or scope is not self._scene
                or type(fact) is not str or FACTS.get(fact) != scope.actor or fact in self._seen):
            return False
        # The fact is carried, but no character learns it simply by crossing a boundary.
        # The same synthetic save must contain the issuing act and trusted presentation.
        if fact == 'saturas_saw_letter' and 'vatras_issued_letter' not in self._seen:
            return False
        self._seen.add(fact)
        return True

    def ask(self, scope, question):
        if scope is None or scope is not self._scene:
            return dict(FLAGS, text='Сначала нужно подтвердить, с кем ты говоришь.', result='unobserved', facts=[])
        person, zone, motive = ROLES[scope.actor]
        q = (' '.join(question.casefold().replace('ё', 'е').split()).rstrip('?.')
             if type(question) is str and len(question) <= 160 else '')
        code = 'next_step'
        if q not in HELP:
            line, code = 'Скажи, о чём хочешь спросить. Твои слова я не приму за подтверждение.', 'clarify'
        elif scope.actor == 'vatras':
            line = ('Письмо я дал тебе для Сатураса. Покажи его ему лично.' if 'vatras_issued_letter' in self._seen
                    else 'О поручении спроси меня. Пока я не дал письма, не ссылайся на него.')
        elif scope.actor == 'lares':
            line = ('Орнамент готов к передаче. Дальше с ним говори с Сатурасом.' if 'lares_ornament_ready' in self._seen
                    else 'Знаю дорогу к магам Воды. Решать за них я не могу.')
        elif scope.actor == 'nefarius':
            line = ('Ритуал закончился. За самим кольцом обратись к Сатурасу.' if 'nefarius_finished_ritual' in self._seen
                    else 'Сначала нужно разобраться с фрагментами и закончить ритуал.')
        elif 'saturas_saw_letter' in self._seen:
            line = ('Письмо Ватраса я видел, ритуал завершён. Теперь сверим остальные условия.'
                    if 'saturas_observed_ritual' in self._seen
                    else 'Письмо Ватраса я видел. Но завершение ритуала нужно подтвердить отдельно.')
        elif 'saturas_observed_ritual' in self._seen:
            line = 'Ритуал завершён. Но мне нужно увидеть письмо Ватраса, а не услышать пересказ.'
        else:
            line = 'Письма Ватраса я не видел, а о завершении ритуала подтверждения пока нет.'
        facts = context_slice(scope, scope, ('speech',), (
            Fact(scope, f'local.{scope.actor}.role', Group.PERSONA, motive),
            Fact(scope, f'local.{scope.actor}.conversation', Group.LOCAL, line),
        )).model_payload()
        return dict(FLAGS, text=line, result=code, actor=person, zone=zone, facts=facts)


def walkthrough(question='Чем ты можешь помочь?'):
    authority = object()
    bench = WaterCircle(authority)
    bench.load(1, authority=authority)
    steps = (
        ('vatras','before_letter',None),
        ('vatras','issued_in_temple','vatras_issued_letter'),
        ('lares','port_advice',None),
        ('lares','ornament_ready','lares_ornament_ready'),
        ('nefarius','before_ritual',None),
        ('saturas','without_presentation',None),
        ('saturas','presented_before_ritual','saturas_saw_letter'),
        ('nefarius','ritual_finished','nefarius_finished_ritual'),
        ('saturas','native_conditions_still_needed','saturas_observed_ritual'),
    )
    rows = []
    for serial, (actor, stage, proof) in enumerate(steps, 1):
        scene = bench.observe(Scope(1, 1 if serial < 5 else 2, serial, actor),
                              ROLES[actor][1], authority=authority)
        if proof and not bench.note(scene, proof, authority=authority):
            raise RuntimeError('invalid demo sequence')
        rows.append(dict(stage=stage, **bench.ask(scene, question)))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Read-only Water Ring scene, NotR source not live NB')
    parser.add_argument('--question', default='Чем ты можешь помочь?')
    print(json.dumps(walkthrough(parser.parse_args().question), ensure_ascii=False))
