"""Chapter four: scoped support choices, not a simulator of combat or native payments."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Fact, Group, Scope, context_slice

SOURCE=('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
        '_work/Data/Scripts/Content/Story/Dialoge/')
SEATS=MappingProxyType({
    'garond':('garond','Гаронд','mining_castle','DIA_PAL_250_Garond.d#L1018-L1120'),
    'oric':('oric','Орик','mining_castle','DIA_PAL_251_Oric.d#L577-L658'),
    'biff':('biff','Бифф','valley_entry','DIA_DJG_713_Biff.d#L198-L254'),
    'cipher':('cipher','Сайфер','valley_swamp','DIA_DJG_703_Cipher.d#L251-L293'),
})
EVIDENCE=MappingProxyType({
    'oric':frozenset({'scout_report_read'}),
    'biff':frozenset({'hire_terms_observed'}),
    'cipher':frozenset({'meeting_observed','swamp_outcome_observed'}),
    'garond':frozenset({'swamp_outcome_received'}),
})
FLAGS=dict(native_verified=False,game_actions=False,quest_progress_changed=False)

class Valley:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer=observer
        self._epoch=self._serial=self._world=0
        self._scene=None
        self._node='garond'
        self._seen=set()

    def load(self, epoch, *, authority):
        if authority is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch,self._serial,self._world,self._scene,self._node=epoch,0,0,None,'garond'
        self._seen.clear()
        return True

    def observe(self, scope, zone, chapter, *, authority):
        if authority is not self._observer:
            return None
        actor,_,oldzone,_=SEATS[self._node]
        if not (type(scope) is Scope and scope.valid() and scope.actor==actor and zone==oldzone
                and type(chapter) is int and chapter==4 and scope.branch_epoch==self._epoch
                and scope.world_epoch>=self._world and scope.scene>self._serial):
            self._scene=None
            return None
        self._world,self._serial,self._scene=scope.world_epoch,scope.scene,scope
        return scope

    def evidence(self, scope, fact, *, authority):
        if (scope is None or scope is not self._scene or authority is not self._observer
                or type(fact) is not str or fact not in EVIDENCE[self._node] or fact in self._seen):
            return False
        if fact=='swamp_outcome_received' and 'swamp_outcome_observed' not in self._seen:
            return False
        if fact=='swamp_outcome_observed' and 'meeting_observed' not in self._seen:
            return False
        self._seen.add(fact)
        return True

    def ask(self, scope, player_words='Что дальше?'):
        if scope is None or scope is not self._scene:
            return dict(FLAGS,result='stale',facts=[],options=[])
        _,name,zone,reference=SEATS[self._node]
        seen=self._seen
        if (self._node=='cipher' and player_words=='Что ты видел сам?'
                and 'swamp_outcome_observed' in seen):
            result,line,opts='local_scope_only','Я могу отвечать только за то, что увидел здесь, у болота. За остальные места не скажу.',('garond',)
        elif player_words!='Что дальше?':
            result,line,opts='clarify','От твоих слов исход не меняется. Если нужен дальнейший ход, уточни вопрос.',()
        elif self._node=='garond':
            if 'swamp_outcome_received' in seen:
                result,line,opts='report_accepted','Я принял доклад о болоте. Если решишь поделиться им с Ориком, передай только то, что проверили здесь.',('oric',)
            elif 'swamp_outcome_observed' in seen:
                result,line,opts='needs_report','Сведения появились, но у меня доклад ещё не принят. Доложи, что произошло, без выводов об остальных драконах.',()
            else:
                result,line,opts='needs_evidence','Без проверенных сведений о результате не докладывай об успехе. У Орика есть разведка; с Биффом говори о найме отдельно.',('oric','biff')
        elif self._node=='oric':
            if 'swamp_report_shared' in seen:
                result,line,opts='new_recon','По болотной угрозе уже есть подтверждённый доклад. Разведчики отмечают охраняемую каменную крепость. Это зацепка, а не проверенная цель и не новый проход.',()
            elif 'swamp_outcome_received' in seen:
                result,line,opts='share_or_keep','Если есть проверенный доклад, я готов выслушать. Если сомневаешься, сперва уточни у того, кто был у болота.',('share_swamp_report','keep_swamp_report_local','cipher')
            elif 'scout_report_read' in seen:
                result,line,opts='scout_lead','Разведка сообщает, что в окрестностях замка появилось большое болото. Это причина проверить местность, а не доказательство исхода.',('cipher','garond')
            else:
                result,line,opts='needs_scout','Сначала нужно сверить, что действительно сообщила разведка. Не веду тебя туда на основании слуха.',('garond',)
        elif self._node=='biff':
            if 'hire_terms_observed' in seen:
                result,line,opts='paid_candidate','Мы обсудили оплату. Хочешь помощи — отдельно договоримся о найме. Пока я не нанят и не в твоём отряде.',('garond',)
            else:
                result,line,opts='ask_for_terms','За разговор о драконах я не пойду следом. Если нужна помощь, начни с условий найма.',('garond',)
        elif 'swamp_outcome_observed' in seen:
            result,line,opts='local_outcome','Здесь исход подтверждён. Если нужен общий доклад, возвращайся к Гаронду: за остальные цели я не отвечаю.',('garond',)
        elif 'meeting_observed' in seen:
            result,line,opts='local_support','Мы с Родом у болота. Сначала выясни местную обстановку; наш разговор не означает, что помощь уже оказана.',('garond',)
        else:
            result,line,opts='needs_meeting','Сначала нужно подтвердить встречу здесь. Мы с Родом не обещали помогать по пересказу.',('garond',)
        facts=context_slice(scope,scope,('speech',),(Fact(scope,'local.valley',Group.LOCAL,line),)).model_payload()
        return dict(FLAGS,result=result,text=line,actor=name,zone=zone,options=list(opts),facts=facts,
                    source=SOURCE+reference,source_kind='reconstructed_notr_not_live_nb')

    def follow(self, scope, option):
        if type(option) is not str or option not in self.ask(scope)['options']:
            return False
        if option=='share_swamp_report':
            self._seen.add('swamp_report_shared')
            return True
        if option=='keep_swamp_report_local':
            option='garond'
        self._scene,self._node=None,option
        return True

def walkthrough(path):
    auth=object(); b=Valley(auth); b.load(1,authority=auth)
    seq={
        'recon':(('garond',()),('oric',('scout_report_read',)),('cipher',('meeting_observed',))),
        'hire':(('garond',()),('biff',('hire_terms_observed',))),
        'report_pending':(('garond',()),('oric',('scout_report_read',)),
                          ('cipher',('meeting_observed','swamp_outcome_observed')),('garond',())),
        'report_accepted':(('garond',()),('oric',('scout_report_read',)),
                           ('cipher',('meeting_observed','swamp_outcome_observed')),
                           ('garond',('swamp_outcome_received',)),('oric',())),
    }['report_accepted' if path in ('report_kept_local','report_source_recheck') else path]
    if path=='report_kept_local':
        seq += (('garond',()),)
    if path=='report_source_recheck':
        seq += (('cipher',()),('garond',()),('oric',()))
    rows=[]
    for i,(actor,evidence) in enumerate(seq,1):
        turn=b.observe(Scope(1,i,i,actor),SEATS[actor][2],4,authority=auth)
        for event in evidence:
            if not b.evidence(turn,event,authority=auth): raise ValueError('invalid fixture trace')
        question='Что ты видел сам?' if path=='report_source_recheck' and i==6 else 'Что дальше?'
        rows.append(b.ask(turn,question))
        if i==len(seq) and path in ('report_accepted','report_source_recheck'):
            if not b.follow(turn,'share_swamp_report'): raise ValueError('report cannot be shared')
            rows.append(b.ask(turn))
        elif i<len(seq):
            option='keep_swamp_report_local' if path=='report_kept_local' and i==len(seq)-1 else seq[i][0]
            if not b.follow(turn,option): raise ValueError('invalid fixture transition')
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',choices=('recon','hire','report_pending','report_accepted','report_kept_local','report_source_recheck'),default='recon')
    print(json.dumps(walkthrough(p.parse_args().path),ensure_ascii=False))
