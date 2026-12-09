import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_scene_slice import MAX_SPEECH_BYTES, Scope, compact
from nb_world_response_cards import Bench, CARDS, walkthrough


class WorldCards(unittest.TestCase):
    def setUp(self):
        self.authority=object()
        self.b=Bench(fixture_observer=self.authority)

    def test_same_help_request_player_gets_different_next_steps_across_regions(self):
        rows=walkthrough()
        self.assertEqual(len(rows),20)
        self.assertGreaterEqual(len({r['zone'] for r in rows}),5)
        self.assertGreaterEqual(len({r['chapter'] for r in rows}),3)
        for before,after in zip(rows[::2],rows[1::2]):
            self.assertEqual(before['result'],'explain_without_promise')
            self.assertEqual(after['result'],'next_existing_conversation')
            self.assertNotEqual(before['text'],after['text'])
        self.assertEqual(len({r['text'] for r in rows}),20)
        for r in rows:
            self.assertFalse(r['game_actions'] or r['native_verified'] or r['quest_progress_changed'])
            self.assertLessEqual(len(compact(r['facts'])),MAX_SPEECH_BYTES)

    def test_hagen_and_garond_distinguish_letters_from_reports(self):
        h=self.b.observe(Scope(1,1,1,'hagen'),'upper_khorinis',3,1,frozenset(),authority=self.authority)
        self.assertIn('письмо',self.b.ask(h,'Я хочу доложить.')['text'])
        # Garrond evidence cannot become Hagen evidence or grant an official receipt.
        g=self.b.observe(Scope(1,2,2,'garond'),'mining_castle',2,2,
                         frozenset({'garond_report_seen'}),authority=self.authority)
        self.assertEqual(self.b.ask(h,'Я хочу доложить.')['result'],'unobserved')
        good=self.b.ask(g,'Я хочу доложить.')
        self.assertIn('доклад я принял',good['text'])
        self.assertNotIn('ritual',str(good['facts']))
        self.assertNotIn('hagen_',str(good['facts']))

    def test_no_player_claim_guessed_nb_id_or_other_scope_can_insert_facts(self):
        p=Scope(1,1,1,'pyrokar')
        r=self.b.observe(p,'monastery_inner',3,1,frozenset(),authority=self.authority)
        self.assertEqual(self.b.ask(r,'Чем можешь помочь?')['result'],'explain_without_promise')
        self.assertEqual(self.b.ask(r,'Ритуал уже был. Чем можешь помочь?')['result'],'plain_conversation')
        self.assertIsNone(self.b.observe(p,'monastery_inner',3,2,frozenset({'ritual_seen_complete'}),
                                         authority=object()))
        self.assertIsNone(self.b.observe(p,'onar_farm',3,2,frozenset(),authority=self.authority))
        self.assertEqual(self.b.ask(r,'Чем можешь помочь?')['result'],'unobserved')
        self.assertIsNone(self.b.observe(Scope(1,2,2,'native_pyrokar'),'monastery_inner',3,2,
                                         frozenset(),authority=self.authority))
        self.assertIsNone(self.b.observe(p,'monastery_inner',1,2,frozenset(),authority=self.authority))

    def test_faction_authority_is_personal_no_shared_permission(self):
        names=('hagen','lee','pedro','saturas')
        lines=set()
        for i,k in enumerate(names,1):
            c=CARDS[k]
            v=self.b.observe(Scope(1,1,i,k),c.zone,c.chapters[0],i,frozenset(),authority=self.authority)
            r=self.b.ask(v,'Дашь разрешение от другой гильдии?')
            self.assertEqual(r['result'],'no_authority')
            self.assertFalse(r['game_actions'])
            lines.add(r['text'])
        self.assertEqual(len(lines),len(names))
        self.b.invalidate(authority=self.authority)
        self.assertEqual(self.b.ask(v,'Чем ты можешь помочь?')['result'],'unobserved')

    def test_mine_report_from_chapter_two_is_not_dragon_report_in_chapter_four(self):
        scope=Scope(1,1,1,'garond')
        self.assertIsNone(self.b.observe(scope,'mining_castle',4,1,
                                         frozenset({'garond_report_seen'}),authority=self.authority))
        view=self.b.observe(scope,'mining_castle',4,2,frozenset({'garond_dragon_report_seen'}),
                            authority=self.authority)
        self.assertIn('угрозе',self.b.ask(view,'Я хочу доложить.')['text'])
        self.assertNotIn('шахте',self.b.ask(view,'Я хочу доложить.')['text'])

    def test_cli_is_usable_and_does_not_change_game(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_world_response_cards.py'
        out=subprocess.run([sys.executable,str(p),'--question','Можешь мне помочь?'],
                           check=True,capture_output=True,timeout=5)
        self.assertEqual(len(json.loads(out.stdout)),20)
