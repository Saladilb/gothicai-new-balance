"""CLI: local choices before the shared, byte-exact dialogue wire."""
import argparse
import json
import sys

from nb_pirate_cache_choice import CacheCase, SEATS, Scope, must
from nb_scene_dialogue_wire import RecordingStub, dialogue

STATES=('refused','samuel','samuel_topic','hearsay','private','shown','entries','closed','return','reload')

def demo(state, stub, *, words=''):
    auth=object(); b=CacheCase(auth); must(b.load(1,observer=auth))
    def go(actor,serial,epoch=1):
        turn=Scope(epoch,serial,serial,actor)
        must(b.observe(turn,SEATS[actor],2,observer=auth))
        return turn
    if state in {'samuel','samuel_topic'}:
        topic='ask_what_was_heard' if state=='samuel_topic' else None
        return dialogue(b,go('samuel',1),stub,topic=topic)
    if state in {'hearsay','private','shown','entries','closed','return','reload'}:
        b.talk(go('samuel',1),'ask_for_lead')
    if state in {'private','shown','entries','closed','return','reload'}:
        must(b.observe_ledger(go('cache',2),observer=auth))
    f=go('francis',3)
    if state=='private':
        must(b.talk(f,'keep_private',player_words=words)['code']=='withheld')
    elif state=='hearsay':
        must(b.talk(f,'repeat_hint',player_words=words)['code']=='rumor_is_not_evidence')
    elif state in {'shown','entries','closed','return','reload'}:
        must(b.talk(f,'show_ledger',player_words=words)['code']=='ledger_in_view')
    else:
        b.talk(f,player_words=words)
    if state=='closed':
        b.talk(f,'leave_without_agreement')
    if state=='return':
        go('samuel',4)
        f=go('francis',5)  # fresh current conversation; observation remains private
    if state=='reload':
        must(b.load(2,observer=auth))  # deliberately try previous handle
    return dialogue(b,f,stub,topic='ask_about_entries' if state=='entries' else None)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state',choices=STATES,required=True)
    p.add_argument('--wire',action='store_true')
    p.add_argument('--say',default='',help='raw local player words; not a menu action or wire field')
    a=p.parse_args()
    stub=RecordingStub()
    result=demo(a.state,stub,words=a.say)
    if a.wire:
        for body in stub.payloads:
            sys.stdout.buffer.write(body)
    else:
        print(json.dumps({'reply':result,'stub_requests':len(stub.payloads)},ensure_ascii=False))


if __name__=='__main__':
    main()
