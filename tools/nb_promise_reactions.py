"""One witnessed promise per NPC, without a new quest, timer, or reputation."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Fact, Group, Scope, context_slice

# Authored responses to reference situations, not original speech or NB behavior.
ROLES = MappingProxyType({
    'nefarius': (2, 'addon_ruins', 'Нефариус', 'фрагменты', (
        'Понял. Не буду ждать, что ты принесёшь фрагменты.',
        'Договорились. О ритуале поговорим, когда будут фрагменты.',
        'Передача фрагментов подтверждена. Теперь обсуждаем, что ещё осталось для ритуала.',
        'Фрагменты не дошли. Сначала выясним, где они, а не будем считать сбор законченным.')),
    'jack': (5, 'khorinis_lighthouse', 'Джек', 'сменщик маяка', (
        'Не берёшься найти сменщика? Тогда не рассчитывай на меня как на капитана. Поговори с другим.',
        'Хорошо. Пока Брайан сам не согласится, я останусь на маяке.',
        'Брайан подтвердил, что сменит меня. Теперь можем снова поговорить о море.',
        'Брайан подтвердил, что сменить меня не сможет. Я остаюсь на маяке; ищи другой вариант.')),
    'pedro_irdorath': (6, 'irdorath', 'Педро', 'сопровождение к кораблю', (
        'Если не берёшься вывести меня к кораблю, о ходе пока говорить не буду.',
        'Хорошо. У корабля расскажу, что видел, а здесь говорить не стану.',
        'Мы у корабля. В зале шаман трогал настенные факелы. Порядок я точно не помню.',
        'Ты вернулся, но до корабля я так и не добрался. Сперва вернёмся к разговору о сопровождении.')),
})
STATES = ('declined', 'pending', 'kept', 'broken')
OUTCOMES = MappingProxyType({
    'nefarius': ('parts_received', 'parts_return_failed'),
    'jack': ('brian_confirmed', 'brian_declined'),
    'pedro_irdorath': ('pedro_arrived_at_ship', 'pedro_confirmed_failed_escort'),
})
META = dict(game_actions=False, native_verified=False, quest_progress_changed=False)

class PromiseBench:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._authority = observer
        self._scene = None
        self._epoch = self._world = self._serial = 0
        self._states = {}

    def load(self, epoch, *, authority):
        if authority is not self._authority or type(epoch) is not int or not self._epoch < epoch <= 2**63-1:
            return False
        self._epoch, self._world, self._serial, self._scene = epoch, 0, 0, None
        self._states.clear()
        return True

    def observe(self, scope, zone, chapter, *, authority):
        if authority is not self._authority:
            return None
        role = ROLES.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (role and type(chapter) is int and (chapter, zone) == role[:2]
                and scope.branch_epoch == self._epoch and scope.world_epoch >= self._world
                and scope.scene > self._serial):
            self._scene = None
            return None
        self._world, self._serial, self._scene = scope.world_epoch, scope.scene, scope
        return scope

    def choice(self, scene, willing, *, authority):
        """Fixture of an explicit player choice acknowledged in the current conversation."""
        if (authority is not self._authority or scene is None or scene is not self._scene
                or type(willing) is not bool or scene.actor in self._states):
            return False
        self._states[scene.actor] = ('pending' if willing else 'declined', scene.scene)
        return True

    def record(self, scene, evidence, *, authority):
        """Only observed world outcome changes status; a missing outcome is not failure."""
        if authority is not self._authority or scene is None or scene is not self._scene:
            return False
        actor = scene.actor
        state, original = self._states.get(actor, ('none', 0))
        if state != 'pending' or scene.scene <= original or evidence not in OUTCOMES[actor]:
            return False
        self._states[actor] = ('kept' if evidence == OUTCOMES[actor][0] else 'broken', original)
        return True

    def ask(self, scene, text='Что с обещанием?'):
        if scene is None or scene is not self._scene:
            return dict(META, state='stale', facts=[])
        chapter, zone, name, topic, replies = ROLES[scene.actor]
        state, _ = self._states.get(scene.actor, ('none', 0))
        if type(text) is not str or text not in ('Что с обещанием?', 'О чём мы договорились?'):
            reply = 'Твои слова сами по себе ничего не подтверждают. Давай разберёмся, что мы видели.'
        elif state in STATES:
            reply = replies[STATES.index(state)]
        else:
            reply = 'Здесь мы пока ни о чём не договаривались.'
        facts = context_slice(scene, scene, ('speech',), (
            Fact(scene, 'local.promise', Group.LOCAL, reply),
        )).model_payload()
        return dict(META, state=state, actor=name, chapter=chapter, zone=zone, topic=topic,
                    save_epoch=scene.branch_epoch, text=reply, facts=facts,
                    proof_kind='fixture_observation_only')

def walkthrough():
    rows = []
    for actor, (chapter, zone, _, _, _) in ROLES.items():
        for state in STATES:
            auth = object()
            b = PromiseBench(auth)
            b.load(1, authority=auth)
            opening = b.observe(Scope(1,1,1,actor),zone,chapter,authority=auth)
            b.choice(opening, state != 'declined', authority=auth)
            revisit = b.observe(Scope(1,2,2,actor),zone,chapter,authority=auth)
            if state in ('kept','broken'):
                assert b.record(revisit,OUTCOMES[actor][state=='broken'],authority=auth)
            reply = b.ask(revisit)
            assert reply['state'] == state
            rows.append(reply)
    return rows

if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(walkthrough(),ensure_ascii=False))
