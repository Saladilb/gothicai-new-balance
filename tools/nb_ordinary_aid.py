"""One witnessed ordinary exchange per scene contract and logical fixture save."""
import argparse
from dataclasses import dataclass
import json
from types import MappingProxyType
from nb_scene_slice import Scope

SOURCE=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
        '_work/Data/Scripts/Content/Story/Dialoge/')
@dataclass(frozen=True)
class Aid:
    actor: str
    zone: str
    condition: str
    costs: tuple
    yields: tuple
    source: str
    wait: str
    offer: str
    decline: str

AIDS=MappingProxyType({
    'edda':Aid('Эдда','khorinis_port','edda_fish_and_service_observed',('fish',1),('fish_soup',1),
               'DIA_VLK_471_Edda.d#L81-L151','Рыбы пока не вижу. Принесёшь одну, обсудим суп.',
               'Из одной рыбы могу сварить суп. Если сейчас не хочешь, оставь её себе.',
               'Ладно, рыбу оставь себе. Если передумаешь, снова спроси про суп.'),
    'hilda':Aid('Хильда','lobart_farm','hilda_food_terms_observed',(),('turnip_stew',1),
               'DIA_BAU_951_Hilda.d#L63-L125','Сначала поговори о работе на ферме. Одних слов, что уже помог, недостаточно.',
               'Твою помощь подтвердили. Могу дать одну порцию похлёбки, если хочешь.',
               'Не голоден — не надо. Разговор о работе от этого не меняется.'),
    'sagitta':Aid('Сагитта','healer_cave','thekla_errand_observed',(),('thekla_herb_package',1),
                 'DIA_BAU_980_Sagitta.d#L492-L520','Если тебя послала Текла, сначала нужно подтвердить её поручение.',
                 'Поручение Теклы подтвердилось. Можешь взять её свёрток и доставить по назначению.',
                 'Не берёшь — оставлю свёрток здесь. Поручение не считаю выполненным.'),
})
FLAGS=dict(native_verified=False,game_actions=False,quest_progress_changed=False)

@dataclass(frozen=True)
class Offer:
    scope: Scope
    logical_save: str
    actor: str
    outgoing: tuple
    incoming: tuple

class OrdinaryAid:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer=observer
        self._epoch=self._serial=self._world=0
        self._save=None
        self._turn=self._offer=None
        self._eligible=self._declined=False
        self._settled=set()

    def load(self, epoch, logical_save, *, authority):
        if (authority is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1
                or type(logical_save) is not str or not 1<=len(logical_save)<=64):
            return False
        self._epoch,self._serial,self._world,self._save=epoch,0,0,logical_save
        self._turn=self._offer=None
        self._eligible=self._declined=False
        return True

    def observe(self,scope,zone,*,authority):
        if authority is not self._observer:
            return None
        role=AIDS.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (role and zone==role.zone and scope.branch_epoch==self._epoch
                and scope.scene>self._serial and scope.world_epoch>=self._world):
            self._turn=self._offer=None
            self._eligible=self._declined=False
            return None
        self._turn,self._serial,self._world,self._offer=scope,scope.scene,scope.world_epoch,None
        self._eligible=self._declined=False
        return scope

    def status(self,scope,*,authority,event):
        if (authority is not self._observer or scope is None or scope is not self._turn
                or type(event) is not str or event!=AIDS[scope.actor].condition):
            return False
        self._eligible=True
        return True

    def choose(self,scope,wants_offer,*,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn
                or type(wants_offer) is not bool or not self._eligible
                or (self._save,scope.actor) in self._settled):
            return None
        if not wants_offer:
            self._declined=True
            self._offer=None
            return None
        self._declined=False
        if self._offer is None:
            aid=AIDS[scope.actor]
            self._offer=Offer(scope,self._save,scope.actor,aid.costs,aid.yields)
        return self._offer

    def receipt(self,scope,grant,*,outgoing,incoming,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn
                or grant is None or grant is not self._offer or grant.scope is not scope
                or grant.logical_save!=self._save or (self._save,scope.actor) in self._settled
                or type(outgoing) is not tuple or type(incoming) is not tuple
                or (outgoing,incoming)!=(grant.outgoing,grant.incoming)
                or any(type(side[0]) is not str or type(side[1]) is not int for side in (outgoing,incoming) if side)):
            return False
        self._settled.add((self._save,scope.actor))
        self._offer=None
        return True

    def ask(self,scope,question='Можно помощь?'):
        if scope is None or scope is not self._turn:
            return dict(FLAGS,result='stale',text=None)
        a=AIDS[scope.actor]
        if question!='Можно помощь?':
            code,line='clarify','От слов ничего не передано. Сначала уточним, какая помощь нужна.'
        elif (self._save,scope.actor) in self._settled:
            code,line='receipt_already_recorded','Эту передачу уже подтвердили. Второй раз не записываю.'
        elif self._offer is not None:
            code,line='await_receipt','Условия понятны; это ещё не сама передача.'
        elif self._declined:
            code,line='declined_open',a.decline
        elif self._eligible:
            code,line='offer_possible',a.offer
        else:
            code,line='check_condition',a.wait
        return dict(FLAGS,result=code,text=line,actor=a.actor,zone=a.zone,source=SOURCE+a.source,
                    tracked_transfer=(self._save,scope.actor) in self._settled)

def demo(actor):
    auth=object(); b=OrdinaryAid(auth); a=AIDS[actor]
    b.load(1,'fixture-save',authority=auth)
    t=b.observe(Scope(1,1,1,actor),a.zone,authority=auth)
    events=[dict(stage='before',**b.ask(t))]
    assert b.status(t,authority=auth,event=a.condition)
    events.append(dict(stage='offer',**b.ask(t)))
    b.choose(t,False,authority=auth)
    events.append(dict(stage='declined',**b.ask(t)))
    r=b.choose(t,True,authority=auth)
    events.append(dict(stage='pending',**b.ask(t)))
    assert not b.receipt(t,r,outgoing=a.costs,incoming=(a.yields[0],2),authority=auth)
    assert b.receipt(t,r,outgoing=a.costs,incoming=a.yields,authority=auth)
    events.append(dict(stage='observed_once',**b.ask(t)))
    assert not b.receipt(t,r,outgoing=a.costs,incoming=a.yields,authority=auth)
    return events

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--npc',choices=tuple(AIDS),required=True)
    print(json.dumps(demo(p.parse_args().npc),ensure_ascii=False))
