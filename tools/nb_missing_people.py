"""Two distinct investigation leads in a source-informed read-only campaign fixture."""
import argparse
import json
from types import MappingProxyType
from nb_scene_slice import Fact, Group, Scope, context_slice

ROOT = ('https://github.com/VaanaCZ/gothic-2-addon-scripts/blob/d78aec9d5364c45b204f6f72edb56ea6b6399acb/'
        '_work/Data/Scripts/Content/Story/Dialoge/')
# Internal node IDs are not native game actions or quest identifiers.
NODES = MappingProxyType({
    'harbor': ('vatras','Ватрас','khorinis_temple','DIA_VLK_439_Vatras.d#L901-L956'),
    'farm': ('cord','Корд','onar_farm','DIA_SLD_805_Cord.d#L397-L442'),
    'witness': ('elvrich','Эльврих','bandit_forest','DIA_Addon_VLK_4302_Elvrich.d#L133-L211'),
    'camp': ('dexter','Декстер','mountain_camp','DIA_BDT_1060_Dexter.d#L108-L203'),
    'follow_lucia': ('elvrich','Эльврих','khorinis_workshops','DIA_Addon_VLK_4302_Elvrich.d#L284-L311'),
    'verify_destination': ('vatras','Ватрас','khorinis_temple','DIA_VLK_439_Vatras.d#L1036-L1067'),
    'report': ('vatras','Ватрас','khorinis_temple','DIA_VLK_439_Vatras.d#L958-L1098'),
})
PROOFS = MappingProxyType({
    'witness': frozenset({'elvrich_testimony'}),
    'camp': frozenset({'dexter_statement','raven_note_observed'}),
    'report': frozenset({'vatras_saw_note'}),
})
FLAGS = dict(native_verified=False, game_actions=False, quest_progress_changed=False)

class Investigation:
    def __init__(self, observer):
        if observer is None:
            raise ValueError('observer required')
        self._observer = observer
        self._epoch = self._serial = self._world = 0
        self._node = 'harbor'
        self._turn = None
        self._seen = set()

    def load(self, epoch, *, authority):
        if authority is not self._observer or type(epoch) is not int or not self._epoch < epoch <= 2**63-1:
            return False
        self._epoch, self._serial, self._world = epoch, 0, 0
        self._node, self._turn = 'harbor', None
        self._seen.clear()
        return True

    def observe(self, scope, zone, *, authority):
        if authority is not self._observer:
            return None
        actor, _, expected, _ = NODES[self._node]
        if not (type(scope) is Scope and scope.valid() and scope.actor==actor and zone==expected
                and scope.branch_epoch==self._epoch and scope.world_epoch>=self._world
                and scope.scene>self._serial):
            self._turn = None
            return None
        self._serial,self._world,self._turn=scope.scene,scope.world_epoch,scope
        return scope

    def evidence(self, turn, fact, *, authority):
        if (authority is not self._observer or turn is None or turn is not self._turn
                or type(fact) is not str or fact not in PROOFS.get(self._node,()) or fact in self._seen):
            return False
        if fact == 'vatras_saw_note' and 'raven_note_observed' not in self._seen:
            return False
        self._seen.add(fact)
        return True

    def inspect(self, turn):
        if turn is None or turn is not self._turn:
            return dict(FLAGS, text=None, options=[], result='stale', facts=[])
        _, npc, zone, ref = NODES[self._node]
        if self._node == 'harbor':
            line, options = 'Не все пропавшие видели одно и то же. Выясни, с кем можно поговорить.', ('witness','farm')
        elif self._node == 'farm':
            line, options = 'Ищу Патрика. О Декстере спроси в горном лагере; за судьбу других людей я не отвечаю.', ('camp',)
        elif self._node == 'witness':
            if 'elvrich_testimony' in self._seen:
                line, options = 'Нас с Люсией схватили у места встречи. Где она сейчас и что с остальными, я не знаю.', ('report',)
            else:
                line, options = 'Без разговора с очевидцем от моего имени ничего не докладывай.', ()
        elif self._node == 'camp':
            if 'raven_note_observed' in self._seen:
                line, options = 'Бумага из лагеря действительно осмотрена. Можно отдельно предъявить её Ватрасу.', ('report',)
            elif 'dexter_statement' in self._seen:
                line, options = 'Ты слышал слова Декстера. Они дают зацепку, но не заменяют бумагу.', ('report',)
            else:
                line, options = 'До разговора нельзя приписывать Декстеру признание.', ()
        elif self._node == 'follow_lucia':
            line, options = 'Она ушла не одна. Я видел, как её увели к лесу за двором Секоба. Дальше сам не видел.', ()
        elif self._node == 'verify_destination':
            line, options = 'Сверим, кому был адресован приказ и куда повели людей. Вернулись ли они, нужно проверять отдельно.', ()
        elif {'vatras_saw_note','elvrich_testimony'} <= self._seen:
            line = ('По словам Эльвриха можно заняться следом Люсии. Бумагу я тоже видел: куда она ведёт, проверим отдельно. '
                    'Ни то, ни другое ещё не говорит, что стало со всеми пропавшими.')
            # The eyewitness and the presented document independently support their own next conversation.
            options = ('verify_destination','follow_lucia','farm')
        elif 'vatras_saw_note' in self._seen:
            line, options = 'Я видел бумагу. Теперь можем проверить, куда она ведёт; это ещё не значит, что люди вернулись.', ('verify_destination',)
        elif 'elvrich_testimony' in self._seen:
            # Holding an unrelated, unpresented paper must not hide an already supported lead.
            line, options = 'Это рассказ одного спасшегося. Дальше можно искать след Люсии; судьба всех остальных не доказана.', ('follow_lucia','farm')
        elif 'raven_note_observed' in self._seen:
            line, options = 'Бумагу я не видел. Если хочешь о ней поговорить, покажи, что в ней.', ()
        elif 'dexter_statement' in self._seen:
            line, options = 'Слова Декстера стоит проверить независимо. Поищи очевидца или вернись за документом.', ('witness','camp')
        else:
            line, options = 'У меня пока нет подтверждённых сведений о пропавших.', ()
        facts = context_slice(turn,turn,('speech',),(Fact(turn,'local.investigation',Group.LOCAL,line),)).model_payload()
        return dict(FLAGS, result='scene', node=self._node, actor=npc, zone=zone, save_epoch=self._epoch,
                    text=line, options=list(options), facts=facts,
                    source=ROOT+ref, source_kind='reconstructed_notr_not_live_nb')

    def advance(self, turn, chosen):
        """A player option navigates this fixture only; it cannot manufacture proof."""
        available=self.inspect(turn)['options']
        if chosen not in available or chosen not in NODES:
            return False
        self._node,self._turn=chosen,None
        return True

