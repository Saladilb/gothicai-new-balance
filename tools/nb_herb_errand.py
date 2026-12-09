"""One honest round trip: assignment, Sagitta's actual parcel receipt, Thekla's receipt."""
import argparse
import json
from nb_scene_slice import Scope
from nb_ordinary_aid import OrdinaryAid,AIDS

ROOT=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
      '_work/Data/Scripts/Content/Story/Dialoge/')
FLAGS=dict(game_actions=False,native_verified=False,quest_progress_changed=False,reward_granted=False)

class Errand:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer=observer
        self._aid=OrdinaryAid(observer)
        self._epoch=self._serial=self._world=0
        self._save=None
        self._turn=self._aid_turn=None
        self._requested=False
        self._in_hand={}
        self._delivered=set()

    def load(self,epoch,logical_save,*,authority):
        if not self._aid.load(epoch,logical_save,authority=authority):
            return False
        self._epoch,self._serial,self._world,self._save=epoch,0,0,logical_save
        self._turn=self._aid_turn=None
        self._requested=False
        return True

    def observe(self,scope,zone,*,authority):
        if authority is not self._observer:
            return None
        role={'thekla':'onar_farm','sagitta':'healer_cave'}.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (role and role==zone and scope.branch_epoch==self._epoch
                and self._serial<scope.scene and self._world<=scope.world_epoch):
            self._turn=self._aid_turn=None
            return None
        self._turn,self._serial,self._world,self._aid_turn=scope,scope.scene,scope.world_epoch,None
        if scope.actor=='sagitta':
            self._aid_turn=self._aid.observe(scope,zone,authority=authority)
        return scope

    def task_choice(self,scope,accepted,*,authority):
        if (scope is None or scope is not self._turn or scope.actor!='thekla'
                or authority is not self._observer or type(accepted) is not bool
                or self._save in self._in_hand or self._save in self._delivered):
            return False
        self._requested=accepted
        return True

    def pickup_choice(self,scope,accepted,*,authority):
        if (scope is None or scope is not self._turn or scope is not self._aid_turn
                or authority is not self._observer or not self._requested):
            return None
        self._aid.status(scope,event=AIDS['sagitta'].condition,authority=authority)
        return self._aid.choose(scope,accepted,authority=authority)

    def pickup_receipt(self,scope,offer,*,outgoing,incoming,authority):
        if (scope is None or scope is not self._turn or scope is not self._aid_turn
                or authority is not self._observer or not self._requested or self._save in self._in_hand):
            return False
        if not self._aid.receipt(scope,offer,outgoing=outgoing,incoming=incoming,authority=authority):
            return False
        self._in_hand[self._save]=offer
        return True

    def delivery_receipt(self,scope,parcel,*,observed_item,authority):
        # The old pickup offer is solely a local lineage ID here; does not identify a live native item.
        lineage=self._in_hand.get(self._save)
        if (scope is None or scope is not self._turn or scope.actor!='thekla'
                or authority is not self._observer or lineage is None or parcel is not lineage
                or self._save in self._delivered or type(observed_item) is not tuple
                or observed_item!=AIDS['sagitta'].yields or type(observed_item[1]) is not int):
            return False
        self._delivered.add(self._save)
        return True

    def ask(self,scope,question='Что с поручением?'):
        if scope is None or scope is not self._turn:
            return dict(FLAGS,result='stale',text=None,options=[])
        if type(question) is not str or question!='Что с поручением?':
            code,line,options='clarify','От слов я не считаю свёрток переданным. Уточни, что хочешь узнать.',()
        elif scope.actor=='thekla':
            if self._save in self._delivered:
                code,line,options='help_acknowledged','Свёрток у меня. Спасибо, ты избавил меня от похода. О похлёбке можем поговорить отдельно.',('ask_about_stew',)
            elif self._save in self._in_hand:
                code,line,options='parcel_not_delivered','Ты забрал свёрток у Сагитты, но я его ещё не получила. Давай отдельно сверим передачу.',('present_package',)
            elif self._requested:
                code,line,options='errand_available','Свёрток у Сагитты. Если не хочешь идти, скажи прямо; тогда не буду тебя ждать.',('ask_sagitta','decline')
            else:
                code,line,options='ordinary_conversation','Не берёшься — ладно. Если захочешь помочь позже, спроси о свёртке у Сагитты.',('ask_for_errand',)
        elif self._save in self._delivered:
            code,line,options='parcel_delivered','Свёрток уже у Теклы. Второго для этого же поручения не даю.',()
        elif self._save in self._in_hand:
            code,line,options='parcel_has_recipient','Свёрток у тебя; отнеси его Текле. Передача тебе — ещё не доставка.',('talk_to_thekla',)
        elif not self._requested:
            code,line,options='no_local_errand','Если Текла тебя прислала, сначала уточни поручение у неё. Я не выдаю травы по одному имени.',('talk_to_thekla',)
        else:
            pickup_state=self._aid.ask(scope)['result']
            if pickup_state=='await_receipt':
                code,line,options='pickup_pending','Ты согласился взять свёрток. Пока передачу не подтвердили, он у меня.',('wait_for_pickup_receipt','decline_pickup')
            elif pickup_state=='declined_open':
                code,line,options='pickup_declined','Свёрток остаётся здесь. Если передумаешь, можешь снова согласиться его забрать.',('accept_pickup',)
            else:
                code,line,options='pickup_possible','Свёрток для Теклы есть. Если берёшь, береги его в дороге.',('accept_pickup','decline_pickup')
        a='Текла' if scope.actor=='thekla' else 'Сагитта'
        ref='DIA_BAU_913_Thekla.d#L325-L467' if scope.actor=='thekla' else 'DIA_BAU_980_Sagitta.d#L492-L520'
        return dict(FLAGS,result=code,text=line,actor=a,options=list(options),source=ROOT+ref,
                    source_kind='reconstructed_notr_not_live_nb')

