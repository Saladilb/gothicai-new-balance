import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_city_choices import CityBench, ROLES
from nb_scene_slice import MAX_SPEECH_BYTES, Scope, compact


class CityChoicesTests(unittest.TestCase):
    def setUp(self):
        self.auth = object()
        self.b = CityBench(self.auth)
        self.b.load(1, authority=self.auth)
        self.i = 0

    def turn(self, actor, evidence=(), *, chapter=1, zone=None, epoch=1, world=1):
        self.i += 1
        return self.b.observe(Scope(epoch, world, self.i, actor), zone or ROLES[actor][1],
                              chapter, frozenset(evidence), authority=self.auth)

    def ask(self, snapshot, q='Что мне делать дальше?'):
        return self.b.ask(snapshot, q)

    def code(self, actor, *evidence, q='Что мне делать дальше?'):
        return self.ask(self.turn(actor, evidence), q)['response']

    def test_cli_contains_six_npcs_four_zones_and_16_distinct_redirects(self):
        p = Path(__file__).resolve().parents[1] / 'tools' / 'nb_city_choices.py'
        result = subprocess.run([sys.executable, '-B', str(p)], capture_output=True, check=True, timeout=5)
        rows = json.loads(result.stdout)
        self.assertEqual(len(rows), 16)
        self.assertEqual(len({r['text'] for r in rows}), 16)
        self.assertEqual(len({r['response'] for r in rows}), 16)
        self.assertEqual(len({r['actor'] for r in rows}), 6)
        self.assertEqual(len({r['zone'] for r in rows}), 4)
        for r in rows:
            self.assertFalse(r['native_verified'] or r['game_actions'] or r['quest_progress_changed'])
            self.assertLessEqual(len(compact(r['facts'])), MAX_SPEECH_BYTES)

    def test_alt_for_harad_requires_orc_assignment_previously_seen(self):
        self.assertEqual(self.code('harad', q='Можно иначе?'), 'ask_harad_trial')
        self.assertEqual(self.code('harad', 'harad_orc_task', q='Можно иначе?'), 'ask_hakon')
        self.assertEqual(self.code('harad', 'harad_trial_ok'), 'ask_masters')
        self.assertEqual(self.code('harad', 'harad_trial_ok', 'harad_other_masters_ok'), 'discuss_apprenticeship')

    def test_other_master_is_distinct_route_not_proof_swapping(self):
        accepted = self.turn('harad', ('harad_trial_ok',))
        self.assertIsNone(self.turn('bosper', ('harad_trial_ok',)))
        self.assertEqual(self.ask(accepted)['response'], 'unobserved')
        self.assertEqual(self.code('bosper'), 'learn_hunting')
        self.assertEqual(self.code('bosper', 'bosper_hides_ok'), 'ask_masters_bosper')
        self.assertEqual(self.code('bosper', 'bosper_hides_ok', 'bosper_other_masters_ok'), 'choose_workshop')

    def test_martin_job_is_not_an_andre_witness_or_an_automatic_admission(self):
        m = self.turn('martin', ('martin_crates_resolved',))
        self.assertIn('рекомендации', self.ask(m)['text'])
        self.assertIsNone(self.turn('andre', ('martin_crates_resolved',)))
        a = self.turn('andre')
        self.assertEqual(self.ask(a, 'Мартин уже за меня поручился. Что мне теперь делать?')['response'], 'clarify')
        self.assertEqual(self.ask(a)['response'], 'ask_citizenship')
        self.assertEqual(self.ask(a, 'Что если я откажусь?')['response'], 'ask_city_exception')
        for proof in ('andre_recommendation_seen', 'andre_citizen_seen', 'andre_thieves_outcome'):
            self.assertEqual(self.code('andre', proof), 'discuss_militia')
        self.assertEqual(self.code('andre','andre_recommendation_seen','andre_other_guild'), 'already_committed_city')

    def test_cord_does_not_skip_lees_vote_onar_or_faction_commitment(self):
        self.assertEqual(self.code('cord', 'cord_training_seen'), 'cord_one_vote')
        self.assertIsNone(self.turn('lee', ('cord_training_seen',)))
        self.assertEqual(self.code('lee', 'lee_votes_ok', 'lee_onar_ok'), 'ask_torlof_trial')
        self.assertEqual(self.code('lee', 'lee_trial_ok'), 'check_votes')
        self.assertEqual(self.code('lee', 'lee_trial_ok', 'lee_votes_ok'), 'ask_onar')
        self.assertEqual(self.code('lee', 'lee_trial_ok', 'lee_votes_ok', 'lee_onar_ok'), 'discuss_mercenaries')
        self.assertEqual(self.code('lee', 'lee_trial_ok', 'lee_votes_ok', 'lee_onar_ok', 'lee_other_guild'),
                         'already_committed_farm')

    def test_wrong_chapter_zone_world_and_save_never_replay_confirmation(self):
        self.assertIsNone(self.turn('martin', chapter=2))
        self.assertIsNone(self.turn('martin', zone='onar_farm'))
        proof = self.turn('andre', ('andre_citizen_seen',), world=2)
        self.assertEqual(self.ask(proof)['response'], 'discuss_militia')
        self.assertIsNone(self.turn('andre', world=1))
        self.assertEqual(self.ask(proof)['response'], 'unobserved')
        self.assertFalse(self.b.load(2, authority=object()))
        self.assertTrue(self.b.load(2, authority=self.auth))
        self.assertIsNone(self.turn('andre', ('andre_citizen_seen',), epoch=1))
        self.assertEqual(self.ask(self.turn('andre', epoch=2))['response'], 'ask_citizenship')
