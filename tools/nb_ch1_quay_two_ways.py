"""One joined chapter-one fixture, two verified paths to the same quay."""
import argparse
from dataclasses import replace
import json

from nb_cavalorn_vatras_letter import CAV, PATH, VAT, Courier
from nb_ch1_road_network import FARM, ROAD, GATE, FARM_WORK, RoadNetwork
from nb_city_aide_route import AIDE, MARKER, SQUARE, MARKET, QUAY, CityAide

PATHS = ('help', 'ordinary', 'deliver_only')
AREAS = {SQUARE:'городская площадь', AIDE:'проектная сцена помощника',
         MARKER:'проектная сцена указателя', MARKET:'рынок', QUAY:'пристань'}
FLAGS = dict(native_verified=False,engine_changed=False,game_actions=False,live_ready=False)
BASIS = ('fixture_only', 'chapter_1', 'same_bound_hosts_per_run', 'fresh_independent_input_per_variant')


def need(ok, what):
    if not ok:
        raise RuntimeError(what)


def replay(path):
    if path not in PATHS:
        raise ValueError('unknown branch')
    auth = object()
    road = RoadNetwork(world='ch1-only-offline',branch='same-initial-snapshot',player='hero',
                       authority=auth,start=FARM)
    q = Courier(road=road,authority=auth)
    marks = []

    def step(stage,code,text):
        marks.append(dict(stage=stage,result=code,text=text,scope='fixture_only'))

    def hand(action,serial,expect):
        ticket=q.reserve(q.snapshot,action,authority=auth)
        need(ticket is not None,action)
        turn=q.receipt(q.snapshot,ticket,serial,outcome='committed',authority=auth)
        need(turn.cue==expect,action)
        step(action,turn.cue,turn.line)

    need(q.snapshot.place==CAV,'opening scene')
    offer=q.discuss_terms(q.snapshot)
    need(offer is not None,'courier offers real choice')
    accept=path!='ordinary'
    need(q.accept(q.snapshot,offer,agree=accept) is accept,'explicit route choice')
    step('player_choice','accept' if accept else 'decline',
         'Взять добровольное поручение.' if accept else 'Вежливо отказаться от поручения.')
    if accept:
        hand('take_sealed',2,'in_custody')
    need(q.visit(q.snapshot,PATH,3,authority=auth),'courier route reaches own path')
    need(q.observe_waymark(q.snapshot,4,authority=auth),'same firsthand observation in both runs')
    step('road_observation','same_firsthand','В обеих пробах стенд независимо подтвердил один и тот же дорожный факт.')

    need(road.observe(road.scope,FARM_WORK,2,authority=auth),'farm receipt')
    need(road.visit(road.scope,ROAD,3,authority=auth),'road visit')
    need(road.visit(road.scope,GATE,4,authority=auth),'gate visit')
    need(not q.visit(q.snapshot,VAT,6,authority=auth),'square without gate receipt')
    check=road.reserve_check(road.scope,'farm',authority=auth)
    need(check is not None,'admission ticket')
    gate=road.check_receipt(road.scope,check,5,admitted=True,authority=auth)
    need(gate.code=='gate_admitted','admission proof')
    step('ordinary_gate',gate.code,gate.line)
    need(q.visit(q.snapshot,VAT,6,authority=auth),'reach same square with gate proof')
    stamp=q.city_access(auth)
    need(stamp is not None and stamp[1] is road.admission(auth),'same authoritative gate event')
    if path=='help':
        hand('deliver_plus_waymark',7,'help_open')
    elif path=='deliver_only':
        hand('deliver',7,'delivered')
    else:
        need(q.reserve(q.snapshot,'deliver_plus_waymark',authority=auth) is None,'unaccepted handoff denied')
        turn=q.talk(q.snapshot)
        step('vatras',turn.cue,turn.line)
    c=CityAide(courier=q,authority=auth)
    need(c.cursor.place==SQUARE,'same city fixture starts at square')
    offered=c.options(c.cursor)
    need(MARKET in offered,'market remains possible regardless of help')
    need((AIDE in offered)==(path=='help'),'different practical options required')
    step('other_npc_next_step','aide_and_market' if AIDE in offered else 'market_only',
         'У Ватраса есть проектная помощь, а рынок остался.'
         if path=='help' else 'Дополнительная помощь недоступна; обычный рынок остался.')
    stages=[]
    def travel(place,rev):
        need(place in c.options(c.cursor), 'no identified practical option')
        need(c.travel(c.cursor,place,rev,authority=auth),'fixture rejected selected next move')
        stages.append(AREAS[place])
        step('move',place[0],AREAS[place])

    if path=='help':
        travel(AIDE,8)
        need(not c.travel(c.cursor,MARKER,9,authority=auth),'unseen aide allowed continuation')
        need(c.confirm_aide(c.cursor,9,authority=auth),'aide observation')
        travel(MARKER,10)
        need(not c.observe_marker(c.cursor,11,source='hearsay',fallen=True,authority=auth),'hearsay accepted')
        need(c.observe_marker(c.cursor,11,source='firsthand',fallen=True,authority=auth),'local observation')
        need(QUAY not in c.options(c.cursor),'blocked path advertised')
        t=c.reserve_lift(c.cursor,authority=auth)
        need(t is not None,'local help action')
        need(c.lift_receipt(c.cursor,replace(t),12,status='committed',authority=auth).code=='unmatched',
             'untrusted copy opened path')
        result=c.lift_receipt(c.cursor,t,12,status='committed',authority=auth)
        need(result.code=='lifted','current help receipt')
        step('fixture_action',result.code,result.line)
        travel(QUAY,13)
    else:
        need(not c.travel(c.cursor,AIDE,8,authority=auth),'unearned aide move')
        travel(MARKET,8)
        travel(QUAY,9)
    end=c.talk(c.cursor)
    need(c.cursor.place==QUAY and end.code=='reached_quay','no terminal proof')
    step('terminal',end.code,end.line)
    return dict(FLAGS,path=path,basis=BASIS,route=stages,reached=end.code,
                gate=gate.code,aide_available=AIDE in offered,ordinary_available=MARKET in offered,
                firsthand_had=True,letter_delivered=q.outcome.received==1,
                rev_at_quay=c.cursor.serial,checkpoints=marks)


def main():
    parser=argparse.ArgumentParser(description='Два пути в одном связном офлайн-снимке главы 1.')
    parser.add_argument('--path',choices=('compare',*PATHS),default='compare')
    parser.add_argument('--json',action='store_true')
    ns=parser.parse_args()
    traces=[replay(k) for k in (('help','ordinary') if ns.path=='compare' else (ns.path,))]
    if ns.json:
        print(json.dumps(traces,ensure_ascii=False))
        return
    print('Глава 1: путь к пристани. Только синтетическая связка, не карта New Balance.')
    for trace in traces:
        print(f"\n{trace['checkpoints'][0]['text']}")
        for event in trace['checkpoints'][1:]:
            print(event['text'])


if __name__=='__main__':
    main()
