"""Jharkendar to mainland: distinguish lead, safe departure, and witnessed homecoming."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Fact, Group, Scope, context_slice

SOURCE=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
        '_work/Data/Scripts/Content/Story/Dialoge/')
SEATS=MappingProxyType({
    'saturas':('Сатурас','jharkendar_water_camp','jharkendar','DIA_Addon_KDW_14000_Saturas_ADW.d#L975-L1044'),
    'patrick_remote':('Патрик','jharkendar_mine','jharkendar','DIA_Addon_STRF_1118_Patrick.d#L77-L164'),
    'vatras':('Ватрас','khorinis_temple','mainland','DIA_VLK_439_Vatras.d#L1068-L1106'),
    'patrick_home':('Патрик','onar_farm','mainland','DIA_Addon_STRF_1123_Patrick_NW.d#L55-L87'),
    'cord':('Корд','onar_farm','mainland','DIA_SLD_805_Cord.d#L559-L590'),
})
EVENTS=MappingProxyType({
    'saturas':frozenset({'raven_outcome_observed'}),
    'patrick_remote':frozenset({'departure_observed'}),
    'vatras':frozenset({'townspeople_home_observed'}),
    'patrick_home':frozenset({'patrick_home_observed'}),
    'cord':frozenset({'cord_saw_patrick'}),
})
FLAGS=dict(native_verified=False,game_actions=False,quest_progress_changed=False)

class ReturnBench:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer=observer
        self._epoch=self._world=self._serial=0
        self._turn=None
        self._region='jharkendar'
        self._seen=set()

    def load(self, epoch, *, authority):
        if authority is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch,self._world,self._serial,self._region,self._turn=epoch,0,0,'jharkendar',None
        self._seen.clear()
        return True

    def observe(self, scope, zone, *, authority):
        if authority is not self._observer:
            return None
        seat=SEATS.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (seat and (zone,self._region)==seat[1:3] and scope.branch_epoch==self._epoch
                and scope.scene>self._serial and scope.world_epoch>=self._world):
            self._turn=None
            return None
        self._world,self._serial,self._turn=scope.world_epoch,scope.scene,scope
        return scope

    def observe_arrival(self, old, destination, next_world, *, authority):
        """Fixture of an already observed player arrival, not a request or permission."""
        if (authority is not self._observer or self._region!='jharkendar' or self._world<=0
                or old is None or old is not self._turn
                or destination!='mainland' or type(next_world) is not int or not self._world<next_world<=2**63-1):
            return False
        self._region,self._world,self._turn=destination,next_world,None
        return True

    def note(self, scope, event, *, authority):
        if (authority is not self._observer or scope is None or scope is not self._turn or type(event) is not str
                or event not in EVENTS[scope.actor] or event in self._seen):
            return False
        if event=='cord_saw_patrick' and 'patrick_home_observed' not in self._seen:
            return False
        self._seen.add(event)
        return True

    def ask(self, scope, question='Что с возвращением?'):
        if scope is None or scope is not self._turn:
            return dict(FLAGS,result='stale',facts=[],options=[])
        name,zone,region,ref=SEATS[scope.actor]
        seen=self._seen
        if type(question) is not str or question not in ('Что с возвращением?','Что дальше?'):
            code,text,options='clarify','От рассказа люди не считаются вернувшимися. Давай отдельно проверим, кого видели.',()
        elif scope.actor=='saturas':
            if 'raven_outcome_observed' in seen:
                code,text,options='raven_outcome_only','Угроза в храме теперь подтверждена отдельно. Но это не ответ на вопрос, добрались ли пленники домой.',('ask_patrick',)
            else:
                code,text,options='seek_account','Пока нет подтверждённого итога из храма. Если спрашиваешь о пленниках, начни с Патрика.',('ask_patrick',)
        elif scope.actor=='patrick_remote':
            if 'departure_observed' in seen:
                code,text,options='left_not_arrived','Мы смогли уйти из шахты. Соберёмся и обратимся к магам Воды за дорогой; до дома ещё надо добраться.',('ask_water_mages',)
            else:
                code,text,options='needs_safe_departure','Слова о свободе мало что меняют. Сначала выясни, можем ли мы безопасно покинуть шахту.',('check_departure',)
        elif scope.actor=='vatras':
            if 'townspeople_home_observed' in seen:
                code,text,options='townspeople_home','Возвращение горожан подтверждено здесь. О Патрике лучше говорить отдельно с ним или с Кордом.',('check_farm',)
            else:
                code,text,options='needs_home_witness','Ты уже здесь, но где остальные, ещё неизвестно. Нужен свидетель, который видел их на этой стороне.',('seek_home_witness',)
        elif scope.actor=='patrick_home':
            if 'patrick_home_observed' in seen:
                code,text,options='patrick_home','Я добрался. Маги Воды вывели нас, а теперь я хочу вернуться к своим. О прочих не говорю за всех.',('speak_to_cord',)
            else:
                code,text,options='unconfirmed_home','Прежде чем считать, что Патрик вернулся, нужно подтвердить встречу с ним здесь.',()
        elif 'cord_saw_patrick' in seen:
            code,text,options='cord_own_witness','Патрика я видел сам. За других пропавших не отвечаю, их судьбу спроси у Ватраса.',('ask_vatras',)
        else:
            code,text,options='cord_needs_own_witness','Я ищу именно Патрика. Слуха о возвращении группы мне недостаточно.',('check_patrick',)
        facts=context_slice(scope,scope,('speech',),(Fact(scope,'local.homecoming',Group.LOCAL,text),)).model_payload()
        return dict(FLAGS,result=code,text=text,actor=name,zone=zone,region=region,options=list(options),
                    facts=facts,source=SOURCE+ref,source_kind='reconstructed_notr_not_live_nb')

def walkthrough(path):
    auth=object(); b=ReturnBench(auth); b.load(1,authority=auth)
    seq=[('saturas',() if path=='rumor' else ('raven_outcome_observed',)),
         ('patrick_remote',('departure_observed',) if path!='rumor' else ())]
    if path!='rumor':
        seq += [('vatras',('townspeople_home_observed',) if path in ('group_home','patrick_home') else ()),
                ('patrick_home',('patrick_home_observed',) if path=='patrick_home' else ()),
                ('cord',('cord_saw_patrick',) if path=='patrick_home' else ())]
    rows=[]; previous=None
    for i,(role,events) in enumerate(seq,1):
        region=SEATS[role][2]
        if i==3:
            assert b.observe_arrival(previous,'mainland',i,authority=auth)
        turn=b.observe(Scope(1,i,i,role),SEATS[role][1],authority=auth)
        assert turn is not None
        for event in events:
            if not b.note(turn,event,authority=auth): raise ValueError('invalid fixture trace')
        rows.append(b.ask(turn))
        previous=turn
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',choices=('rumor','hero_returned','group_home','patrick_home'),default='rumor')
    print(json.dumps(walkthrough(p.parse_args().path),ensure_ascii=False))
