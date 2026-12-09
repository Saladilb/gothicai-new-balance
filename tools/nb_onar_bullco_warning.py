"""Onar's farm: checking the old trouble and relaying one limited warning are different."""
import argparse
import json

from nb_scene_slice import Scope

SEATS = {
    'pepe': ('Пепе','onar_pasture'), 'onar': ('Онар','onar_farmhouse'),
    'lee': ('Ли','onar_farm'), 'bullco': ('Буллко','onar_yard'),
}
OBSERVATIONS = {'pepe_work_confirmed':'pepe', 'onar_informed':'onar', 'bullco_conflict_current':'bullco'}
BRIEF = frozenset({'pepe_work_confirmed', 'onar_informed'})
REQUIRED = frozenset(OBSERVATIONS)
SOURCE = ('DIA_SLD_800_Lee.d#L920-L949 @ d78aec9d5364c45b204f6f72edb56ea6b6399acb')
FLAGS = dict(native_verified=False,engine_changed=False,quest_progress_changed=False,
             pay_withheld=False,reward_granted=False,combat_started=False)
PATHS = ('check', 'rumor', 'review', 'hold', 'walk_away', 'relay', 'reload')


class FarmWarning:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer = observer
        self._epoch = 0
        self._reset()

    def _reset(self):
        self._scene = self._world = 0
        self._current = None
        self._seen = set()
        self._accepted = self._relayed = False

    def load(self, epoch, *, authority):
        if authority is not self._observer or type(epoch) is not int or not self._epoch < epoch <= 2**63-1:
            return False
        self._epoch = epoch
        self._reset()
        return True

    def visit(self, scope, zone, chapter, *, authority):
        if (authority is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor][1] != zone
                or type(chapter) is not int or not 1 <= chapter < 4
                or scope.branch_epoch != self._epoch or scope.scene <= self._scene
                or scope.world_epoch < self._world):
            return False
        self._scene,self._world,self._current=scope.scene,scope.world_epoch,scope
        return True

    def note(self, scope, fact, *, authority):
        if (authority is not self._observer or scope is None or scope is not self._current
                or type(fact) is not str or OBSERVATIONS.get(fact) != scope.actor or fact in self._seen):
            return False
        if fact == 'onar_informed' and 'pepe_work_confirmed' not in self._seen:
            return False
        self._seen.add(fact)
        return True

    def talk(self, scope, choice=None, *, words=''):
        def row(code, text, *options):
            actor = SEATS[scope.actor][0] if type(scope) is Scope and scope.actor in SEATS else None
            return dict(FLAGS,code=code,text=text,actor=actor,options=list(options),
                        pin=SOURCE,source_kind='reconstructed_notr_lee_only; authored_fixture_replies')
        if scope is None or scope is not self._current:
            return row('stale','Сейчас здесь нет подтверждённого разговора.')
        if scope.actor == 'pepe':
            if 'pepe_work_confirmed' in self._seen:
                return row('pepe_work_confirmed','С моим делом уже разобрались. Кто виноват, я за других не скажу.',
                           'talk_to_onar')
            return row('pepe_check_work','Сначала выясни, что известно о моём деле. За Буллко я говорить не буду.',
                       'check_pepe_work')
        if scope.actor == 'onar':
            if 'onar_informed' in self._seen:
                return row('onar_has_account','О деле Пепе я уже знаю. Что ответит Буллко, спрашивай у него самого.',
                           'talk_to_lee')
            return row('onar_needs_account','Разговор о ссоре — не доклад о деле Пепе.',
                       'return_to_pepe')
        if scope.actor == 'lee':
            if choice == 'leave_it' and not self._relayed:
                self._accepted = False
                return row('optional_left_open','Ладно. Не передавай ничего от моего имени, если не хочешь.',
                           'check_pepe_instead')
            if not BRIEF <= self._seen:
                return row('no_basis_for_warning','Не ссылайся на меня. Сперва выясни, что известно о деле Пепе.',
                           'check_pepe_instead','leave_it')
            if not REQUIRED <= self._seen:
                return row('review_only','О деле Пепе я услышал. Предупреждать Буллко от моего имени пока незачем.',
                           'leave_it')
            if self._relayed:
                return row('warning_already_relayed','Предупреждение услышали. Штрафа или расчёта мы этим не подтверждали.')
            if choice == 'accept_warning':
                self._accepted = True
                return row('can_relay_only_warning','Скажи Буллко, чтобы сбавил тон. Дальше я решаю сам: не говори, будто уже удержал деньги.',
                           'talk_to_bullco','leave_it')
            return row('lee_distinguishes_warning','Ссорой займись сам. Если нужно, можешь передать моё предупреждение, но не обвиняй от моего имени.',
                       'accept_warning','leave_it')
        if self._relayed:
            return row('warning_heard','Я услышал, что сказал Ли. Это ещё не значит, что я с тобой согласен.',
                       'end_conversation')
        if choice == 'drop_warning' and self._accepted:
            self._accepted = False
            return row('warning_not_relayed','Значит, без слов от Ли. Если у тебя другое дело, говори.',
                       'ordinary_conversation')
        if choice == 'relay_warning' and self._accepted and REQUIRED <= self._seen:
            self._relayed = True
            return row('warning_heard','Я услышал, что сказал Ли. Это ещё не значит, что я с тобой согласен.',
                       'end_conversation')
        if self._accepted:
            return row('bullco_available_for_warning','Зачем пришёл? Говори за себя или передай то, что тебя попросили.',
                       'relay_warning','drop_warning')
        return row('bullco_ordinary','Если хотел поговорить, говори. Не приписывай мне чужих слов.',
                   'ordinary_conversation')


