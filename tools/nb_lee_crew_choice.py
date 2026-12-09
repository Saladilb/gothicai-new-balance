"""Chapter 5: Lee as a prospective crew member, not the captain or departure."""
import argparse
import json

from nb_scene_slice import Scope

ZONE='onar_farm'
PATHS=('unbriefed','full_plan','full_recheck','space_open','defer','withdraw','confirmed_ready','reload')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,
           crew_changed=False,ship_moved=False,reward_granted=False)

class LeeCrewConversation:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=0
        self._reset()

    def _reset(self):
        self._serial=self._world=0
        self._turn=self._pending=None
        self._slot=None
        self._known=set()
        self._agreed=self._ready=False

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch=epoch
        self._reset()
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor!='lee' or place!=ZONE or type(chapter) is not int
                or chapter!=5 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._world,self._serial=scope,scope.world_epoch,scope.scene
        self._slot=self._pending=None
        return True

    def note(self,scope,event,*,observer):
        if observer is not self._observer or scope is None or scope is not self._turn or type(event) is not str:
            return False
        if event in ('route_known','plans_discussed') and event not in self._known:
            self._known.add(event)
            return True
        if event in ('full','space') and self._qualified() and self._slot!=event and not self._ready:
            self._slot=event
            if event=='full':
                self._pending=None
            return True
        if event=='agreement_observed' and self._pending is scope and self._slot=='space' and not self._agreed:
            self._agreed=True
            self._pending=None
            return True
        if event=='crew_plan_ready' and self._agreed and not self._ready:
            self._ready=True
            return True
        return False

    def _qualified(self):
        return {'route_known','plans_discussed'} <= self._known

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        if not self._qualified():
            return row('needs_ship_and_route_context','Что мы вообще планируем? Не стану соглашаться, пока разговор о пути и корабле не ясен.',
                       'check_plan')
        if choice=='discuss_expectations':
            return row('lee_personal_goal','Хочу попасть на материк по своим делам. В дороге могу поделиться опытом.',
                       'end_conversation' if self._ready else 'recheck_room')
        if self._ready:
            return row('ready_not_departed','План уже приняли. Менять согласие сейчас я не берусь. Это не значит, что мы вышли в море.',
                       'discuss_expectations')
        if choice=='defer' and not self._agreed and self._slot=='space':
            self._pending=None
            self._slot=None
            return row('decided_to_wait','Дай знать, если понадоблюсь. Место за мной не считай.',
                       'recheck_room','review_current_plan')
        if choice=='withdraw' and (self._agreed or self._pending is scope):
            self._pending=None
            self._agreed=False
            self._slot=None
            return row('withdrawn_before_ready','Как знаешь. Если передумаешь, снова проверь, есть ли место.',
                       'recheck_room','review_current_plan')
        if self._agreed:
            if choice=='ask_meeting_plan':
                return row('agree_meeting_only','Договорились встретиться у корабля. Ты ещё не видел меня там.',
                           'withdraw')
            return row('agreement_only','Я согласился идти с тобой. У корабля меня надо увидеть отдельно.',
                       'ask_meeting_plan','withdraw')
        if choice=='review_current_plan':
            return row('trust_existing_team','Решай сам. Я бы смотрел сперва на тех, кому ты доверяешь, а не вытеснял кого-то ради меня.',
                       'recheck_room')
        if choice=='recheck_room':
            self._slot=self._pending=None
            return row('await_crew_capacity','Проверь, есть ли место сейчас. Вчерашним раскладом не поручусь.',
                       'review_current_plan')
        if self._slot=='full':
            return row('crew_full','Я бы пошёл, но если все места заняты, никого ради меня не обещай убрать.',
                       'review_current_plan','recheck_room')
        if self._slot is None:
            return row('room_not_observed','Моё желание ни о чём не говорит, если мы даже места не проверили.',
                       'recheck_room','discuss_expectations')
        if choice=='invite':
            self._pending=scope
            return row('invite_pending','Приглашение услышал. Подтверди, что мы договорились, прежде чем считать меня в команде.',
                       'withdraw')
        if self._pending is scope:
            return row('invite_pending','Приглашение ещё не подтверждено.', 'withdraw')
        return row('room_available','Если место действительно есть, можем поговорить о моём участии.',
                   'invite','defer','discuss_expectations')


def must(ok,label):
    if not ok:
        raise RuntimeError(label)


def demo(path):
    obs=object(); b=LeeCrewConversation(obs); must(b.load(1,observer=obs),'start')
    i=0
    def go(epoch=1):
        nonlocal i
        i+=1; s=Scope(epoch,i,i,'lee')
        must(b.observe(s,ZONE,5,observer=obs),'bind Lee')
        return s
    h=go()
    if path=='unbriefed':
        return [b.talk(h,'invite',player_words='Место есть, я всё решил.')]
    for event in ('route_known','plans_discussed','full'):
        must(b.note(h,event,observer=obs),'verified briefing')
    rows=[b.talk(h)]
    if path=='full_plan':
        rows.append(b.talk(h,'review_current_plan'))
        return rows
    if path=='full_recheck':
        rows.append(b.talk(h,'recheck_room'))
        h=go()
        rows.append(b.talk(h,'invite',player_words='Появилось место.'))
        must(b.note(h,'full',observer=obs),'room still lacking')
        rows.append(b.talk(h))
        return rows
    must(b.note(h,'space',observer=obs),'observed opening')
    rows.append(b.talk(h))
    if path=='defer':
        rows.extend((b.talk(h,'defer'),b.talk(h,'invite')))
        return rows
    rows.append(b.talk(h,'invite'))
    if path=='space_open':
        return rows
    must(b.note(h,'agreement_observed',observer=obs),'observed agreement')
    rows.append(b.talk(h,'ask_meeting_plan'))
    if path=='withdraw':
        rows.append(b.talk(h,'withdraw'))
    elif path=='confirmed_ready':
        must(b.note(h,'crew_plan_ready',observer=obs),'readiness note')
        rows.append(b.talk(h,'withdraw'))
        rows.append(b.talk(h,'discuss_expectations'))
    elif path=='reload':
        must(b.load(2,observer=obs),'reload')
        rows.extend((b.talk(h),b.talk(go(2),'invite')))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
