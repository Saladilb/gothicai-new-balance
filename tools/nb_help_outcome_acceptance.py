"""One real fixture acceptance for three very different existing forms of help."""
import argparse
import json

from nb_herb_errand import Errand
from nb_ordinary_aid import AIDS
from nb_pedro_escort_choice import Escort, SEATS as ISLAND
from nb_scene_slice import Scope
from nb_talbin_engrom_account import HunterAccount, SEATS as VALLEY

FLAGS = dict(native_verified=False,engine_changed=False,game_actions=False,shared_save=False)
NAMES = {'herb':'Текла и Сагитта: поручение и доставка',
         'valley':'Энгром и Тальбин: отказ и его пересказ',
         'island':'Педро и Гирион: согласие помочь и присутствие'}


def check(condition,label):
    if not condition:
        raise RuntimeError(label)


def point(stage,row,expected):
    code = row.get('code',row.get('result'))
    check(code==expected, f'{stage}: expected {expected}, got {code}')
    check(row['native_verified'] is False,stage)
    return dict(stage=stage,result=code,text=row.get('text'),options=list(row.get('options',[])))


def herb():
    observer=object()
    b=Errand(observer)
    check(b.load(1,'herb-private',authority=observer),'load errand')
    def at(actor,i,epoch=1):
        spot='onar_farm' if actor=='thekla' else 'healer_cave'
        return b.observe(Scope(epoch,i,i,actor),spot,authority=observer)
    t=at('thekla',1)
    check(b.task_choice(t,False,authority=observer),'decline errand')
    take=at('sagitta',2)
    check(b.pickup_choice(take,True,authority=observer) is None,'decline bypassed')
    rows=[point('declined',b.ask(take),'no_local_errand')]
    t=at('thekla',3)
    check(b.task_choice(t,True,authority=observer),'accept errand')
    take=at('sagitta',4)
    offered=b.pickup_choice(take,True,authority=observer)
    item=AIDS['sagitta'].yields
    check(not b.pickup_receipt(take,offered,outgoing=(),incoming=item,authority=object()),'foreign observer')
    check(b.pickup_receipt(take,offered,outgoing=(),incoming=item,authority=observer),'actual pickup')
    check(not b.delivery_receipt(take,offered,observed_item=item,authority=observer),'wrong receiver')
    out=at('thekla',5)
    rows.append(point('pickup_not_delivery',b.ask(out),'parcel_not_delivered'))
    check(b.delivery_receipt(out,offered,observed_item=item,authority=observer),'delivery missed')
    check(not b.delivery_receipt(out,offered,observed_item=item,authority=observer),'duplicate delivery')
    rows.append(point('delivered_once',b.ask(out),'help_acknowledged'))
    check(b.load(2,'other-herb-save',authority=observer),'load other errand fixture')
    other=at('thekla',1,2)
    check(not b.delivery_receipt(other,offered,observed_item=item,authority=observer),'foreign save')
    rows.append(point('other_snapshot',b.ask(other),'ordinary_conversation'))
    return rows


def valley():
    observer=object()
    b=HunterAccount(observer)
    check(b.load(1,observer=observer),'load hunters')
    def at(actor,i):
        t=Scope(1,i,i,actor)
        check(b.observe(t,VALLEY[actor],4,observer=observer),'hunter scene')
        return t
    t=at('talbin',1)
    check(b.note(t,'camp_absence',observer=observer),'absence')
    first=at('engrom',2)
    check(b.note(first,'contact_observed',observer=observer),'contact')
    b.talk(first,'offer_help')
    rows=[point('withdrew_offer',b.talk(first,'back_off'),'stepped_back')]
    check(not b.note(first,'help_refused',observer=observer),'withdrawal is not his refusal')
    b.talk(first,'offer_help')
    check(not b.note(first,'help_refused',observer=object()),'foreign observer')
    check(b.note(first,'help_refused',observer=observer),'no reply recorded')
    rows.append(point('observed_current_reply',b.talk(first),'refusal_observed'))
    new=at('engrom',3)
    check(b.note(new,'contact_observed',observer=observer),'new contact')
    rows.append(point('return_no_new_reply',b.talk(new),'earlier_refusal_only'))
    check(not b.note(first,'help_refused',observer=observer),'old turn could replay')
    t=at('talbin',4)
    check(not b.note(t,'help_refused',observer=observer),'wrong owner for Engrom response')
    rows.append(point('past_observation_recounted',b.talk(t,'report_reaction'),'reaction_told'))
    rows.append(point('plans_not_escort',b.talk(t,'ask_talbin_plans'),'intention_not_departure'))
    return rows


def island():
    observer=object()
    b=Escort(observer)
    check(b.load(1,observer=observer),'load Pedro')
    def at(actor,i):
        t=Scope(1,i,i,actor)
        check(b.observe(t,ISLAND[actor],6,observer=observer),'island scene')
        return t
    c=at('pedro_cell',1)
    b.say(c,'ask_terms')
    b.say(c,'leave_for_now')
    p=at('pedro_ship',2)
    check(not b.note(p,'pedro_near_ship',observer=observer),'no offer, no local result')
    rows=[point('refusal_to_commit',b.say(p,'ask_hall'),'no_local_presence')]
    c=at('pedro_cell',3)
    b.say(c,'ask_terms')
    b.say(c,'offer_escort')
    g=at('girion',4)
    check(not b.note(g,'pedro_near_ship',observer=observer),'Girion is wrong actor for Pedro presence')
    rows.append(point('girion_no_witness',b.say(g,'ask_where_seen'),'girion_unseen'))
    p=at('pedro_ship',5)
    check(not b.note(p,'pedro_near_ship',observer=object()),'foreign observer')
    check(b.note(p,'pedro_near_ship',observer=observer),'Pedro at ship')
    rows.append(point('own_limited_knowledge',b.say(p,'ask_hall'),'firsthand_hall_partial'))
    g=at('girion',6)
    rows.append(point('no_automatic_sharing',b.say(g,'ask_where_seen'),'girion_unseen'))
    check(b.note(g,'girion_saw_pedro',observer=observer),'Girion local witness')
    rows.append(point('local_sighting_only',b.say(g,'ask_where_seen'),'sighting_only'))
    return rows


SCENES = {'herb':herb,'valley':valley,'island':island}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene',choices=('all',*SCENES),default='all')
    parser.add_argument('--json',action='store_true')
    ns=parser.parse_args()
    hosts=SCENES if ns.scene=='all' else (ns.scene,)
    rows=[dict(FLAGS,scene=key,name=NAMES[key],points=SCENES[key]()) for key in hosts]
    if ns.json:
        print(json.dumps(rows,ensure_ascii=False))
        return
    print('Три независимых офлайн-проверки. Не действия игры.')
    for row in rows:
        print(f"\n{row['name']}")
        for event in row['points']:
            print(event['text'])


if __name__=='__main__':
    main()
