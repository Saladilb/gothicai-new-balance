"""Measure exact local comparison packets, not model tokens, prices or latency."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json

from nb_campaign_route import Route, _focus_observed_reply
from nb_missing_people import walkthrough as investigate
from nb_scene_dialogue_wire import RecordingStub, encode


@dataclass(frozen=True)
class Case:
    name: str
    question: str
    provenance: str
    baseline: dict
    focused: dict
    required: str


def routed(name, bench, actor, chapter, evidence, question, required, provenance):
    route = Route()
    turn, _ = route.visit(bench, actor, chapter, evidence)
    answer = route.ask(turn, question)
    focused = _focus_observed_reply(*turn, answer)
    return Case(name, question, provenance, answer, focused, required)


def cases():
    yield routed('workshop','city','harad',1,('harad_orc_task',),'Есть другой путь?',
                 'local.reply','trial_observed_not_apprenticeship')
    yield routed('water_camp','water','saturas',2,('saturas_observed_ritual',),
                 'Что мне делать дальше?','local.saturas.conversation','ritual_seen_letter_not_presented')
    yield routed('monastery','cards','pyrokar',3,(),'Я хочу доложить.',
                 'relevant.pyrokar','ritual_not_observed')
    yield routed('castle','cards','garond',4,('garond_dragon_report_seen',),'Я хочу доложить.',
                 'relevant.garond','locally_received_report_not_campaign_end')
    for path, label in (('statement','heard_statement_unverified'),('witness','firsthand_witness_account')):
        answer = next(row for row in investigate(path) if row['node']=='report')
        # This host already carries a single indispensable fact. Do not manufacture savings.
        yield Case('missing_'+path, 'Открыть доступный разговор о пропавших', label,
                   answer, answer, 'local.investigation')


def evidence_map(payload):
    if type(payload) is not list:
        return None
    facts = {}
    for pair in payload:
        if (type(pair) is not dict or set(pair) != {'id','text'} or type(pair['id']) is not str
                or type(pair['text']) is not str or pair['id'] in facts):
            return None
        facts[pair['id']] = pair['text']
    return facts


def dispatch(case, answer, stub):
    """Benchmark shim: deliver the selected facts, not a fictional live API call."""
    if type(stub) is not RecordingStub:
        raise TypeError('local recording only')
    trusted = evidence_map(case.baseline.get('facts'))
    selected = evidence_map(answer.get('facts'))
    stable = {k:v for k,v in case.baseline.items() if k != 'facts'}
    if ({k:v for k,v in answer.items() if k != 'facts'} != stable or trusted is None or selected is None
            or case.required not in selected or selected[case.required] != stable.get('text')
            or any(key not in trusted or text != trusted[key] for key,text in selected.items())
            or any(stable.get(key) is not False for key in ('game_actions','native_verified','quest_progress_changed'))):
        return None
    code = stable.get('response',stable.get('result'))
    if type(code) is not str:
        return None
    packet = {
        'schema': 'gothic.local-context-benchmark.v1',
        'turn': case.name, 'npc': stable['actor'], 'zone': stable['zone'],
        'player_input': case.question, 'provenance': case.provenance,
        'allowed_replies': [code], 'allowed_topics': stable.get('options',[]),
        'facts': answer['facts'],
    }
    body = encode(packet)
    receipt = stub.exchange(body)
    if receipt != {'cue': code, 'sha256': sha256(body).hexdigest()}:
        raise RuntimeError('local dispatcher changed selected outcome')
    return {'code': code, 'text': stable['text'], 'next': stable.get('options',[]),
            'provenance': case.provenance}


def sample():
    rows = []
    for case in cases():
        full, narrow = RecordingStub(), RecordingStub()
        baseline = dispatch(case, case.baseline, full)
        candidate = dispatch(case, case.focused, narrow)
        if baseline is None or candidate != baseline:
            raise RuntimeError('missing fact or changed outcome')
        before, = full.payloads
        after, = narrow.payloads
        p, q = map(json.loads,(before,after))
        if {k:v for k,v in p.items() if k!='facts'} != {k:v for k,v in q.items() if k!='facts'}:
            raise RuntimeError('incomparable benchmark packets')
        rows.append(dict(name=case.name, zone=p['zone'], actor=p['npc'],
                         input=case.question, provenance=case.provenance,
                         before_bytes=len(before), after_bytes=len(after),
                         before_facts=[x['id'] for x in p['facts']], after_facts=[x['id'] for x in q['facts']],
                         required=case.required, preserved_result=candidate,
                         saved_bytes=len(before)-len(after)))
    return rows


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--json', action='store_true')
    ns = cli.parse_args(argv)
    rows = sample()
    if ns.json:
        print(json.dumps(rows,ensure_ascii=False))
        return
    print('Точные байты полных локальных тестовых пакетов (UTF-8; не токены или задержка).')
    for row in rows:
        print(f"{row['actor']} | {row['zone']} | {row['name']} | "
              f"{row['before_bytes']} → {row['after_bytes']} | "
              f"{len(row['before_facts'])} → {len(row['after_facts'])} фактов | "
              f"{row['preserved_result']['code']}")
    total = sum(r['before_bytes'] for r in rows), sum(r['after_bytes'] for r in rows)
    print(f"Всего: {total[0]} → {total[1]} байт; " +
          f"−{total[0]-total[1]} ({(total[0]-total[1])/total[0]:.1%} от исходных {total[0]} байт).")


if __name__ == '__main__':
    main()
