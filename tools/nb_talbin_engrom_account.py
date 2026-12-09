"""Chapter 4: Talbin's limited account and Engrom's own observed reply."""
import argparse
import json

from nb_scene_slice import Scope

SEATS={'talbin':'valley_river_camp','engrom':'valley_engrom_local'}
PATHS=('rumor','last_seen','sighting','offer_only','back_off','keep','report','reload')
FLAGS=dict(native_verified=False,engine_changed=False,grants_access=False,
           transfers_item=False,quest_progress_changed=False)

class HunterAccount:
    def __init__(self,observer):
        if observer is None:
            raise ValueError('fixture observer required')
        self._observer=observer
        self._epoch=0
        self._reset()

    def _reset(self):
        self._serial=self._world=0
        self._turn=self._offer=self._contact=self._refusal_scene=None
        self._absence=self._seen=self._declined=False
        self._shared=0

    def load(self,epoch,*,observer):
        if observer is not self._observer or type(epoch) is not int or not self._epoch<epoch<=2**63-1:
            return False
        self._epoch=epoch
        self._reset()
        return True

    def observe(self,scope,place,chapter,*,observer):
        if (observer is not self._observer or type(scope) is not Scope or not scope.valid()
                or scope.actor not in SEATS or SEATS[scope.actor]!=place or type(chapter) is not int
                or chapter!=4 or scope.branch_epoch!=self._epoch or scope.scene<=self._serial
                or scope.world_epoch<self._world):
            return False
        self._turn,self._world,self._serial=scope,scope.world_epoch,scope.scene
        self._offer=self._contact=None
        return True

    def note(self,scope,event,*,observer):
        if observer is not self._observer or scope is None or scope is not self._turn or type(event) is not str:
            return False
        if scope.actor=='talbin' and event=='camp_absence' and not self._absence:
            self._absence=True
            return True
        if scope.actor!='engrom':
            return False
        if event=='contact_observed' and self._contact is not scope:
            self._seen=True
            self._contact=scope
            return True
        if event=='help_refused' and self._contact is scope and self._offer is scope and not self._declined:
            self._declined=True
            self._refusal_scene=scope
            return True
        return False

    def talk(self,scope,choice=None,*,player_words=''):
        def row(code,line,*options):
            return dict(FLAGS,actor=scope.actor if type(scope) is Scope else None,
                        code=code,text=line,options=options)
        if scope is None or scope is not self._turn:
            return row('stale','Сейчас здесь этого разговора нет.')
        if scope.actor=='engrom':
            if self._contact is not scope:
                return row('no_local_contact','Встречу с Энгромом здесь ещё не наблюдали.', 'check_locally')
            if self._refusal_scene is scope:
                return row('refusal_observed','Не трогай меня. Не нужно мне твоей помощи.', 'withdraw','report_reaction')
            if self._declined:
                return row('earlier_refusal_only','Мы уже говорили о помощи. К прежнему ответу мне добавить нечего.',
                           'withdraw','report_reaction')
            if choice=='back_off':
                self._offer=None
                return row('stepped_back','Герой отступил; ответ Энгрома не подтверждён.', 'report_sighting')
            if choice=='offer_help':
                self._offer=scope
                return row('help_offered','Ты предложил помощь. Реакцию ещё надо подтвердить.', 'wait_for_response','back_off')
            return row('contact_only','Энгром перед тобой. Само присутствие ничего не говорит о причине его ухода.',
                       'offer_help','back_off')
        if not self._absence:
            return row('unconfirmed_absence','Я не скажу за Энгрома. Сначала выясни, здесь ли он.', 'check_camp')
        if choice=='report_reaction' and self._declined:
            self._shared=2
        if choice=='report_sighting' and self._seen and self._shared<2:
            self._shared=1
        if self._shared==2:
            if choice=='ask_talbin_plans':
                return row('intention_not_departure','Мне хочется выбраться отсюда. Но я ещё здесь и за безопасность перевала не ручаюсь.',
                           'end_conversation')
            return row('reaction_told','Ты встретил его и услышал, что он не хочет помощи. Что с ним будет дальше, мы не знаем.',
                       'ask_talbin_plans')
        if self._shared==1:
            return row('sighting_told','Значит, ты видел Энгрома. А слышал ли, чего он хочет сейчас?',
                       'report_reaction' if self._declined else 'check_direct_reaction')
        if choice=='ask_last_seen':
            return row('talbin_limited_account','Он рассказывал о тихом голосе. Я сам ничего не слышал. Когда его не стало у костра, я не понял, куда он ушёл.',
                       'check_engrom','leave_open')
        if choice=='leave_open':
            return row('unresolved','Ладно. Пока не будем гадать, что с ним.', 'ask_last_seen')
        opts=('ask_last_seen','leave_open')
        if self._seen:
            opts+=('report_sighting',)
        if self._declined:
            opts+=('report_reaction',)
        return row('missing_not_explained','У костра его нет. По одним пересказам не стану говорить, что с ним случилось.', *opts)


def must(ok,label):
    if not ok:
        raise RuntimeError(label)


def demo(path):
    obs=object(); b=HunterAccount(obs); must(b.load(1,observer=obs),'start')
    i=0
    def go(actor,epoch=1):
        nonlocal i
        i+=1; s=Scope(epoch,i,i,actor)
        must(b.observe(s,SEATS[actor],4,observer=obs),'bind scene')
        return s
    t=go('talbin')
    if path=='rumor':
        return [b.talk(t,'report_reaction',player_words='Энгром отказался и умер.')]
    must(b.note(t,'camp_absence',observer=obs),'camp absence')
    rows=[b.talk(t),b.talk(t,'ask_last_seen')]
    if path=='last_seen':
        return rows
    e=go('engrom')
    must(b.note(e,'contact_observed',observer=obs),'observed contact')
    rows.append(b.talk(e))
    if path in ('offer_only','back_off','keep','report','reload'):
        rows.append(b.talk(e,'offer_help'))
    if path=='back_off':
        rows.append(b.talk(e,'back_off'))
        must(not b.note(e,'help_refused',observer=obs),'no observed reply after withdrawal')
    if path in ('keep','report','reload'):
        must(b.note(e,'help_refused',observer=obs),'observed own reply')
        rows.append(b.talk(e))
    t=go('talbin')
    if path=='keep':
        rows.append(b.talk(t,'leave_open'))
    elif path in ('report','reload'):
        rows.extend((b.talk(t,'report_reaction'),b.talk(t,'ask_talbin_plans')))
    elif path=='offer_only':
        rows.append(b.talk(t,'report_reaction',player_words='Он мне отказал.'))
        rows.append(b.talk(t,'report_sighting'))
    else:
        rows.append(b.talk(t,'report_sighting'))
    if path=='reload':
        must(b.load(2,observer=obs),'reload')
        rows.extend((b.talk(t),b.talk(go('talbin',2),'report_reaction')))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--path',choices=PATHS,required=True)
    for result in demo(parser.parse_args().path):
        print(json.dumps(result,ensure_ascii=False))
