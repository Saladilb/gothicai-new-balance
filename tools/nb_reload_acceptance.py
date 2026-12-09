"""Playable-contract acceptance: reversible city geometry vs scoped parcel receipts."""
import argparse
from dataclasses import replace
import json

from nb_cavalorn_vatras_letter import Courier, PATH, VAT, CAV
from nb_ch1_road_network import FARM, ROAD, GATE, FARM_WORK, ESCORT, RoadNetwork
from nb_city_aide_route import AIDE, MARKER, SQUARE, QUAY, MARKET, CityAide
from nb_herb_errand import Errand
from nb_ordinary_aid import AIDS
from nb_scene_slice import Scope

FLAGS=dict(synthetic=True,native_verified=False,engine_changed=False,actual_save_loaded=False)
MODES=('confirmed','retry')

def must(ok,label):
    if not ok:
        raise RuntimeError(label)


def city(mode):
    auth=object()
    n=RoadNetwork(world='fixture-city',branch='branch',player='hero',authority=auth,start=FARM)
    q=Courier(road=n,authority=auth)
    def visit(place,rev):
        must(q.visit(q.snapshot,place,rev,authority=auth),'courier visit')
    def transfer(action,rev,wanted):
        t=q.reserve(q.snapshot,action,authority=auth)
        must(t is not None and q.receipt(q.snapshot,t,rev,outcome='committed',authority=auth).cue==wanted,
             'courier receipt')
    visit(PATH,2)
    must(q.observe_waymark(q.snapshot,3,authority=auth),'firsthand road clue')
    visit(CAV,4); offer=q.discuss_terms(q.snapshot)
    must(q.accept(q.snapshot,offer,agree=True),'courier accepted')
    transfer('take_sealed',5,'in_custody'); visit(PATH,6)
    must(n.observe(n.scope,FARM_WORK,2,authority=auth),'farm observation')
    must(n.visit(n.scope,ROAD,3,authority=auth) and n.visit(n.scope,GATE,4,authority=auth),'normal gate route')
    t=n.reserve_check(n.scope,'farm',authority=auth)
    must(t is not None and n.check_receipt(n.scope,t,5,admitted=True,authority=auth).code=='gate_admitted',
         'actual fixture gate receipt')
    visit(VAT,7); transfer('deliver_plus_waymark',8,'help_open')
    a=CityAide(courier=q,authority=auth)
    points=[]
    rev=8
    lifts=0
    def advance():
        nonlocal rev
        rev+=1
        return rev
    def mark(phase, receipt=None):
        opts=a.options(a.cursor)
        points.append(dict(phase=phase,scene=a.cursor.place[0],epoch=a.cursor.epoch,
                           reply=a.talk(a.cursor).code,shortcut_available=(a.cursor.place==MARKER and QUAY in opts),
                           ordinary_market_available=MARKET in opts,receipt=receipt,committed_lifts=lifts))
    def go(to):
        must(a.travel(a.cursor,to,advance(),authority=auth),'city travel '+to[0])
    def at_marker():
        go(AIDE); mark('before_fresh_aide')
        must(a.confirm_aide(a.cursor,advance(),authority=auth),'fresh aide')
        go(MARKER); mark('before_fresh_observation')
        must(a.observe_marker(a.cursor,advance(),source='firsthand',fallen=True,authority=auth),'marker observed')
    def apply(ticket,status,expected):
        nonlocal lifts
        verdict=a.lift_receipt(a.cursor,ticket,advance(),status=status,authority=auth).code
        must(verdict==expected,'unexpected lift receipt '+verdict)
        if verdict=='lifted':
            lifts+=1
        return verdict

    start=a.cursor
    must(start.place==SQUARE,'start at square')
    check=a.checkpoint(start,authority=auth)
    must(check is not None,'city checkpoint')
    mark('save_before_change'); at_marker()
    order=a.reserve_lift(a.cursor,authority=auth)
    must(order is not None,'initial reservation')
    mark('reserved_not_applied')
    if mode=='retry':
        mark('blocked_receipt',apply(order,'blocked','blocked'))
        order=a.reserve_lift(a.cursor,authority=auth)
        must(order is not None,'renewed after blocked')
    old=a.cursor
    mark('first_applied',apply(order,'committed','lifted'))
    duplicate=a.lift_receipt(a.cursor,order,rev+1,status='committed',authority=auth).code
    must(duplicate=='unmatched','duplicate lift replay')
    mark('duplicate_rejected',duplicate)
    go(QUAY); mark('first_quay')
    must(a.rollback(a.cursor,check,advance(),authority=auth),'load pre-action checkpoint')
    mark('restored_checkpoint')
    stale=a.lift_receipt(old,order,rev+1,status='committed',authority=auth).code
    must(stale=='unmatched','old scope replay')
    mark('stale_old_turn',stale)
    at_marker()
    fresh=a.reserve_lift(a.cursor,authority=auth)
    must(fresh is not None and fresh is not order,'fresh distinct reservation')
    stale=a.lift_receipt(a.cursor,order,rev+1,status='committed',authority=auth).code
    must(stale=='unmatched','old ticket at current scene')
    mark('stale_old_receipt',stale)
    mark('fresh_receipt_applied',apply(fresh,'committed','lifted'))
    go(QUAY); mark('second_quay')
    return dict(FLAGS,track='city',persistence='exact_fixture_checkpoint',points=points)


