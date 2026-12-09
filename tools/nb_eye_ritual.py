"""Third-chapter rehearsal about independent evidence and discreet participation."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Fact, Group, Scope, context_slice

SOURCE = ('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
          '_work/Data/Scripts/Content/Story/Dialoge/')
SEATS = MappingProxyType({
    'vatras': ('Ватрас','khorinis_temple','DIA_VLK_439_Vatras.d#L2055-L2186'),
    'xardas': ('Ксардас','xardas_tower','DIA_NONE_100_Xardas.d#L848-L1056'),
    'pyrokar': ('Пирокар','monastery_inner','DIA_KDF_500_Pyrokar.d#L1295-L1375'),
    'bennet': ('Беннет','onar_farm','DIA_SLD_809_Bennet.d#L1126-L1215'),
    'vatras_circle': ('Ватрас','sun_circle','DIA_VLK_439_Vatras.d#L2226-L2351'),
})
OWNER = MappingProxyType({
    'xardas_local_consent':'xardas', 'pyrokar_opened_invitation':'pyrokar',
    'pyrokar_seen_book':'pyrokar', 'pyrokar_local_consent':'pyrokar',
    'bennet_seen_repair':'bennet', 'circle_eye_observed':'vatras_circle',
    'circle_vatras_seen':'vatras_circle', 'circle_pyrokar_seen':'vatras_circle',
    'circle_xardas_seen':'vatras_circle', 'circle_herbs_observed':'vatras_circle', 'circle_ritual_observed':'vatras_circle',
})
CIRCLE = frozenset({'circle_vatras_seen','circle_pyrokar_seen','circle_xardas_seen','circle_eye_observed','circle_herbs_observed'})
REQUIRES = MappingProxyType({
    'pyrokar_seen_book':frozenset({'pyrokar_opened_invitation'}),
    'pyrokar_local_consent':frozenset({'pyrokar_seen_book'}),
    'circle_eye_observed':frozenset({'bennet_seen_repair'}),
    'circle_ritual_observed':CIRCLE,
})
QUESTIONS=frozenset({'Что делать с Оком?', 'Что дальше с ритуалом?', 'Можно не называть помощника?'})
FLAGS = dict(native_verified=False,game_actions=False,quest_progress_changed=False)

class Ritual:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer,self._scene=observer,None
        self._epoch=self._serial=self._world=0
        self._observed=set()

    def load(self, epoch, *, authority):
        if authority is not self._observer or type(epoch) is not int or not self._epoch < epoch <=2**63-1:
            return False
        self._scene,self._epoch,self._serial,self._world=None,epoch,0,0
        self._observed.clear()
        return True

    def observe(self, scope, zone, chapter, *, authority):
        if authority is not self._observer:
            return None
        seat=SEATS.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (seat and type(chapter) is int and chapter==3 and zone==seat[1]
                and scope.branch_epoch==self._epoch and scope.world_epoch>=self._world
                and scope.scene>self._serial):
            self._scene=None
            return None
        self._serial,self._world,self._scene=scope.scene,scope.world_epoch,scope
        return scope

    def note(self, scope, event, *, authority):
        if (scope is None or scope is not self._scene or authority is not self._observer
                or type(event) is not str or OWNER.get(event)!=scope.actor
                or event in self._observed or not REQUIRES.get(event,frozenset())<=self._observed):
            return False
        self._observed.add(event)
        return True

    def ask(self, scope, question):
        if scope is None or scope is not self._scene:
            return dict(FLAGS,result='stale',facts=[],options=[])
        name,zone,reference=SEATS[scope.actor]
        seen=self._observed
        if type(question) is not str or question not in QUESTIONS:
            result,line,opts='clarify','Спроси о состоянии Ока или о следующем шаге. Твои слова не подтверждают исход.',()
        elif scope.actor=='vatras':
            result,line,opts='discreet_preparation','Можно сказать, что ты нашёл повреждённое Око, не называя помощника. Для подготовки сначала поговори с кузнецом.',('smith','private_invitation')
        elif scope.actor=='xardas':
            if 'xardas_local_consent' in seen:
                result,line,opts='consent_not_presence','Я согласился прийти, но это ещё не значит, что я уже у Круга. О приглашении можешь говорить без лишних подробностей.',('pyrokar_preparation',)
            else:
                result,line,opts='private_invitation','Расскажи о ритуале здесь. От твоего имени я не даю согласия и не считаюсь участником.',()
        elif scope.actor=='pyrokar':
            if 'pyrokar_local_consent' in seen:
                result,line,opts='consent_not_presence','Я согласился прийти. У места ритуала всё равно нужно проверить, кто действительно пришёл.',('circle_check',)
            elif 'pyrokar_seen_book' in seen:
                result,line,opts='discuss_invitation','Книгу я видел. Теперь можно отдельно поговорить о моём участии.',('confirm_pyrokar',)
            elif 'pyrokar_opened_invitation' in seen:
                result,line,opts='ask_for_book','Одних уверений о Ксардасе мне недостаточно. Если получил книгу, покажи её.',('show_book',)
            else:
                result,line,opts='ask_for_preparation','Сперва расскажи, в каком состоянии Око. Кто помог, сейчас объявлять не нужно.',('prepare_invitation',)
        elif scope.actor=='bennet':
            if 'bennet_seen_repair' in seen:
                result,line,opts='repair_not_ritual','Оправа починена. Это работа кузнеца, силу Ока я не восстанавливал.',('circle_check',)
            else:
                result,line,opts='ask_about_repair','Я могу осмотреть оправу. Это ещё не позволит пользоваться Оком.',('inspect_setting',)
        elif 'circle_ritual_observed' in seen:
            result,line,opts='ritual_confirmed','Ритуал подтверждён. О восстановленном Оке поговори теперь с Пирокаром.',('pyrokar_followup',)
        elif CIRCLE<=seen:
            result,line,opts='ready_not_completed','Трое у Круга, и оправа с Оком проверена. Теперь можно обсуждать начало; ритуал ещё не завершён.',('discuss_start',)
        elif 'circle_eye_observed' not in seen:
            result,line,opts='missing_eye','Подготовленное Око с исправной оправой здесь ещё не сверили.',('check_eye',)
        elif (CIRCLE - {'circle_herbs_observed'})<=seen:
            result,line,opts='missing_materials','Все участники и Око проверены, но нужно отдельно сверить травы для ритуала.',('check_materials',)
        else:
            result,line,opts='missing_participants','Оправа и Око здесь проверены, но не все нужные участники подтверждены на месте.',('check_arrival',)
        facts=context_slice(scope,scope,('speech',),(Fact(scope,'local.ritual',Group.LOCAL,line),)).model_payload()
        return dict(FLAGS,result=result,text=line,actor=name,zone=zone,options=list(opts),facts=facts,
                    source=SOURCE+reference,source_kind='reconstructed_notr_not_live_nb')

def walkthrough(path):
    auth=object(); b=Ritual(auth); b.load(1,authority=auth)
    seq=[('vatras',()),('xardas',('xardas_local_consent',)),('pyrokar',()),
         ('pyrokar',('pyrokar_opened_invitation',)),('pyrokar',('pyrokar_seen_book','pyrokar_local_consent')),
         ('bennet',('bennet_seen_repair',))]
    presence=('circle_vatras_seen','circle_pyrokar_seen','circle_xardas_seen') if path!='consent_only' else ('circle_vatras_seen','circle_pyrokar_seen')
    seq.append(('vatras_circle',('circle_eye_observed',)+presence+(() if path=='no_materials' else ('circle_herbs_observed',))))
    if path=='completed': seq.append(('vatras_circle',('circle_ritual_observed',)))
    rows=[]
    for i,(actor,events) in enumerate(seq,1):
        scene=b.observe(Scope(1,i,i,actor),SEATS[actor][1],3,authority=auth)
        for event in events:
            if not b.note(scene,event,authority=auth): raise ValueError('invalid fixture trace')
        rows.append(b.ask(scene,'Что дальше с ритуалом?'))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',choices=('consent_only','no_materials','ready','completed'),default='consent_only')
    print(json.dumps(walkthrough(p.parse_args().path),ensure_ascii=False))
