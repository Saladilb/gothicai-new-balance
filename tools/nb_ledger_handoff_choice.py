"""One already-observed ledger, two recipients, separate choice and receipt."""
import argparse
from dataclasses import dataclass, replace
import json

from nb_scene_slice import Scope

SEATS={'thorben':'city_carpenter','hanna':'city_inn'}
ITEM='fixture_lehmar_ledger'
PATHS=('assertion','keep','pending','hanna','thorben','redirect','stale','wrong_receipt')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,
           reward_granted=False,skill_granted=False)

@dataclass(frozen=True)
class Ticket:
    scope:Scope
    recipient:str

@dataclass(frozen=True)
class Receipt:
    ticket:Ticket
    item:str
    prior:str
    next:str
    outgoing:int
    incoming:int


class LedgerHandoff:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=0
        self._reset()

    def _reset(self):
        self._turn=self._pending=None
        self._owner=None
        self._discussed=False
        self._serial=self._world=0

    @property
    def owner(self):
        """Inspection for the fixture driver, never injected into another NPC's reply."""
        return self._owner

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch=epoch
        self._reset()
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor]!=place or type(chapter) is not int
                or chapter!=1 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._serial,self._world=scope,scope.scene,scope.world_epoch
        self._pending=None
        self._discussed=False
        return True

    def observe_existing_book(self,scope,item,*,observer):
        if (observer is not self._observer or scope is None or scope is not self._turn
                or type(item) is not str or item!=ITEM or self._owner is not None):
            return False
        self._owner='hero'
        return True

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,actor=scope.actor if type(scope) is Scope else None,
                        code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        npc=scope.actor
        if self._owner==npc:
            if npc=='hanna':
                return (row('hanna_why','Мне спокойнее, когда книга у меня. Остальное не для всего зала.', 'leave')
                        if choice=='ask_why_keep_it' else
                        row('hanna_received','Книга у меня. Если хочешь, спроси, почему мне важно её оставить.', 'ask_why_keep_it','leave'))
            return (row('thorben_gratitude','Там моё имя. За то, что ты её отдал, могу только поблагодарить.', 'leave')
                    if choice=='ask_why_it_matters' else
                    row('thorben_received','Теперь книга у меня. Как это касается меня, могу объяснить отдельно.', 'ask_why_it_matters','leave'))
        if self._owner!='hero':
            return row('no_custody','Ты мне ничего не передал, и книги у тебя я не вижу.', 'ordinary_talk')
        if choice=='keep':
            self._pending=None
            self._discussed=False
            return row('kept','Ладно. Пока оставь её у себя.', 'ordinary_talk','ask_other_recipient')
        if choice=='show':
            self._discussed=True
        if self._pending is not None:
            return row('pending','Хочешь отдать книгу. Но пока она не у меня.', 'keep')
        if self._discussed:
            if npc=='hanna':
                return row('hanna_show_only','Это книга Лемара. Я бы оставила её у себя, но пока ты её только показал.', 'select_transfer','keep')
            return row('thorben_interested','В книге записан мой долг. Если отдашь её, это важно для меня.', 'select_transfer','keep')
        return row('can_show','Если хочешь поговорить о книге, сначала покажи её.', 'show','keep')

    def select(self,scope):
        """Player decision. Cannot move the item; requires this conversation's show."""
        if (scope is None or scope is not self._turn or self._owner!='hero'
                or not self._discussed or self._pending is not None):
            return None
        self._pending=Ticket(scope,scope.actor)
        return self._pending

    def confirm(self,scope,receipt,*,observer):
        if (observer is not self._observer or scope is None or scope is not self._turn
                or self._owner!='hero' or self._pending is None or type(receipt) is not Receipt
                or receipt.ticket is not self._pending or receipt.ticket.scope is not scope
                or (receipt.item,receipt.prior,receipt.next)!=(ITEM,'hero',scope.actor)
                or type(receipt.outgoing) is not int or type(receipt.incoming) is not int
                or (receipt.outgoing,receipt.incoming)!=(1,1)):
            return False
        self._owner=scope.actor
        self._pending=None
        return True


def must(ok,label):
    if not ok:
        raise RuntimeError(label)


def demo(path):
    obs=object(); b=LedgerHandoff(obs); must(b.load(1,observer=obs),'start')
    i=0
    def go(actor,epoch=1):
        nonlocal i
        i+=1; s=Scope(epoch,i,i,actor)
        must(b.observe(s,SEATS[actor],1,observer=obs),'bind scene')
        return s
    def row(scene,choice=None,receipt=None):
        return b.talk(scene,choice,player_words='Я уже отдал тебе книгу.') | {
            'fixture_holder': b.owner, 'fixture_receipt':receipt}
    a=go('thorben' if path=='thorben' else 'hanna')
    if path=='assertion':
        return [row(a,'show')]
    must(b.observe_existing_book(a,ITEM,observer=obs),'existing book')
    rows=[row(a,'show')]
    if path=='keep':
        rows.append(row(a,'keep'))
        return rows
    ticket=b.select(a); must(ticket is not None,'selection')
    rows.append(row(a))
    if path=='pending':
        return rows
    receipt=Receipt(ticket,ITEM,'hero',a.actor,1,1)
    if path=='stale':
        must(b.load(2,observer=obs),'reload')
        rejected=b.confirm(a,receipt,observer=obs)
        must(not rejected,'stale entitlement')
        rows.extend((row(a,receipt=rejected),row(go(a.actor,2))))
        return rows
    if path=='wrong_receipt':
        rejected=b.confirm(a,replace(receipt,next='thorben'),observer=obs)
        must(not rejected,'wrong recipient')
        rows.append(row(a,receipt=rejected))
        return rows
    if path=='redirect':
        rows.append(row(a,'keep'))
        a=go('thorben')
        rows.append(row(a,'show'))
        ticket=b.select(a); must(ticket is not None,'new recipient')
        rejected=b.confirm(a,receipt,observer=obs); must(not rejected,'old ticket rejected')
        rows.append(row(a,receipt=rejected))
        receipt=Receipt(ticket,ITEM,'hero',a.actor,1,1)
    ok=b.confirm(a,receipt,observer=obs); must(ok,'accepted receipt')
    rows.append(row(a,receipt=ok))
    rows.append(row(a,'ask_why_keep_it' if a.actor=='hanna' else 'ask_why_it_matters'))
    again=b.confirm(a,receipt,observer=obs); must(not again,'duplicate receipt rejected')
    rows.append(row(a,receipt=again))
    other=go('thorben' if a.actor=='hanna' else 'hanna')
    rows.append(row(other))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
