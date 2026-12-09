"""Chapter 2: reconcile three independent ore reports without issuing a letter."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Fact, Group, Scope, context_slice

ROOT=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
      '_work/Data/Scripts/Content/Story/Dialoge/')
SEATS=MappingProxyType({
    'garond':('Гаронд','mining_castle','DIA_PAL_250_Garond.d#L523-L677'),
    'fajeth':('Файет','fajeth_mine','DIA_PAL_281_Fajeth.d#L307-L334'),
    'marcos':('Маркос','marcos_valley','DIA_PAL_217_Marcos.d#L102-L130'),
    'diego':('Диего','silvestro_cave','DIA_PC_Thief_OW.d#L61-L144'),
})
WITNESS=MappingProxyType({
    'fajeth_report':'fajeth','marcos_report':'marcos','marcos_rechecked':'marcos',
    'silvestro_report':'diego','old_marcos_note':'garond',
})
VOTES={'fajeth_report':'fajeth','marcos_report':'marcos','silvestro_report':'silvestro'}
DISPLAY={'fajeth':'Файет','marcos':'Маркос','silvestro':'группа Сильвестро'}
FLAGS=dict(game_actions=False,native_verified=False,quest_progress_changed=False,letter_granted=False)

class Dossier:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer=observer
        self._epoch=self._world=self._serial=0
        self._turn=None
        self._seen={}

    def load(self,epoch,*,authority):
        if authority is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch,self._world,self._serial,self._turn=epoch,0,0,None
        self._seen.clear()
        return True

    def observe(self,scope,zone,chapter,*,authority):
        if authority is not self._observer:
            return None
        seat=SEATS.get(scope.actor) if type(scope) is Scope and scope.valid() else None
        if not (seat and type(chapter) is int and chapter==2 and zone==seat[1]
                and scope.branch_epoch==self._epoch and scope.world_epoch>=self._world
                and scope.scene>self._serial):
            self._turn=None
            return None
        self._turn,self._world,self._serial=scope,scope.world_epoch,scope.scene
        return scope

    def note(self,scope,event,*,authority):
        if (authority is not self._observer or scope is None or scope is not self._turn or type(event) is not str
                or WITNESS.get(event)!=scope.actor or event in self._seen):
            return False
        if event=='marcos_rechecked' and (not {'marcos_report','old_marcos_note'}<=self._seen.keys()
                or scope.scene <= max(self._seen['marcos_report'],self._seen['old_marcos_note'])):
            return False
        self._seen[event]=scope.scene
        return True

    def ask(self,scope,text='Что с отчётом?',*,hold=False):
        if scope is None or scope is not self._turn:
            return dict(FLAGS,result='stale',facts=[],options=[])
        name,zone,ref=SEATS[scope.actor]
        seen=self._seen
        met={group for evidence,group in VOTES.items() if evidence in seen}
        conflict={'marcos_report','old_marcos_note'}<=seen.keys() and 'marcos_rechecked' not in seen
        missing=tuple(group for group in DISPLAY if group not in met)
        if text!='Что с отчётом?':
            code,line,opts='clarify','От рассказа вывод не меняется. Если нужно, разберём сведения по каждой группе.',()
        elif scope.actor=='fajeth':
            code,line,opts=('local_report','Я могу отвечать за работу своих людей. За другие группы докладывай отдельно.',('report_to_garond',)) if 'fajeth_report' in seen else ('ask_source','Сначала поговори со мной о наших работах. Про остальных ничего не подтвержу.',('check_fajeth',))
        elif scope.actor=='marcos':
            if conflict:
                code,line,opts='recheck_moved_store','Мой доклад о перенесённом запасе расходится со старой записью. Давай отдельно сверим, о каком месте шла речь.',('check_storage_again',)
            elif 'marcos_rechecked' in seen:
                code,line,opts='storage_rechecked','Уточнили: старый адрес и место, где я держу запас теперь, не одно и то же. Так и передай Гаронду.',('report_to_garond',)
            else:
                code,line,opts='marcos_own_store','Я говорю только о том запасе, который охраняю. Не переноси мои сведения на остальные шахты.',('check_marcos',)
        elif scope.actor=='diego':
            code,line,opts='silvestro_separate','Сведения о запасе группы Сильвестро надо сообщить отдельно. Мой разговор не делает эту шахту действующей.',('report_to_garond',)
        elif hold is True:
            code,line,opts='hold_conclusion','Хорошо, не сводим неполные сведения в общий вывод. Можешь вернуться к тем, кого ещё надо проверить.',('review_sources',)
        elif conflict:
            code,line,opts='conflicting_marcos','Старая запись и доклад Маркоса называют разные места. Не буду ни складывать их, ни выбирать один наугад. Переспроси Маркоса.',('recheck_marcos',)
        elif missing:
            code,line,opts='partial_report',f"Пока не подтверждены: {', '.join(DISPLAY[k] for k in missing)}. Сведения о других группах их не заменят.",tuple('seek_'+k for k in missing)
        else:
            code,line,opts='discuss_letter','Все три доклада сверены. Теперь можно отдельно спросить про письмо Хагену; этот разговор письма не выдаёт.',('ask_about_letter',)
        facts=context_slice(scope,scope,('speech',),(Fact(scope,'local.mining',Group.LOCAL,line),)).model_payload()
        # Do not expose the other witnesses' private observations through local NPC replies.
        summary=({'confirmed':sorted(met - ({'marcos'} if conflict else set())),'unknown':list(missing),'unresolved':['marcos'] if conflict else []}
                 if scope.actor=='garond' else None)
        return dict(FLAGS,result=code,text=line,actor=name,options=list(opts),facts=facts,
                    summary=summary,source=ROOT+ref,source_kind='reconstructed_notr_not_live_nb')

def demo(path):
    auth=object(); b=Dossier(auth); b.load(1,authority=auth)
    seq=[('garond',('old_marcos_note',) if path in ('conflict','resolved') else ()),
         ('fajeth',('fajeth_report',)),('marcos',('marcos_report',))]
    if path not in ('partial','hold'):
        seq.append(('diego',('silvestro_report',)))
    if path=='resolved':
        seq.append(('marcos',('marcos_rechecked',)))
    seq.append(('garond',()))
    rows=[]
    for i,(actor,events) in enumerate(seq,1):
        turn=b.observe(Scope(1,i,i,actor),SEATS[actor][1],2,authority=auth)
        for event in events:
            if not b.note(turn,event,authority=auth): raise ValueError('bad fixture trace')
        rows.append(b.ask(turn,hold=path=='hold' and i==len(seq)))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',choices=('partial','conflict','hold','resolved'),default='partial')
    print(json.dumps(demo(p.parse_args().path),ensure_ascii=False))
