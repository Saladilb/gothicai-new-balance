"""Pirate camp alternative: refusal, hearsay, observed ledger and optional disclosure."""
import argparse
import json

from nb_scene_slice import Scope

SEATS={'francis':'greg_hut_outside','samuel':'pirate_camp','cache':'canyon_abandoned_mine'}
PATHS=('leave','rumor','empty','keep','show','self_found','reload')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,transfers_item=False)

class CacheCase:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=self._serial=self._world=0
        self._turn=None
        self._hint=self._inspected=self._shown=self._closed=False

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch,self._serial,self._world,self._turn=epoch,0,0,None
        self._hint=self._inspected=self._shown=self._closed=False
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor]!=place or type(chapter) is not int
                or chapter!=2 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._serial,self._world=scope,scope.scene,scope.world_epoch
        self._shown=self._closed=False
        return True

    def observe_ledger(self,scope,*,observer):
        if (observer is not self._observer or scope is None or scope is not self._turn
                or self._closed or scope.actor!='cache' or self._inspected):
            return False
        self._inspected=True
        return True

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,actor=scope.actor if type(scope) is Scope else None,
                        code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        if self._closed:
            return row('closed','Этот разговор уже закончен. Для нового разговора подойди снова.')
        if scope.actor=='samuel':
            if choice in ('drop_topic','leave'):
                self._closed=True
                return row('left_samuel','Раз не хочешь об этом, не будем.', 'leave')
            if choice=='ask_for_lead':
                self._hint=True
                return row('heard_in_sleep','На карауле Фрэнсис бормотал про заброшенную шахту в каньоне. Что он там прятал, я не знаю.',
                           'inspect_canyon_if_you_choose','drop_topic')
            return row('samuel_choice','Фрэнсис теперь изображает капитана. Если хочешь — расскажу, что мне довелось услышать.',
                       'ask_for_lead','drop_topic')
        if scope.actor=='cache':
            if self._inspected:
                return row('ledger_examined','В тайнике осмотрена расчётная книга. Чьи записи и что они означают, ещё не выяснено.',
                           'ask_francis_about_ledger','keep_private')
            if self._hint:
                return row('no_ledger_observed','Зацепка Самуэля довела до каньона, но книгу пока никто не осмотрел.',
                           'inspect_if_present','return_without_evidence')
            return row('canyon_open','Можно осмотреть это место. Подтверждённой находки пока нет.',
                       'inspect_if_present','leave')
        if choice in ('leave','leave_without_agreement'):
            self._shown=False
            self._closed=True
            return row('left_without_agreement','На этом всё. Хижину я по-прежнему не открою.', 'leave')
        if self._shown:
            if choice=='ask_about_entries':
                return row('entries_disputed','Книга передо мной. Но с чего ты взял, что записи мои? Спрашивай про строки, а не обвиняй на весь лагерь.',
                           'leave_without_agreement')
            return row('ledger_in_view','Книгу я вижу. Какую запись ты хочешь обсудить?', 'ask_about_entries','leave_without_agreement')
        if choice=='show_ledger' and self._inspected:
            self._shown=True
            return row('ledger_in_view','Книгу я вижу. Какую запись ты хочешь обсудить?', 'ask_about_entries','leave_without_agreement')
        if choice=='keep_private' and self._inspected:
            return row('withheld','Других дел нет? Тогда на этом и закончим.', 'leave_without_agreement')
        if self._inspected:
            return row('can_show','Хижину я не открою. Если у тебя ко мне другое дело, говори.', 'show_ledger','keep_private')
        if self._hint and choice=='repeat_hint':
            return row('rumor_is_not_evidence','Мало ли что вам у костра привиделось. Хижину я не открою.', 'inspect_canyon_if_you_choose','leave')
        choices = ('repeat_hint','leave') if self._hint else ('ask_samuel','leave')
        return row('refused','Грега нет. За его хижиной слежу я. Ничего тебе не открою.', *choices)

    def wire_view(self, scope, topic=None):
        """NPC-safe view. This is read-only and never executes menu actions."""
        if scope is None or scope is not self._turn or self._closed:
            return None
        if scope.actor == 'samuel' and topic == 'ask_what_was_heard':
            return dict(code='samuel_repeats_hint',
                        text='На карауле Фрэнсис бормотал про заброшенную шахту в каньоне. Это всё, что я знаю.',
                        options=('leave',))
        if scope.actor == 'samuel' and topic is None:
            return dict(code='samuel_hearsay',text='На карауле я кое-что услышал. Что было в тайнике, не знаю.',
                        options=('ask_what_was_heard','leave'))
        if scope.actor != 'francis':
            return None
        if not self._shown:
            if topic is not None:
                return None
            # Deliberately independent of the player's private notebook and rumor.
            return dict(code='francis_refusal',text='За хижиной слежу я. Ничего тебе не открою.',
                        options=('leave',))
        if topic is None or topic == 'ask_about_entries':
            return self.talk(scope, topic)
        return None


def must(ok):
    if not ok:
        raise RuntimeError('invalid synthetic scene trace')


def demo(path):
    auth=object(); b=CacheCase(auth); must(b.load(1,observer=auth))
    def go(actor,serial):
        sc=Scope(1,serial,serial,actor)
        must(b.observe(sc,SEATS[actor],2,observer=auth))
        return sc
    rows=[b.talk(go('francis',1))]
    if path=='leave':
        return rows
    if path!='self_found':
        rows.append(b.talk(go('samuel',2),'ask_for_lead'))
    if path=='rumor':
        rows.append(b.talk(go('francis',3),'repeat_hint',player_words='Самуэль всё знает.'))
        return rows
    c=go('cache',3)
    if path!='empty':
        must(b.observe_ledger(c,observer=auth))
    rows.append(b.talk(c))
    f=go('francis',4)
    if path=='empty':
        rows.append(b.talk(f,'show_ledger'))
    elif path=='keep':
        rows.append(b.talk(f,'keep_private'))
    else:
        rows.extend((b.talk(f,'show_ledger'),b.talk(f,'ask_about_entries')))
    if path=='reload':
        must(b.load(2,observer=auth))
        rows.append(b.talk(f))
        new=Scope(2,1,1,'francis')
        must(b.observe(new,SEATS['francis'],2,observer=auth))
        rows.append(b.talk(new,'show_ledger'))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
