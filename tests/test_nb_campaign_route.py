import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_campaign_route import Route, SCENARIOS, campaign

class CampaignRouteTests(unittest.TestCase):
    def row(self, scenario, key):
        return next(r for r in campaign(scenario) if r['stage'] == key)

    def test_cli_spans_all_chapters_and_sources_in_one_run(self):
        p = Path(__file__).resolve().parents[1]/'tools'/'nb_campaign_route.py'
        v = json.loads(subprocess.run([sys.executable,'-B',str(p),'--json'], check=True, capture_output=True,
                                      timeout=5).stdout)
        self.assertEqual(len(v), 12)
        self.assertEqual(sorted({r['chapter'] for r in v}), list(range(1,7)))
        self.assertGreaterEqual(len({r['zone'] for r in v}), 8)
        self.assertTrue(all(r['source'] for r in v))
        for scenario in SCENARIOS:
            for r in campaign(scenario):
                self.assertFalse(r['game_actions'] or r['native_verified'] or r['quest_progress_changed'])

    def test_letter_missing_or_reload_changes_next_step_at_receiver(self):
        good = self.row('observed','water_receiver')
        self.assertTrue(good['evidence']['saturas_saw_letter'])
        self.assertIn('письмо ватраса я видел', good['text'].lower())
        none = self.row('no-letter','water_receiver')
        reload = self.row('reload','water_receiver')
        self.assertNotIn('saturas_saw_letter', none['evidence'])
        self.assertFalse(reload['evidence']['saturas_saw_letter'])
        self.assertIn('увидеть письмо', reload['text'])
        self.assertIn('увидеть письмо', none['text'])
        self.assertNotEqual(reload['save_epoch'], good['save_epoch'])
        self.assertIn('не видел', self.row('observed','letter_before_presentation')['text'])

    def test_island_needs_local_proofs_and_later_stages_do_not_inherit_vatras_letter(self):
        self.assertIn('факел', self.row('observed','island_clue')['text'])
        self.assertNotIn('факел', self.row('no-island-proof','island_clue')['text'])
        self.assertIn('капитан', self.row('observed','island_departure')['text'])
        self.assertNotIn('капитан', self.row('no-island-proof','island_departure')['text'])
        self.assertNotIn('Ватрас', str(self.row('observed','island_departure')['facts']))

    def test_other_bench_or_load_revokes_previous_turn(self):
        route = Route()
        earlier, _ = route.visit('city','andre',1,('andre_citizen_seen',))
        now, _ = route.visit('water','vatras',2)
        self.assertEqual(route.ask(earlier,'Что мне делать дальше?')['result'],'stale_route')
        route.load()
        self.assertEqual(route.ask(now,'Что мне делать дальше?')['result'],'stale_route')

    def test_player_claim_not_evidence_across_route(self):
        rows = campaign('observed','Мне выдали письмо и разрешили отплыть.')
        self.assertTrue(all(r.get('result',r.get('response')) in ('clarify','plain_conversation') for r in rows))
