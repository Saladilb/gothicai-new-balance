"""Offline acceptance of a planned Union callback transcript; never opens a game or process."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

MAX_FILE = 128 * 1024
MAX_ROWS = 24
SOURCE_PINS = {
    'union_entry.cpp': '4f8df37852f5253d3df09cc1b8bd603cc586b07eede2c58e8a8db0a1533e6143',
    'nb_probe_core.hpp': '40a86ae6cc9a562ea89294a64da70f739dc01254e5b24aef56ec65bc1ade8dde',
}
LIFE = 'gothicai.nb_probe.lifecycle.v1'
BARRIER = 'gothicai.nb_bridge.barrier.v1'
EVENTS = {
    'new':'Game_LoadEnd_NewGame', 'save':'Game_SaveEnd', 'load':'Game_LoadEnd_SaveGame',
    'level':'Game_LoadEnd_ChangeLevel', 'init':'Game_Init', 'exit':'Game_Exit',
}
BARRIERS = {'begin_new':'new_game', 'begin_load':'load_save', 'begin_level':'change_level'}
PREFIX = ('init','begin_new','new','save','begin_load','load')
PLANS = {'first_cycle': (*PREFIX,'exit'), 'first_cycle_with_level': (*PREFIX,'begin_level','level','exit')}
NEEDED = (
    'exact isolated NB installation and separately reviewed Win32 x86 build and signature',
    'independent loaded DLL/EXE/Union identities and process lifetime bound to fresh capture',
    'separate consent, recorded isolated session, verified teardown and independent observer',
    'NPC/player identity and same-world behavior require separate read-only evidence',
)


class Invalid(ValueError):
    pass


def unique(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise Invalid('duplicate_key')
        result[k] = v
    return result


def invalid_constant(_):
    raise Invalid('nonfinite_value')


def read_local(path):
    p = Path(path)
    if p.is_symlink() or not stat.S_ISREG(p.stat().st_mode):
        raise Invalid('not_regular_file')
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(p, flags), 'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise Invalid('not_regular_file')
        data = f.read(MAX_FILE+1)
    if len(data)>MAX_FILE:
        raise Invalid('input_too_large')
    return data


def check_sources(root):
    if root is None:
        return 'not_supplied'
    p = Path(root)
    try:
        if not p.is_dir() or p.is_symlink():
            return 'unreadable_or_nonregular'
        measured = {name:sha256(read_local(p / name)).hexdigest() for name in SOURCE_PINS}
    except (OSError, Invalid):
        return 'unreadable_or_nonregular'
    return 'matches_authored_source' if measured == SOURCE_PINS else 'digest_mismatch'


def exact(frame, expected):
    return type(frame) is dict and frame.keys() == expected.keys() and all(
        type(frame[key]) is type(val) and frame[key] == val for key,val in expected.items())


def review(raw, *, plan='first_cycle', source_root=None):
    source = check_sources(source_root)
    result = {
        'report':'nb-readonly-callback-acceptance-v1', 'plan':plan, 'result':'incomplete',
        'matched_steps':0, 'authored_source':source, 'fixture_or_capture_origin':'not_attested',
        'signature_verified':False, 'win32_build_verified':False, 'runtime_identity_verified':False,
        'native_ready':False, 'npc_observation_verified':False, 'can_start_game':False,
        'live_read_allowed':False, 'live_action_allowed':False, 'missing_for_native':NEEDED,
    }
    def finish(code, reason, row=None):
        return result | {'result':code, 'reason':reason, 'first_unmatched_row':row}
    if plan not in PLANS:
        return finish('rejected','unknown_plan')
    if type(raw) is not bytes or len(raw)>MAX_FILE or (raw and not raw.endswith(b'\n')):
        return finish('rejected','oversized_or_truncated')
    rows = raw.splitlines()
    if len(rows)>MAX_ROWS:
        return finish('rejected','too_many_rows')
    sequence = PLANS[plan]
    seq = branch = world = 0
    phase = 'cold'
    for i, row in enumerate(rows, 1):
        if i > len(sequence):
            return finish('rejected','unexpected_after_exit',i)
        event = sequence[i-1]
        try:
            frame = json.loads(row.decode('utf-8'), object_pairs_hook=unique, parse_constant=invalid_constant)
        except (ValueError, UnicodeError, RecursionError):
            return finish('rejected','invalid_json',i)
        if event in BARRIERS:
            scope = (branch,world) if phase == 'world' else (0,0)
            expected = dict(schema=BARRIER,kind=BARRIERS[event],branch_epoch=scope[0],world_epoch=scope[1])
        else:
            seq += 1
            if event in ('new','load'):
                phase, branch, world = 'world', branch+1, world+1
            elif event == 'init':
                phase = 'menu'
            elif event == 'exit':
                phase = 'exited'
            elif event == 'level':
                world += 1
            expected = dict(schema=LIFE,engine='g2a',mod_identity='unverified',
                            callback=EVENTS[event],accepted=True,seq=seq,phase=phase,
                            branch_epoch=branch,world_epoch=world,save_end_seen=(event=='save'),
                            save_slot=None,save_ancestry=None,npc_observation=False)
        if not exact(frame,expected):
            result['expected_step'] = event
            return finish('rejected','callback_or_scope_mismatch',i)
        result['matched_steps'] += 1
    if len(rows) == len(sequence):
        result['transcript_sha256'] = sha256(raw).hexdigest()
        return finish('pattern_matches_only','ordered_callbacks_not_runtime_proof')
    result['expected_step'] = sequence[len(rows)]
    return finish('incomplete','next_planned_callback_missing',len(rows)+1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('transcript', type=Path, help='local probe output only; never game data or saves')
    p.add_argument('--plan', choices=PLANS, default='first_cycle')
    p.add_argument('--source-root', type=Path, help='separately selected folder of authored .cpp/.hpp, optional')
    a = p.parse_args()
    try:
        data = read_local(a.transcript)
    except (OSError, Invalid):
        data = None
    report = review(data,plan=a.plan,source_root=a.source_root)
    if data is None:
        report['reason'] = 'transcript_unreadable_or_nonregular'
    print(json.dumps(report,ensure_ascii=False,sort_keys=True))
    # Zero denotes matching bytes only. An explicitly supplied bad source prevents success.
    return 0 if report['result']=='pattern_matches_only' and report['authored_source'] in {
        'matches_authored_source','not_supplied'} else 2


if __name__ == '__main__':
    raise SystemExit(main())