def errand(mode):
    auth=object(); b=Errand(auth); points=[]
    scope_index=0; epoch=0; slot='a'
    pickups={'a':0,'b':0}; deliveries={'a':0,'b':0}
    item=AIDS['sagitta'].yields
    def load(logical_save):
        nonlocal scope_index,epoch,slot
        epoch+=1; scope_index=0; slot=logical_save
        must(b.load(epoch,slot,authority=auth),'logical fixture binding')
    def enter(role):
        nonlocal scope_index
        scope_index+=1
        zone={'thekla':'onar_farm','sagitta':'healer_cave'}[role]
        return b.observe(Scope(epoch,scope_index,scope_index,role),zone,authority=auth)
    def mark(stage,scene,receipt=None):
        reply=b.ask(scene)
        points.append(dict(phase=stage,slot=slot,epoch=epoch,result=reply['result'],
                           options=reply.get('options',[]),receipt=receipt,
                           committed_pickups=pickups[slot],committed_deliveries=deliveries[slot]))
    def offer():
        t=enter('thekla')
        must(b.task_choice(t,True,authority=auth),'accept errand')
        s=enter('sagitta')
        offer=b.pickup_choice(s,True,authority=auth)
        must(offer is not None,'create parcel offer')
        return s,offer
    def pickup(scene,offer,expected):
        ok=b.pickup_receipt(scene,offer,outgoing=(),incoming=item,authority=auth)
        must(ok is expected,'unexpected pickup result')
        pickups[slot]+=int(ok)
        return ok
    def deliver(scene,parcel,expected):
        ok=b.delivery_receipt(scene,parcel,observed_item=item,authority=auth)
        must(ok is expected,'unexpected delivery result')
        deliveries[slot]+=int(ok)
        return ok

    load('a'); s,parcel=offer()
    mark('reserved_not_applied',s)
    if mode=='retry':
        saved_scene,old_offer=s,parcel
        load('a')
        mark('unconfirmed_reservation_lost',saved_scene,pickup(saved_scene,old_offer,False))
        s,parcel=offer()
        mark('stale_pickup_at_current_scene',s,pickup(s,old_offer,False))
    mark('picked_up',s,pickup(s,parcel,True))
    mark('pick_up_repeat_rejected',s,pickup(s,parcel,False))
    t=enter('thekla'); mark('before_delivery',t)
    mark('copy_rejected',t,deliver(t,replace(parcel),False))
    mark('delivered',t,deliver(t,parcel,True))
    mark('delivery_repeat_rejected',t,deliver(t,parcel,False))
    load('b'); foreign=enter('thekla')
    mark('foreign_slot_rejected',foreign,deliver(foreign,parcel,False))
    sb,parcel_b=offer()
    must(parcel_b is not parcel,'different logical save lineage')
    mark('foreign_new_parcel_only',sb,pickup(sb,parcel_b,True))
    tb=enter('thekla')
    mark('foreign_previous_lineage_still_rejected',tb,deliver(tb,parcel,False))
    load('a')
    mark('foreign_scope_stale',foreign,deliver(foreign,parcel,False))
    same=enter('thekla')
    mark('same_slot_still_delivered',same,deliver(same,parcel,False))
    s=enter('sagitta')
    must(b.pickup_choice(s,True,authority=auth) is None,'no replacement parcel')
    mark('no_duplicate_parcel',s)
    load('b'); tb=enter('thekla')
    mark('foreign_remains_undelivered',tb,deliver(tb,parcel,False))
    return dict(FLAGS,track='errand',persistence='committed_receipts_per_logical_save',points=points)


def gate(mode):
    """Use the inherited admission engine and report the matched receipt decisions."""
    auth = object()
    n = RoadNetwork(world='fixture-gate', branch='expiry-check', player='hero', authority=auth)
    must(n.observe(n.scope,FARM_WORK,2,authority=auth),'farm observation')
    must(n.visit(n.scope,ROAD,3,authority=auth),'visit road')
    must(n.observe(n.scope,ESCORT,6,authority=auth),'direct escort observed')
    must(n.visit(n.scope,GATE,7,authority=auth),'visit gate')
    points = []
    order = n.reserve_check(n.scope,'farm',authority=auth)
    must(order is not None,'reserve farm')
    def record(phase,ticket,serial):
        turn = n.check_receipt(n.scope,ticket,serial,admitted=True,authority=auth)
        points.append(dict(phase=phase,serial=serial,receipt=turn.code,
                           line=turn.line,admitted=n.admitted,
                           farm_reply=n.reply(n.scope,'farm').code,
                           escort_reply=n.reply(n.scope,'escort').code))
    if mode=='retry':
        record('late_farm',order,9)
        record('out_of_order_farm',order,8)
        escort = n.reserve_check(n.scope,'escort',authority=auth)
        record('fresh_escort',escort,10)
    else:
        record('in_window_farm',order,8)
    return dict(FLAGS,track='gate',mode=mode,points=points)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--track',choices=('all','city','errand','gate'),default='all')
    parser.add_argument('--mode',choices=MODES,default='confirmed')
    a=parser.parse_args()
    if a.track=='gate':
        print(json.dumps(gate(a.mode),ensure_ascii=False))
        return
    for name,run in [('city',city),('errand',errand)]:
        if a.track in ('all',name):
            print(json.dumps(run(a.mode),ensure_ascii=False))


if __name__=='__main__':
    main()
