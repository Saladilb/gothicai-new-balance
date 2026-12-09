"""Chapter 3 fixture: local evidence, clearance, return to forge and personal recognition."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Scope

ROOT=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
      '_work/Data/Scripts/Content/Story/Dialoge/')
SEATS=MappingProxyType({
    'hagen':('Хаген','upper_city','DIA_PAL_200_Hagen.d#L1125-L1198'),
    'lee':('Ли','onar_farm','DIA_SLD_800_Lee.d#L1350-L1406'),
    'bennet_jail':('Беннет','khorinis_jail','DIA_SLD_809_Bennet.d#L636-L662'),
    'bennet_forge':('Беннет','onar_forge','DIA_SLD_809_Bennet.d#L1149-L1161'),
})
OWNER=MappingProxyType({
    'journal_presented':'hagen','clearance_observed':'hagen',
    'return_observed':'bennet_forge','your_help_recognized':'bennet_forge',
    'lee_received_news':'lee','lee_heard_rumor':'lee',
})
REQUIRES=MappingProxyType({
    'clearance_observed':frozenset({'journal_presented'}),
    'return_observed':frozenset({'clearance_observed'}),
    'your_help_recognized':frozenset({'return_observed'}),
    'lee_received_news':frozenset({'clearance_observed'}),
})
FLAGS=dict(native_verified=False,game_actions=False,quest_progress_changed=False,grants_item=False)

class Release:
    def __init__(self,observer):
        if observer is None: raise ValueError('observer required')
        self._authority=observer
        self._epoch=self._serial=self._world=0
        self._turn=None
        self._observed=set()

    def load(self,epoch,*,authority):
        if authority is not self._authority or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch,self._serial,self._world,self._turn=epoch,0,0,None
        self._observed.clear()
        return True

    def observe(self,scope,place,chapter,*,authority):
        if authority is not self._authority: return None
        seat=SEATS.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (seat and place==seat[1] and type(chapter) is int and chapter==3
                and scope.branch_epoch==self._epoch and scope.world_epoch>=self._world
                and scope.scene>self._serial):
            self._turn=None
            return None
        self._turn,self._serial,self._world=scope,scope.scene,scope.world_epoch
        return scope

    def note(self,scope,event,*,authority):
        if (authority is not self._authority or scope is None or scope is not self._turn
                or type(event) is not str or OWNER.get(event)!=scope.actor or event in self._observed
                or not REQUIRES.get(event,frozenset())<=self._observed):
            return False
        self._observed.add(event)
        return True

    def ask(self,scope,text='Что с Беннетом?',*,hold=False):
        if scope is None or scope is not self._turn:
            return dict(FLAGS,result='stale',text=None,options=[])
        name,place,ref=SEATS[scope.actor]; seen=self._observed
        if text!='Что с Беннетом?':
            code,line,opts='clarify','От пересказа решение не меняется. Ты о деле Хагена или хочешь узнать, как сам Беннет?',()
        elif scope.actor=='hagen':
            if 'clearance_observed' in seen:
                code,line,opts='official_clearance','Решение по делу подтверждено. Добрался ли Беннет до кузницы, я за него не скажу.',('check_farm',)
            elif hold is True:
                code,line,opts='hold_open','Не будем делать вывод без проверки. Вернись к разговору, когда будет что предъявить.',('check_evidence',)
            elif 'journal_presented' in seen:
                code,line,opts='evidence_pending','Дневник предъявлен. Пока не объявлено решение, не считай дело закрытым.',('wait_for_decision',)
            else:
                code,line,opts='ask_for_evidence','Несогласие с показаниями само по себе их не опровергает. Если есть доказательство, предъяви его.',('check_evidence',)
        elif scope.actor=='lee':
            if 'lee_received_news' in seen:
                code,line,opts='crew_relieved','Хорошо, что дело прояснилось. Мне важно, что с моим человеком; лучше спроси самого Беннета, как он.',('check_bennet',)
            elif 'lee_heard_rumor' in seen:
                code,line,opts='crew_rumor','Говорят, его отпустили. Пока нет подтверждения, не буду обнадёживать своих.',('ask_hagen',)
            elif hold is True:
                code,line,opts='crew_no_commitment','Не берёшься — не обещай. Если передумаешь, снова поговорим.',('resume_case',)
            else:
                code,line,opts='crew_concern','Это мой человек. Но пока мне не сообщили о решении, я не скажу, что всё уладили.',('ask_hagen',)
        elif scope.actor=='bennet_jail':
            code,line,opts='jail_perspective','Мне-то отсюда не видно, о чём они наверху решили. Не обещай за Хагена.',('ask_hagen',)
        elif 'your_help_recognized' in seen:
            code,line,opts='thanks_for_help','Я снова у кузницы. Я знаю, что ты помог с делом. Спасибо. О работе поговорим отдельно.',('talk_about_work',)
        elif 'return_observed' in seen:
            code,line,opts='back_not_attributed','Я снова у кузницы. Кто и чем помог, не стану угадывать.',('talk_about_work',)
        else:
            code,line,opts='need_local_confirmation','Даже если дело закрыли, сначала нужно подтвердить, что Беннет вернулся к кузнице.',('check_farm',)
        return dict(FLAGS,result=code,text=line,actor=name,zone=place,options=list(opts),
                    source=ROOT+ref,source_kind='reconstructed_notr_not_live_nb')

def demo(path):
    auth=object(); b=Release(auth); b.load(1,authority=auth)
    seq=[('lee',()),('bennet_jail',()),('hagen',())]
    if path=='rumor':
        seq.append(('lee',('lee_heard_rumor',)))
    if path=='review':
        seq.append(('hagen',('journal_presented',)))
    if path in ('released','recognized','reload'):
        seq.extend([('hagen',('journal_presented','clearance_observed')),
                    ('lee',('lee_received_news',)),
                    ('bennet_forge',('return_observed','your_help_recognized') if path in ('recognized','reload') else ('return_observed',))])
    rows=[]
    for i,(actor,events) in enumerate(seq,1):
        turn=b.observe(Scope(1,i,i,actor),SEATS[actor][1],3,authority=auth)
        for event in events:
            if not b.note(turn,event,authority=auth): raise ValueError('invalid fixture trace')
        rows.append(b.ask(turn,hold=path=='hold' and (i==1 or i==len(seq))))
    if path=='reload':
        assert b.load(2,authority=auth)
        new=b.observe(Scope(2,1,1,'lee'),SEATS['lee'][1],3,authority=auth)
        rows.append(b.ask(new))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',choices=('hold','rumor','review','released','recognized','reload'),default='hold')
    print(json.dumps(demo(p.parse_args().path),ensure_ascii=False))
