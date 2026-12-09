"""Chapter 6 offline Pedro choice, scoped arrival and narrow Girion witness."""
import argparse
import json

from nb_scene_slice import Scope

SEATS = {'pedro_cell':'irdorath_cell', 'pedro_ship':'irdorath_ship', 'girion':'irdorath_ship'}
TOPICS = {
    'ask_interrogation': ('firsthand_interrogation', 'Меня допрашивали о паладинах в Хоринисе. Я послушник, много ли я мог им сказать?'),
    'ask_coast': ('coast_inference', 'Я видел, как к берегу несли большие яйца. Что они задумали, из камеры я понять не мог.'),
    'ask_hall': ('firsthand_hall_partial', 'В зале, куда меня водили на допрос, я видел потайной ход. Порядок я точно не помню и не знаю, куда он ведёт.'),
}
FLAGS = {'native_verified':False, 'engine_changed':False, 'grants_access':False}

class Escort:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer = observer
        self._epoch = self._serial = self._world = 0
        self._turn = None
        self._phase = 'initial'
        self._near_ship = self._girion_saw = False

    def load(self, epoch, *, observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch < epoch <= 2**63-1:
            return False
        self._epoch, self._serial, self._world, self._turn = epoch, 0, 0, None
        self._phase, self._near_ship, self._girion_saw = 'initial', False, False
        return True

    def observe(self, scope, zone, chapter, *, observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or SEATS.get(scope.actor) != zone or scope.actor not in SEATS or type(chapter) is not int
                or chapter != 6 or scope.branch_epoch != self._epoch
                or scope.scene <= self._serial or scope.world_epoch < self._world):
            return False
        self._turn, self._serial, self._world = scope, scope.scene, scope.world_epoch
        return True

    def note(self, scope, fact, *, observer):
        if observer is not self._observer or scope is None or scope is not self._turn:
            return False
        if fact == 'pedro_near_ship' and scope.actor == 'pedro_ship' and self._phase == 'offered' and not self._near_ship:
            self._near_ship = True
            return True
        if fact == 'girion_saw_pedro' and scope.actor == 'girion' and self._near_ship and not self._girion_saw:
            self._girion_saw = True
            return True
        return False

    def say(self, scope, option=None, *, player_words=''):
        # Only exact menu selections change this dialogue; prose never records events.
        def row(code, line, *options):
            return dict(FLAGS, code=code, text=line, options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас этой беседы нет.')
        npc = scope.actor
        if npc == 'pedro_cell':
            if self._near_ship:
                return row('subject_moved','Разговор у камеры уже закончился.')
            if option == 'ask_terms' and self._phase in ('initial','terms','held'):
                self._phase = 'terms'
                return row('terms','Расскажу, что видел. Только не оставляй меня на этом острове.', 'offer_escort','leave_for_now')
            if option == 'leave_for_now' and self._phase in ('initial','terms','offered'):
                self._phase = 'held'
                return row('held','Хочешь подумать — подумай. Я никуда не делся.', 'ask_terms')
            if option == 'offer_escort' and self._phase == 'terms':
                self._phase = 'offered'
                return row('escort_discussed','До корабля ещё надо добраться. Тогда и поговорим.', 'leave_for_now')
            if self._phase == 'offered':
                return row('not_at_ship','Мы пока у камеры, не у корабля.', 'leave_for_now')
            if self._phase == 'terms':
                return row('consider_terms','Ты выводишь меня отсюда или оставишь пока здесь?', 'offer_escort','leave_for_now')
            return row('first_meeting','Выслушай меня, прежде чем решишь, что делать.', 'ask_terms','leave_for_now')
        if npc == 'pedro_ship':
            if not self._near_ship:
                return row('no_local_presence','Педро здесь ещё не наблюдали.', 'check_local_presence')
            if self._phase == 'closed':
                return row('heard_enough','Дальше расспрашивать пока не будем.', 'ordinary_ship_chat')
            if option == 'heard_enough':
                self._phase = 'closed'
                return row('end_interview','Понял. Больше не задерживаю.', 'ordinary_ship_chat')
            if type(option) is str and option in TOPICS:
                code,line = TOPICS[option]
                return row(code,line,*TOPICS,'heard_enough')
            return row('ask_pedro','Я у корабля. Что из увиденного тебе рассказать?',*TOPICS,'heard_enough')
        if not self._girion_saw:
            return row('girion_unseen','Я слежу за кораблём, а не за тем, что у вас случилось на острове. За Педро не ручаюсь.', 'check_locally')
        if option == 'ask_where_seen':
            return row('sighting_only','Видел Педро здесь, у корабля. Кто его сюда привёл и что он рассказывал, я не знаю.', 'ask_pedro_directly')
        return row('girion_saw','Да, Педро я здесь видел. О том, что он знает, спрашивай его самого.', 'ask_where_seen','ask_pedro_directly')


def must(ok):
    if not ok:
        raise RuntimeError('invalid synthetic scene trace')


PATHS = ('defer','offer_only','withdraw','hall','coast','interrogation','enough','reload')
MENU = {'hall':'ask_hall','coast':'ask_coast','interrogation':'ask_interrogation','enough':'heard_enough'}

def demo(path):
    auth=object(); b=Escort(auth)
    must(b.load(1,observer=auth))
    def go(actor,serial):
        sc=Scope(1,serial,serial,actor)
        must(b.observe(sc,SEATS[actor],6,observer=auth))
        return sc
    c=go('pedro_cell',1)
    events=[b.say(c,'ask_terms')]
    events.append(b.say(c,'leave_for_now' if path=='defer' else 'offer_escort'))
    if path=='withdraw':
        events.append(b.say(c,'leave_for_now'))
    p=go('pedro_ship',2)
    if path in MENU or path=='reload':
        must(b.note(p,'pedro_near_ship',observer=auth))
    events.append(b.say(p,player_words='Мы уже у корабля.'))
    if path in MENU or path=='reload':
        events.append(b.say(p,MENU.get(path,'ask_hall')))
    if path=='enough':
        events.append(b.say(p,'ask_hall'))
    g=go('girion',3)
    events.append(b.say(g))
    if path in MENU or path=='reload':
        must(b.note(g,'girion_saw_pedro',observer=auth))
        events.append(b.say(g,'ask_where_seen'))
    if path=='reload':
        must(b.load(2,observer=auth))
        events.append(b.say(g))
        new=Scope(2,1,1,'girion')
        must(b.observe(new,SEATS['girion'],6,observer=auth))
        events.append(b.say(new))
    return events


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