def demo(mode):
    auth=object(); b=Errand(auth); b.load(1,'fixture-save',authority=auth)
    t=b.observe(Scope(1,1,1,'thekla'),'onar_farm',authority=auth)
    rows=[b.ask(t)]
    assert b.task_choice(t,mode!='declined',authority=auth)
    rows.append(b.ask(t))
    s=b.observe(Scope(1,2,2,'sagitta'),'healer_cave',authority=auth)
    rows.append(b.ask(s))
    if mode=='pickup-retry':
        old=b.pickup_choice(s,True,authority=auth)
        rows.append(b.ask(s))
        b.pickup_choice(s,False,authority=auth)
        rows.append(b.ask(s))
        assert not b.pickup_receipt(s,old,outgoing=(),incoming=AIDS['sagitta'].yields,authority=auth)
        new=b.pickup_choice(s,True,authority=auth)
        assert new is not None and new is not old
        rows.append(b.ask(s))
        assert not b.pickup_receipt(s,old,outgoing=(),incoming=AIDS['sagitta'].yields,authority=auth)
        assert b.pickup_receipt(s,new,outgoing=(),incoming=AIDS['sagitta'].yields,authority=auth)
        rows.append(b.ask(s))
    if mode in ('picked_up','delivered'):
        parcel=b.pickup_choice(s,True,authority=auth)
        assert b.pickup_receipt(s,parcel,outgoing=(),incoming=AIDS['sagitta'].yields,authority=auth)
        rows.append(b.ask(s))
    t2=b.observe(Scope(1,3,3,'thekla'),'onar_farm',authority=auth)
    if mode=='delivered':
        assert b.delivery_receipt(t2,parcel,observed_item=AIDS['sagitta'].yields,authority=auth)
    rows.append(b.ask(t2))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('declined','accepted','picked_up','delivered','pickup-retry'),default='picked_up')
    print(json.dumps(demo(p.parse_args().mode),ensure_ascii=False))
