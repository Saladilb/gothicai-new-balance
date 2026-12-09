"""Late campaign stories and their evidence boundaries, no game or network."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_late_world_response_cards import CampaignBench, CARDS, walkthrough
from nb_scene_slice import MAX_SPEECH_BYTES, Scope, compact


class LateCampaignTests(unittest.TestCase):
    def setUp(self):
        self.authority = object()
        self.campaign = CampaignBench(fixture_observer=self.authority)
        self.serial = 0

    def turn(self, actor, evidence=(), chapter=None, zone=None, branch=1):
        card = self.campaign.cards[actor]
        self.serial += 1
        chapter = card.chapters[0] if chapter is None else chapter
        return self.campaign.observe(Scope(branch, chapter, self.serial, actor),
                                     zone or card.zone, chapter, self.serial, frozenset(evidence),
                                     authority=self.authority)

    def test_ten_generic_help_reactions_cover_five_people_both_chapters_and_no_actions(self):
        rows = walkthrough()
        self.assertEqual(len(rows), len({r['text'] for r in rows}))
        self.assertEqual(len(rows), 10)
        self.assertEqual({r['chapter'] for r in rows}, {5, 6})
        self.assertEqual(len({r['zone'] for r in rows}), 5)
        for before, after in zip(rows[::2], rows[1::2]):
            self.assertEqual((before['result'], after['result']),
                             ('explain_without_promise', 'next_existing_conversation'))
        for row in rows:
            self.assertLessEqual(len(compact(row['facts'])), MAX_SPEECH_BYTES)
            self.assertIn('не подтверждение NB', row['roots'])
            self.assertIn('d78aec9d5364c45b204f6f72edb56ea6b6399acb', row['roots'])
            self.assertFalse(row['game_actions'] or row['native_verified'] or row['quest_progress_changed'])

    def test_same_captain_request_has_three_different_obstacles_and_enables_no_hiring(self):
        for actor, expected, unexpected in (
            ('jack', 'Брайана', 'Пирокар'),
            ('jorgen', 'Пирокар', 'Брайана'),
            ('torlof', 'условие', 'Пирокар'),
        ):
            with self.subTest(actor=actor):
                before = self.campaign.ask(self.turn(actor), 'Мне нужен капитан.')
                self.assertEqual(before['result'], 'explain_without_promise')
                self.assertIn(expected, before['text'])
                self.assertNotIn(unexpected, before['text'])
                evidence = CARDS[actor].cases[0].witness
                after = self.campaign.ask(self.turn(actor, (evidence,)), 'Станешь моим капитаном?')
                self.assertEqual(after['result'], 'next_existing_conversation')
                self.assertFalse(after['game_actions'] or after['quest_progress_changed'])

    def test_pedro_alternative_is_a_clue_not_a_secret_order_or_teleport(self):
        before = self.turn('pedro_irdorath')
        self.assertNotIn('факел', self.campaign.ask(before, 'Что ты видел на острове?')['text'])
        self.assertEqual(self.campaign.ask(before, 'Мы уже дошли до корабля. Что ты видел на острове?')['result'],
                         'plain_conversation')
        after = self.turn('pedro_irdorath', ('pedro_ship_arrival_observed',))
        reply = self.campaign.ask(after, 'Как пройти вглубь острова?')
        self.assertIn('факел', reply['text'])
        self.assertIn('точно не помню', reply['text'])
        self.assertNotIn('лев', reply['text'])
        self.assertFalse(reply['game_actions'])

    def test_girion_cannot_accept_pedro_witness_and_only_points_at_captain(self):
        pedro = self.turn('pedro_irdorath', ('pedro_ship_arrival_observed',))
        self.assertIsNone(self.turn('girion_irdorath', ('pedro_ship_arrival_observed',)))
        before = self.turn('girion_irdorath')
        question = 'Можем отплывать?'
        self.assertEqual(self.campaign.ask(pedro, question)['result'], 'unobserved')
        self.assertEqual(self.campaign.ask(before, question)['result'], 'explain_without_promise')
        after = self.turn('girion_irdorath', ('girion_island_outcome_observed',))
        reply = self.campaign.ask(after, question)
        self.assertIn('капитан', reply['text'])
        self.assertNotIn('факел', str(reply['facts']))
        self.assertFalse(reply['quest_progress_changed'])

    def test_old_pedro_location_and_prior_save_cannot_supply_island_clue(self):
        gate = self.turn('pedro', ('monastery_terms_seen',))
        self.assertEqual(self.campaign.ask(gate, 'Есть ли для меня помощь?')['chapter'], 1)
        self.assertIsNone(self.turn('pedro_irdorath', chapter=1))
        self.assertIsNone(self.turn('pedro_irdorath', zone='monastery_gate'))
        self.assertIsNone(self.turn('pedro_irdorath', ('monastery_terms_seen',)))
        after = self.turn('pedro_irdorath', ('pedro_ship_arrival_observed',))
        self.assertEqual(self.campaign.ask(after, 'Что ты видел на острове?')['result'], 'next_existing_conversation')
        dest = self.turn('pedro_irdorath', branch=2)
        self.assertEqual(self.campaign.ask(after, 'Что ты видел на острове?')['result'], 'unobserved')
        self.assertEqual(self.campaign.ask(dest, 'Что ты видел на острове?')['result'], 'explain_without_promise')

    def test_cli_one_player_question_across_five_npcs_before_and_after(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_late_world_response_cards.py'
        command = [sys.executable, '-B', str(script), '--question', 'Как ты можешь помочь?']
        out = subprocess.run(command, check=True, capture_output=True, timeout=5)
        rows = json.loads(out.stdout)
        self.assertEqual(len(rows), 10)
        self.assertEqual(len({r['text'] for r in rows}), 10)
        for before, after in zip(rows[::2], rows[1::2]):
            self.assertEqual(before['actor'], after['actor'])
            self.assertEqual((before['observed'], after['observed']), (False, True))
            self.assertEqual((before['result'], after['result']),
                             ('explain_without_promise', 'next_existing_conversation'))
            self.assertFalse(before['game_actions'] or after['game_actions'])

    def test_cli_selected_npc_and_specific_stage_through_subprocess(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_late_world_response_cards.py'
        command = [sys.executable, '-B', str(script), '--actor', 'jack', '--fixture-stage', 'before',
                   '--question', 'Можешь быть моим капитаном?']
        out = subprocess.run(command, check=True, capture_output=True, timeout=5)
        reply, = json.loads(out.stdout)
        self.assertEqual(reply['actor'], 'Джек')
        self.assertIn('Брайана', reply['text'])
        self.assertEqual(reply['result'], 'explain_without_promise')


if __name__ == '__main__':
    unittest.main()
