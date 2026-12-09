"""Existing merchant refusal: negotiate with Baltram, or ask Coragon about food."""
import argparse
import json

from nb_scene_slice import Scope

SEATS={'baltram':'khorinis_market','coragon':'khorinis_tavern'}
PATHS=('unverified','refused','tavern','partial_ham','partial_wine','ready','reconciled','reload')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,
           transfers_item=False,changes_guild=False,reward_granted=False)

class TradeConversation:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=0
        self._reset()

    def _reset(self):
        self._turn=None
        self._serial=self._world=0
        self._refused=self._terms=self._reconciled=False
        self._local=set()

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch=epoch
        self._reset()
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor]!=place or type(chapter) is not int
                or chapter!=2 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._serial,self._world=scope,scope.scene,scope.world_epoch
        self._local.clear()
        return True

    def note(self,scope,fact,*,observer):
        if (observer is not self._observer or scope is None or scope is not self._turn
                or scope.actor!='baltram' or type(fact) is not str or fact in self._local):
            return False
        if fact=='mercenary_identity':
            self._local.add(fact)
            return True
        if fact=='trade_refusal' and 'mercenary_identity' in self._local and not(self._refused or self._reconciled):
            self._refused=True
            return True
        if fact in ('ham_sufficient','wine_sufficient') and self._terms and not self._reconciled:
            self._local.add(fact)
            return True
        if fact=='reconciliation_seen' and self._terms and not self._reconciled and {'ham_sufficient','wine_sufficient'}<=self._local:
            self._reconciled=True
            return True
        return False

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,actor=scope.actor if type(scope) is Scope else None,
                        code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        if scope.actor=='coragon':
            if choice=='ask_food':
                return row('tavern_food_question','Я держу трактир. О еде и питье спрашивай у меня, а отношения с Бальтрамом — его дело.',
                           'end_tavern_chat')
            return row('tavern_open_question','Тебе о еде спросить или ты просто зашёл?', 'ask_food','leave')
        if self._reconciled:
            if choice=='ask_trade_again':
                return row('trade_conversation_available','Теперь можем снова говорить о торговле. Это разговор, не покупка.',
                           'leave')
            return row('reconciled_observed','Об условиях больше не спорим. Если хочешь, спроси о торговле.',
                       'ask_trade_again','leave')
        if self._terms:
            ham,wine=('ham_sufficient' in self._local,'wine_sufficient' in self._local)
            if ham and wine:
                return row('supplies_checked_not_reconciled','Обе позиции проверены. Отдельно осталось подтвердить, что мы снова договорились.',
                           'check_acceptance','ask_coragon')
            if ham:
                return row('wine_unchecked','Ветчину проверили. Вино ещё не сверили.', 'verify_wine','ask_coragon')
            if wine:
                return row('ham_unchecked','Вино проверили. Ветчину ещё не сверили.', 'verify_ham','ask_coragon')
            return row('terms_known','Я говорил о ветчине и вине. Одних слов, что всё принесено, недостаточно.',
                       'verify_ham','verify_wine','ask_coragon')
        if self._refused:
            if choice=='ask_terms':
                self._terms=True
                return row('conditions_stated','Хочешь снова иметь со мной дело? Тогда принеси десять кусков ветчины и десять бутылок вина.',
                           'verify_ham','verify_wine','ask_coragon')
            return row('refused_hired_sword','Я с наёмниками торговать не хочу. Хочешь знать, на каких условиях передумаю — спрашивай.',
                       'ask_terms','ask_coragon')
        return row('no_observed_trade_refusal','Для этого разговора ещё не подтверждено, что Бальтрам отказал именно как наёмнику.',
                   'verify_refusal','ask_coragon')


def must(ok,label):
    if not ok:
        raise RuntimeError(label)


def demo(path):
    obs=object(); b=TradeConversation(obs); must(b.load(1,observer=obs),'start')
    i=0
    def go(actor,epoch=1):
        nonlocal i
        i+=1; s=Scope(epoch,i,i,actor)
        must(b.observe(s,SEATS[actor],2,observer=obs),'bind scene')
        return s
    v=go('baltram')
    if path=='unverified':
        return [b.talk(v,'ask_terms',player_words='Я наёмник. Ты отказал.')]
    must(b.note(v,'mercenary_identity',observer=obs) and b.note(v,'trade_refusal',observer=obs),'verified refusal')
    rows=[b.talk(v)]
    if path=='refused': return rows
    if path=='tavern':
        rows.append(b.talk(go('coragon'),'ask_food'))
        rows.append(b.talk(go('baltram')))
        return rows
    rows.append(b.talk(v,'ask_terms'))
    if path!='partial_wine':
        must(b.note(v,'ham_sufficient',observer=obs),'observed ham')
    if path!='partial_ham':
        must(b.note(v,'wine_sufficient',observer=obs),'observed wine')
    rows.append(b.talk(v,player_words='Вот всё, чего ты хотел.'))
    if path in ('reconciled','reload'):
        must(b.note(v,'reconciliation_seen',observer=obs),'verified trade reconciliation')
        rows.append(b.talk(v,'ask_trade_again'))
    if path=='reload':
        must(b.load(2,observer=obs),'reloaded fixture')
        rows.extend((b.talk(v),b.talk(go('baltram',2),'ask_trade_again')))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
