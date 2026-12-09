"""Compare three already-existing NotR paths without enacting guild membership."""
import argparse
from dataclasses import dataclass
import json
from types import MappingProxyType
from nb_scene_slice import Scope

ROOT=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
      '_work/Data/Scripts/Content/Story/Dialoge/')

@dataclass(frozen=True)
class Path:
    actor: str
    zone: str
    guild: str
    needs: tuple
    source: str
    info: str
    pending: str

PATHS=MappingProxyType({
    'andre':Path('Андре','khorinis_barracks','militia',
        (frozenset({'citizen_seen'}),frozenset({'martin_recommendation_seen'})), 'DIA_MIL_311_Andre.d#L1129-L1195',
        'Сравнить условия можно без вступления. Обычно проверяю гражданство; есть и отдельная рекомендация Мартина.',
        'Основание для разговора есть. Скажи, хочешь ли идти на службу, но это ещё не зачисление.'),
    'lee':Path('Ли','onar_farm','mercenaries',
        (frozenset({'torlof_trial_seen','votes_seen','onar_approval_seen'}),), 'DIA_SLD_800_Lee.d#L577-L686',
        'Меня интересует испытание Торлофа, мнение людей и согласие Онара. Узнать порядок можно и без найма.',
        'Испытание, голоса и согласие Онара подтверждены. Теперь можно отдельно выбрать, хочешь ли наниматься.'),
    'parlan':Path('Парлан','monastery_inner','novices',
        (frozenset({'monastery_entry_seen','parlan_novice_terms_seen'}),), 'DIA_KDF_504_Parlan.d#L314-L365',
        'Попасть в монастырь и стать послушником — не одно и то же. Сначала узнай у Педро, как войти. Я могу объяснить обязанности послушников.',
        'Вход подтверждён, и условия разговора о послушниках выяснены. Статуса они ещё не дают.'),
})
FLAGS=dict(native_verified=False,game_actions=False,quest_progress_changed=False)

@dataclass(frozen=True)
class Choice:
    scope: Scope
    logical_save: str
    guild: str

class GuildChoices:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer=observer
        self._epoch=self._serial=self._world=0
        self._turn=self._selection=self._save=None
        self._facts=frozenset()
        self._witnessed={}

    def load(self,epoch,logical_save,*,authority):
        if (authority is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1
                or type(logical_save) is not str or not 1<=len(logical_save)<=64):
            return False
        self._epoch,self._serial,self._world,self._save=epoch,0,0,logical_save
        self._turn=self._selection=None
        self._facts=frozenset()
        return True

    def observe(self,scope,zone,chapter,facts,*,authority):
        if authority is not self._observer:
            return None
        p=PATHS.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (p and p.zone==zone and type(chapter) is int and chapter==1
                and scope.branch_epoch==self._epoch and scope.world_epoch>=self._world
                and scope.scene>self._serial and type(facts) is frozenset
                and facts<=frozenset().union(*p.needs)):
            self._turn=self._selection=None
            self._facts=frozenset()
            return None
        self._turn,self._world,self._serial,self._facts,self._selection=scope,scope.world_epoch,scope.scene,facts,None
        return scope

    def _qualified(self,scope):
        return any(f<=self._facts for f in PATHS[scope.actor].needs)

    def choose(self,scope,confirmed,*,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn
                or type(confirmed) is not bool or not self._qualified(scope)
                or self._save in self._witnessed):
            return None
        if not confirmed:
            self._selection=None
            return None
        if self._selection is None:
            self._selection=Choice(scope,self._save,PATHS[scope.actor].guild)
        return self._selection

    def observe_membership(self,scope,choice,observed_guild,*,authority):
        # Receipt of membership already enacted elsewhere in this offline fixture.
        if (authority is not self._observer or scope is None or scope is not self._turn
                or choice is None or choice is not self._selection or choice.scope is not scope
                or choice.logical_save!=self._save or self._save in self._witnessed
                or type(observed_guild) is not str or observed_guild!=choice.guild):
            return False
        self._witnessed[self._save]=observed_guild
        self._selection=None
        return True

    def ask(self,scope,question='Как у вас вступают?'):
        if scope is None or scope is not self._turn:
            return dict(FLAGS,result='stale',text=None)
        p=PATHS[scope.actor]
        seen=self._witnessed.get(self._save)
        if question!='Как у вас вступают?':
            code,line='clarify','Твои слова о выборе не подтверждают зачисление. Могу объяснить условия.'
        elif seen==p.guild:
            code,line='membership_observed','Вступление в эту группу уже подтверждено наблюдением стенда. Повторно его не записываю.'
        elif seen:
            code,line='comparison_only_after_join','Могу объяснить нашу сторону, но зачисление в другую группу уже подтверждено. Это не смена гильдии.'
        elif self._selection is not None:
            code,line='choice_only','Твой выбор известен, но подтверждения вступления ещё нет.'
        elif self._qualified(scope):
            code,line='eligible_for_choice',p.pending
        else:
            code,line='explore',p.info
        return dict(FLAGS,result=code,text=line,actor=p.actor,zone=p.zone,source=ROOT+p.source,
                    observed_membership=seen)

def walkthrough(actor):
    auth=object(); b=GuildChoices(auth); p=PATHS[actor]
    b.load(1,'fixture-save',authority=auth)
    unready=b.observe(Scope(1,1,1,actor),p.zone,1,frozenset(),authority=auth)
    rows=[dict(stage='browse',**b.ask(unready))]
    turn=b.observe(Scope(1,1,2,actor),p.zone,1,p.needs[0],authority=auth)
    rows.append(dict(stage='qualified',**b.ask(turn)))
    b.choose(turn,False,authority=auth)
    rows.append(dict(stage='declined_open',**b.ask(turn)))
    choice=b.choose(turn,True,authority=auth)
    rows.append(dict(stage='choice_not_joining',**b.ask(turn)))
    assert not b.observe_membership(turn,choice,'another_guild',authority=auth)
    assert b.observe_membership(turn,choice,p.guild,authority=auth)
    rows.append(dict(stage='witnessed',**b.ask(turn)))
    other=next(a for a in PATHS if a!=actor)
    rival=b.observe(Scope(1,2,3,other),PATHS[other].zone,1,PATHS[other].needs[0],authority=auth)
    rows.append(dict(stage='other_still_explorable',**b.ask(rival)))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--npc',choices=tuple(PATHS),required=True)
    print(json.dumps(walkthrough(p.parse_args().npc),ensure_ascii=False))