def plan(path):
    if path == 'witness':
        return (('harbor',()),('witness',('elvrich_testimony',)),('report',()),('follow_lucia',()))
    if path in ('statement','document','unpresented'):
        note = () if path=='statement' else ('raven_note_observed',)
        shown = ('vatras_saw_note',) if path=='document' else ()
        return (('harbor',()),('farm',()),('camp',('dexter_statement',*note)),('report',shown),
                *((('verify_destination',()),) if shown else ()))
    if path in ('mixed-private','mixed-lucia','mixed-document'):
        return (('harbor',()),('farm',()),('camp',('dexter_statement',)),('report',()),
                ('witness',('elvrich_testimony',)),('report',()),('farm',()),
                ('camp',('raven_note_observed',)),
                ('report', () if path=='mixed-private' else ('vatras_saw_note',)),
                ('verify_destination' if path=='mixed-document' else 'follow_lucia',()))
    raise ValueError('unknown branch')


def walkthrough(path):
    auth = object()
    g = Investigation(auth)
    if not g.load(1,authority=auth):
        raise RuntimeError('invalid fixture setup')
    seq = plan(path)
    rows = []
    for i, (node,events) in enumerate(seq,1):
        actor,_,zone,_ = NODES[node]
        turn = g.observe(Scope(1,i,i,actor),zone,authority=auth)
        if turn is None:
            raise RuntimeError('invalid fixture scene')
        for event in events:
            if not g.evidence(turn,event,authority=auth):
                raise RuntimeError('invalid fixture evidence')
        rows.append(g.inspect(turn))
        if i<len(seq) and not g.advance(turn,seq[i][0]):
            raise RuntimeError('invalid fixture transition: '+node+' → '+seq[i][0])
    return rows


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--path',choices=('witness','statement','document','unpresented',
                                    'mixed-private','mixed-lucia','mixed-document'),required=True)
    arg = p.parse_args()
    print(json.dumps(walkthrough(arg.path),ensure_ascii=False))
