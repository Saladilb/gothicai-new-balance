import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_onar_bullco_warning import FarmWarning, SEATS, play
from nb_scene_slice import Scope


class OnarBullcoWarningTests(unittest.TestCase):
    def test_compare_three_choices_in_prepared_scene(self):
        hold, decline, relay = (play(p) for p in ('hold','walk_away','relay'))
        self.assertEqual(hold[-1]['code'],'bullco_ordinary')
        self.assertEqual(decline[-1]['code'],'warning_not_relayed')
        self.assertEqual(relay[-1]['code'],'warning_heard')
        for r in hold+decline+relay:
            self.assertFalse(r['pay_withheld'] or r['combat_started'] or r['quest_progress_changed'])

    def test_own_problem_unconfirmed_and_reload_fail_closed(self):
        self.assertEqual([r['code'] for r in play('check')],['no_basis_for_warning','pepe_check_work'])
        self.assertEqual([r['code'] for r in play('rumor')],['no_basis_for_warning','bullco_ordinary'])
        self.assertEqual([r['code'] for r in play('reload')][-2:],['stale','bullco_ordinary'])
        no_conflict = play('review')
        self.assertEqual([r['code'] for r in no_conflict[:2]],['pepe_work_confirmed','onar_has_account'])
        self.assertEqual(no_conflict[-2]['code'],'review_only')
        self.assertNotIn('accept_warning', no_conflict[-2]['options'])
        self.assertEqual(no_conflict[-1]['code'],'bullco_ordinary')

    def test_wrong_chapter_wrong_source_and_wrong_observer(self):
        obs = object()
        b = FarmWarning(obs)
        self.assertTrue(b.load(1,authority=obs))
        p = Scope(1,1,1,'pepe')
        self.assertFalse(b.visit(p,SEATS['pepe'][1],4,authority=obs))
        self.assertTrue(b.visit(p,SEATS['pepe'][1],2,authority=obs))
        self.assertFalse(b.note(p,'pepe_work_confirmed',authority=object()))
        self.assertFalse(b.note(p,'onar_informed',authority=obs))
        o = Scope(1,1,2,'onar')
        self.assertTrue(b.visit(o,SEATS['onar'][1],2,authority=obs))
        self.assertFalse(b.note(o,'onar_informed',authority=obs))
        self.assertEqual(b.talk(p)['code'],'stale')

    def test_actual_cli_is_synthetic_and_has_visible_distinction(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_onar_bullco_warning.py'
        command = [sys.executable,'-B',str(script),'--path','relay']
        rows = json.loads(subprocess.check_output([*command,'--json']))
        self.assertEqual(rows[-1]['code'],'warning_heard')
        for r in rows:
            self.assertFalse(r['native_verified'] or r['reward_granted'] or r['engine_changed'])
        self.assertIn('Буллко: Я услышал',subprocess.check_output(command,text=True))
