"""Chapter 5/6 scene rehearsal: local assent, quay observations and actual arrival differ."""
import argparse
from dataclasses import dataclass
import json
from types import MappingProxyType
from nb_scene_slice import Scope

ROOT=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
      '_work/Data/Scripts/Content/Story/Dialoge/')
SEATS=MappingProxyType({
    'jack':('Джек','khorinis_lighthouse',5,'DIA_VLK_444_Jack.d#L398-L596'),
    'jorgen':('Йорген','monastery_courtyard',5,'DIA_VLK_4250_Jorgen.d#L385-L545'),
    'girion':('Гирион','khorinis_quay',5,'DIA_PAL_207_Girion.d#L218-L372'),
    'girion_irdorath':('Гирион','irdorath_ship',6,'DIA_PAL_207_Girion_DI.d#L270-L320'),
})
CONDITIONS=MappingProxyType({'jack':'jack_handoff_observed','jorgen':'jorgen_release_observed'})
FLAGS=dict(native_verified=False,game_actions=False,quest_progress_changed=False)

@dataclass(frozen=True)
class Boarding:
    scope: Scope
    captain: str
    logical_save: str

class Voyage:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer=observer
        self._epoch=self._serial=self._world=0
        self._chapter=5
        self._save=None
        self._turn=self._board=None
        self._conditions=set()
        self._consent=set()
        self._captain=None
        self._arrived={}

    def load(self,epoch,logical_save,*,authority):
        if (authority is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1
                or type(logical_save) is not str or not 1<=len(logical_save)<=64):
            return False
        self._epoch,self._serial,self._world,self._save=epoch,0,0,logical_save
        self._chapter=6 if logical_save in self._arrived else 5
        self._turn=self._board=self._captain=None
        self._conditions.clear()
        self._consent.clear()
        return True

    def observe(self,scope,zone,chapter,*,authority):
        if authority is not self._observer:
            return None
        seat=SEATS.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (seat and type(chapter) is int and (zone,chapter)==seat[1:3] and chapter==self._chapter
                and scope.branch_epoch==self._epoch and scope.world_epoch>=self._world
                and scope.scene>self._serial):
            self._turn=self._board=None
            return None
        self._serial,self._world,self._turn,self._board=scope.scene,scope.world_epoch,scope,None
        return scope

    def terms(self,scope,proof,*,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn
                or type(proof) is not str or CONDITIONS.get(scope.actor)!=proof):
            return False
        self._conditions.add(scope.actor)
        return True

    def consent(self,scope,willing,*,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn
                or scope.actor not in self._conditions or type(willing) is not bool):
            return False
        if willing:
            self._consent.add(scope.actor)
        else:
            self._consent.discard(scope.actor)
            if self._captain==scope.actor:
                self._captain=None
        return True

    def select(self,scope,accepted,*,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn
                or scope.actor not in self._consent or type(accepted) is not bool):
            return False
        if accepted:
            self._captain=scope.actor
        elif self._captain==scope.actor:
            self._captain=None
        return True

    def witness_quay(self,scope,captain,*,captain_present,crew_checked,ship_checked,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn or scope.actor!='girion'
                or type(captain) is not str or captain!=self._captain or captain not in self._consent
                or not all(v is True for v in (captain_present,crew_checked,ship_checked))):
            return None
        if self._board is None:
            self._board=Boarding(scope,captain,self._save)
        return self._board

    def arrival(self,scope,receipt,destination,next_world,*,authority):
        """Attest an already observed arrival; the CLI has no controls to sail."""
        if (authority is not self._observer or scope is None or scope is not self._turn
                or receipt is None or receipt is not self._board or receipt.scope is not scope
                or receipt.logical_save!=self._save or receipt.captain!=self._captain
                or self._save in self._arrived or destination!='irdorath_ship'
                or type(next_world) is not int or not self._world<next_world<=2**63-1):
            return False
        self._arrived[self._save]=self._captain
        self._world,self._chapter,self._turn,self._board=next_world,6,None,None
        return True

    def ask(self,scope,question='Что дальше с кораблём?'):
        if scope is None or scope is not self._turn:
            return dict(FLAGS,result='stale',text=None)
        name,zone,chapter,ref=SEATS[scope.actor]
        if question!='Что дальше с кораблём?':
            code,line='clarify','От слов корабль не отплывает. Давай отдельно сверим, что видели у борта.'
        elif scope.actor=='girion_irdorath':
            code,line='arrived_not_finished','Мы уже на Ирдоратах. Дальше разбирайся с делом на острове; обратное отплытие я за капитана не решу.'
        elif scope.actor=='girion':
            if self._board:
                code,line='quay_ready_not_departed','Капитан на месте, состав команды и корабль сверены. Пока мы ещё у причала.'
            elif self._captain:
                code,line='needs_quay_checks','Выбор капитана слышал. Нужно отдельно сверить, кто реально у корабля, команду и сам корабль.'
            else:
                code,line='needs_captain','Сначала реши, кто берёт ответственность за корабль. Я не встану за штурвал по твоему слову.'
        elif scope.actor not in self._conditions:
            code='candidate_with_conditions'
            line=('Маяк не брошу, пока нет сменщика. Сначала поговори с Брайаном.' if scope.actor=='jack'
                  else 'Хочу в море, но сначала нужно уладить дело с Пирокаром.')
        elif scope.actor not in self._consent:
            code='conditions_not_consent'
            line=('Дело маяка уладили. Теперь можешь спросить, хочу ли я вести корабль.'
                  if scope.actor=='jack' else 'С монастырём вопрос закрыт. Но о том, пойду ли с тобой в море, ещё не договорились.')
        elif self._captain != scope.actor:
            code,line='consenting_candidate','Предложение могу принять, но ты ещё не выбрал меня капитаном.'
        else:
            code,line='selected_not_present','Ты выбрал меня капитаном; кто на корабле, проверь у причала.'
        return dict(FLAGS,result=code,text=line,actor=name,zone=zone,chapter=chapter,source=ROOT+ref,
                    source_kind='reconstructed_notr_not_live_nb')

def demo(captain, mode):
    auth=object(); b=Voyage(auth); b.load(1,'fixture-save',authority=auth)
    def enter(role,serial,world):
        _,zone,chapter,_=SEATS[role]
        return b.observe(Scope(1,world,serial,role),zone,chapter,authority=auth)
    c=enter(captain,1,1); rows=[b.ask(c)]
    assert b.terms(c,CONDITIONS[captain],authority=auth)
    rows.append(b.ask(c))
    if mode=='declined':
        assert b.consent(c,False,authority=auth)
    else:
        assert b.consent(c,True,authority=auth)
        rows.append(b.ask(c))
        assert b.select(c,True,authority=auth)
        rows.append(b.ask(c))
    g=enter('girion',2,2)
    if mode in ('quay','arrived'):
        r=b.witness_quay(g,captain,captain_present=True,crew_checked=True,ship_checked=True,authority=auth)
        assert r is not None
    rows.append(b.ask(g))
    if mode=='arrived':
        assert b.arrival(g,r,'irdorath_ship',3,authority=auth)
        n=enter('girion_irdorath',3,3)
        rows.append(b.ask(n))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--captain',choices=tuple(CONDITIONS),default='jack')
    p.add_argument('--mode',choices=('declined','selected','quay','arrived'),default='selected')
    a=p.parse_args()
    print(json.dumps(demo(a.captain,a.mode),ensure_ascii=False))
