"""Common local wire builder for two existing dialogue benches; no external model."""
import argparse
from hashlib import sha256
import json
import sys

from nb_city_masters_account import Account, SEATS as CITY, Visit
from nb_bennet_release import Release, SEATS as RELEASE, Scope
from nb_pirate_cache_choice import CacheCase

# Explicit projections of active decisions, not global state or full records.
CITY_VIEW = {
    'matteo': {'accepted': ('local:payment_accepted',), 'account_open': ()},
    'gritta': {'thanks': ('heard:matteo_settled', 'heard:matteo_hero_funded'),
               'own_payment': ('heard:matteo_settled', 'heard:matteo_gritta_funded'),
               'dispute': (), 'offer_only': (), 'not_involved': ()},
    'harad': {'harad_heard': ('heard:matteo_settled',), 'harad_local': ()},
    'bosper': {'bosper_heard': ('heard:matteo_settled',), 'bosper_local': ()},
}
RELEASE_VIEW = {
    'hagen': {'official_clearance': ('local:clearance_observed',), 'hold_open': (),
              'evidence_pending': ('local:journal_presented',), 'ask_for_evidence': ()},
    'lee': {'crew_relieved': ('heard:confirmed_release',), 'crew_rumor': ('rumor:release_unverified',),
            'crew_no_commitment': (), 'crew_concern': ()},
    'bennet_jail': {'jail_perspective': ()},
    'bennet_forge': {'thanks_for_help': ('local:returned_to_forge', 'local:your_help_recognized'),
                     'back_not_attributed': ('local:returned_to_forge',), 'need_local_confirmation': ()},
}
PIRATE_VIEW = {
    'samuel': {'samuel_hearsay': ('heard:unverified_sleep_remark',),
               'samuel_repeats_hint': ('heard:unverified_sleep_remark',)},
    'francis': {'francis_refusal': (), 'ledger_in_view': ('local:ledger_shown',),
                'entries_disputed': ('local:ledger_shown',)},
}
CLAIMS = {'masters': ('none','payment_claimed'), 'bennet': ('none','help_claimed'),
          'pirates': ('none',)}


def encode(record):
    return json.dumps(record, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


class RecordingStub:
    def __init__(self):
        self.payloads = []

    def exchange(self, body):
        self.payloads.append(body)
        req = json.loads(body)
        cue, = req['allowed_replies']
        return {'cue': cue, 'sha256': sha256(body).hexdigest()}


def dialogue(scene, turn, stub, *, claim='none', topic=None):
    """Build and dispatch synchronously; return None if turn/projection not current."""
    if type(stub) is not RecordingStub:
        raise TypeError('only the local recording stub is supported')
    if type(scene) is CacheCase and type(turn) is Scope and type(turn.actor) is str:
        kind, chapter, projection = 'pirates', 2, PIRATE_VIEW
        result = scene.wire_view(turn, topic=topic)
        if result is None:
            return None
        code, options = result['code'], result['options']
    elif topic is not None:
        return None
    elif type(scene) is Account and type(turn) is Visit and type(turn.actor) is str:
        kind, chapter, projection = 'masters', 1, CITY_VIEW
        result = scene.talk(turn)
        code, options = result['code'], result['topics']
    elif type(scene) is Release and type(turn) is Scope and type(turn.actor) is str:
        kind, chapter, projection = 'bennet', 3, RELEASE_VIEW
        result = scene.ask(turn)
        code, options = result['result'], result['options']
    else:
        return None
    local_view = projection.get(turn.actor, {})
    if code not in local_view or type(claim) is not str or claim not in CLAIMS[kind]:
        return None
    req = {'schema': 'gothic.local-dialogue.v1', 'scene': kind, 'chapter': chapter,
           'npc': turn.actor, 'player_claim': claim, 'evidence': list(local_view[code]),
           'allowed_replies': [code], 'allowed_topics': list(options)}
    body = encode(req)
    chosen = stub.exchange(body)
    if chosen != {'cue': code, 'sha256': sha256(body).hexdigest()}:
        return None
    return {'cue': code, 'text': result['text'], 'topics': list(options), 'bytes': len(body),
            'sha256': chosen['sha256'], 'engine_changed': False, 'native_verified': False}


def must(ok):
    if not ok:
        raise RuntimeError('invalid synthetic scene trace')


def scenario(which, state):
    obs = object()
    if which == 'masters':
        a = Account(obs)
        must(a.load('demo-private-save',1,observer=obs))
        m = Visit('demo-private-save',1,1,'matteo',CITY['matteo'],1)
        v = Visit('demo-private-save',1,2,'bosper',CITY['bosper'],1)
        must(a.observe(m,observer=obs))
        if state != 'claim':
            must(a.payment(m,'hero',observer=obs))
        must(a.observe(v,observer=obs))
        if state in {'confirmed','reload'}:
            must(a.heard_matteo(v,'matteo',observer=obs))
        if state == 'reload':
            must(a.load('different-private-save',2,observer=obs))
        return a, v
    r = Release(obs)
    must(r.load(1,authority=obs))
    h, f = Scope(1,1,1,'hagen'), Scope(1,2,2,'bennet_forge')
    must(r.observe(h,RELEASE['hagen'][1],3,authority=obs))
    if state != 'claim':
        for event in ('journal_presented','clearance_observed'):
            must(r.note(h,event,authority=obs))
    must(r.observe(f,RELEASE['bennet_forge'][1],3,authority=obs))
    if state != 'claim':
        must(r.note(f,'return_observed',authority=obs))
    if state in {'confirmed','reload'}:
        must(r.note(f,'your_help_recognized',authority=obs))
    if state == 'reload':
        must(r.load(2,authority=obs))
    return r, f


def demo(which, state, stub):
    scene, turn = scenario(which, state)
    return dialogue(scene, turn, stub, claim=CLAIMS[which][1])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scene', choices=('masters','bennet'), required=True)
    p.add_argument('--state', choices=('claim','unshared','confirmed','reload'), required=True)
    p.add_argument('--wire', action='store_true', help='emit only exact UTF-8 bytes from the stub')
    args = p.parse_args()
    stub = RecordingStub()
    result = demo(args.scene,args.state,stub)
    if args.wire:
        for body in stub.payloads:
            sys.stdout.buffer.write(body)
    else:
        print(json.dumps({'reply':result,'stub_requests':len(stub.payloads)},ensure_ascii=False))


if __name__ == '__main__':
    main()