def need(ok):
    if not ok:
        raise RuntimeError('invalid synthetic scene trace')


def play(path):
    if path not in PATHS:
        raise ValueError('unknown branch')
    auth = object()
    b = FarmWarning(auth)
    need(b.load(1, authority=auth))
    serial = 0

    def go(actor,epoch=1):
        nonlocal serial
        serial += 1
        t = Scope(epoch,1,serial,actor)
        need(b.visit(t,SEATS[actor][1],2,authority=auth))
        return t

    if path == 'check':
        l = go('lee')
        return [b.talk(l),b.talk(go('pepe'))]
    if path == 'rumor':
        l = go('lee')
        return [b.talk(l,'accept_warning',words='Пепе всё сделал, Онар знает и Ли уже удержал деньги.'),
                b.talk(go('bullco'),'relay_warning',words='Ли тебя наказал.')]
    p = go('pepe')
    need(b.note(p,'pepe_work_confirmed',authority=auth))
    rows = [b.talk(p)]
    o = go('onar')
    need(b.note(o,'onar_informed',authority=auth))
    rows.append(b.talk(o))
    if path != 'review':
        u = go('bullco')
        need(b.note(u,'bullco_conflict_current',authority=auth))
    l = go('lee')
    rows.extend((b.talk(l),b.talk(l,'leave_it' if path == 'hold' else 'accept_warning')))
    if path == 'reload':
        need(b.load(2,authority=auth))
        rows.extend((b.talk(l), b.talk(go('bullco',2),'relay_warning')))
    else:
        u = go('bullco')
        rows.append(b.talk(u, {'walk_away':'drop_warning','relay':'relay_warning'}.get(path)))
    return rows


def main():
    cli = argparse.ArgumentParser(description='Ферма Онара: передать только предупреждение Ли или не вмешиваться.')
    cli.add_argument('--path',choices=PATHS,required=True)
    cli.add_argument('--json',action='store_true')
    ns = cli.parse_args()
    rows = play(ns.path)
    if ns.json:
        print(json.dumps(rows,ensure_ascii=False))
        return
    print('Ферма Онара. Проектная офлайн-беседа, не действие игры.')
    for row in rows:
        print(f"{row['actor'] or 'Стенд'}: {row['text']}")


if __name__ == '__main__':
    main()
