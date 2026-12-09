import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from nb_callback_acceptance import BARRIER, LIFE, MAX_FILE, MAX_ROWS, review, check_sources

TOOL = Path(__file__).resolve().parents[1]/'tools/nb_callback_acceptance.py'


def life(cb,seq,phase,b,w,*,saved=False):
    return dict(schema=LIFE,engine='g2a',mod_identity='unverified',callback=cb,accepted=True,seq=seq,
                phase=phase,branch_epoch=b,world_epoch=w,save_end_seen=saved,save_slot=None,
                save_ancestry=None,npc_observation=False)


def barrier(kind,b,w):
    return dict(schema=BARRIER,kind=kind,branch_epoch=b,world_epoch=w)


def frames(level=False):
    rows = [life('Game_Init',1,'menu',0,0),barrier('new_game',0,0),
            life('Game_LoadEnd_NewGame',2,'world',1,1),life('Game_SaveEnd',3,'world',1,1,saved=True),
            barrier('load_save',1,1),life('Game_LoadEnd_SaveGame',4,'world',2,2)]
    if level:
        rows.extend((barrier('change_level',2,2),life('Game_LoadEnd_ChangeLevel',5,'world',2,3)))
    rows.append(life('Game_Exit',6 if level else 5,'exited',2,3 if level else 2))
    return rows


def wire(rows):
    return b''.join(json.dumps(r).encode()+b'\n' for r in rows)


class Acceptance(unittest.TestCase):
    def test_both_plans_match_without_any_permission_or_authentication(self):
        for long,plan,n in ((False,'first_cycle',7),(True,'first_cycle_with_level',9)):
            with self.subTest(plan=plan):
                r=review(wire(frames(long)),plan=plan)
                self.assertEqual((r['result'],r['matched_steps']),('pattern_matches_only',n))
                self.assertEqual(r['fixture_or_capture_origin'],'not_attested')
                self.assertFalse(any(v for v in r.values() if type(v) is bool))

    def test_each_ordered_prefix_independent(self):
        f=frames()
        for i in range(7):
            with self.subTest(i=i):
                r=review(wire(f[:i]))
                self.assertEqual((r['result'],r['matched_steps'],r['first_unmatched_row']),('incomplete',i,i+1))

    def test_reordered_save_load_fails_even_with_same_callbacks(self):
        f=frames()
        f[3],f[5]=f[5],f[3]
        self.assertEqual(review(wire(f))['first_unmatched_row'],4)

    def test_unexpected_tail_after_exit(self):
        f=frames()
        self.assertEqual(review(wire(f+[f[-1]]))['reason'],'unexpected_after_exit')

    def test_barriers_cannot_be_omitted_replayed_or_wrong_world(self):
        f=frames()
        self.assertEqual(review(wire(f[:4]+f[5:]))['expected_step'],'begin_load')
        f[4]['world_epoch']=0
        self.assertEqual(review(wire(f))['first_unmatched_row'],5)

    def test_short_plan_does_not_collapse_level_transition(self):
        self.assertEqual(review(wire(frames(True)))['expected_step'],'exit')

    def test_claimed_identity_ancestry_or_npc_is_not_evidence(self):
        for k,v in (('mod_identity','newbalance'),('npc_observation',True),('save_slot',4),('save_ancestry','same')):
            with self.subTest(k=k):
                f=frames()
                f[3][k]=v
                self.assertEqual(review(wire(f))['result'],'rejected')

    def test_types_and_keys_strict(self):
        for k,v in (('seq',True),('accepted',1),('world_epoch',0.0),('extra',None)):
            with self.subTest(k=k):
                f=frames(); f[0][k]=v
                self.assertEqual(review(wire(f))['first_unmatched_row'],1)

    def test_duplicate_nonfinite_non_utf8(self):
        for row in (b'{"seq":1,"seq":1}\n',b'{"v":NaN}\n',b'\xff\n'):
            self.assertEqual(review(row)['reason'],'invalid_json')

    def test_truncation_and_bounds(self):
        for raw, reason in ((wire(frames())[:-1],'oversized_or_truncated'),
                            (b'x'*MAX_FILE+b'\n','oversized_or_truncated'),
                            (b'{}\n'*(MAX_ROWS+1),'too_many_rows')):
            self.assertEqual(review(raw)['reason'],reason)

    def test_cli_has_no_live_flags_and_bad_explicit_source_nonzero(self):
        with tempfile.TemporaryDirectory() as stage:
            root=Path(stage)
            data=root/'local.jsonl'
            data.write_bytes(wire(frames()))
            run=lambda *args: subprocess.run([sys.executable,'-B',str(TOOL),str(data),*args],
                                             capture_output=True,text=True)
            self.assertEqual(run().returncode,0)
            blocked=run('--source-root',stage)
            self.assertEqual(blocked.returncode,2)
            self.assertEqual(json.loads(blocked.stdout)['authored_source'],'unreadable_or_nonregular')
            self.assertEqual(run('--native-ready').returncode,2)

    def test_source_measurement_is_not_transcript_claim(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            raw=wire(frames())
            (p/'source.cpp').write_bytes(b'a')
            a=__import__('hashlib').sha256(b'a').hexdigest()
            with patch('nb_callback_acceptance.SOURCE_PINS',{'source.cpp':a}):
                self.assertEqual(check_sources(p),'matches_authored_source')
                report=review(raw,source_root=p)
                self.assertEqual(report['authored_source'],'matches_authored_source')
                self.assertFalse(report['native_ready'])
                (p/'source.cpp').write_bytes(b'b')
                self.assertEqual(check_sources(p),'digest_mismatch')
                (p/'source.cpp').unlink()
                (p/'real.cpp').write_bytes(b'a')
                (p/'source.cpp').symlink_to('real.cpp')
                self.assertEqual(check_sources(p),'unreadable_or_nonregular')
