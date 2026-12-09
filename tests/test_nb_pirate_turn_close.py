from pathlib import Path
import subprocess
import sys
import unittest

from nb_pirate_cache_choice import CacheCase, SEATS
from nb_scene_slice import Scope


class PirateTurnCloseTest(unittest.TestCase):
    def setUp(self):
        self.obs = object()
        self.c = CacheCase(self.obs)
        self.assertTrue(self.c.load(1, observer=self.obs))
        self.n = 0

    def visit(self, actor):
        self.n += 1
        t = Scope(1, self.n, self.n, actor)
        self.assertTrue(self.c.observe(t, SEATS[actor], 2, observer=self.obs))
        return t

    def test_samuel_drop_cannot_mutate_hint_from_delayed_player_command(self):
        s = self.visit('samuel')
        self.assertEqual(self.c.talk(s,'drop_topic')['code'], 'left_samuel')
        self.assertIsNone(self.c.wire_view(s))
        delayed = self.c.talk(s,'ask_for_lead')
        self.assertEqual(delayed['code'],'closed')
        self.assertEqual(delayed['options'],())
        f = self.visit('francis')
        self.assertIn('ask_samuel', self.c.talk(f)['options'])
        self.assertNotIn('repeat_hint', self.c.talk(f)['options'])
        fresh = self.visit('samuel')
        self.assertEqual(self.c.talk(s,'ask_for_lead')['code'],'stale')
        self.assertEqual(self.c.talk(fresh,'ask_for_lead')['code'],'heard_in_sleep')

    def test_francis_explicit_close_revokes_wire_and_direct_commands(self):
        c = self.visit('cache')
        self.assertTrue(self.c.observe_ledger(c, observer=self.obs))
        f = self.visit('francis')
        self.assertEqual(self.c.talk(f,'show_ledger')['code'],'ledger_in_view')
        self.assertEqual(self.c.wire_view(f)['code'],'ledger_in_view')
        self.assertEqual(self.c.talk(f,'leave_without_agreement')['code'],'left_without_agreement')
        for action in (None, 'show_ledger','ask_about_entries','leave_without_agreement'):
            with self.subTest(action=action):
                self.assertEqual(self.c.talk(f,action)['code'],'closed')
                self.assertIsNone(self.c.wire_view(f,'ask_about_entries'))
        new = self.visit('francis')
        self.assertEqual(self.c.talk(f,'show_ledger')['code'],'stale')
        self.assertEqual(self.c.talk(new)['code'],'can_show')
        self.assertIsNone(self.c.wire_view(new,'ask_about_entries'))
        self.assertEqual(self.c.talk(new,'show_ledger')['code'],'ledger_in_view')
        self.assertEqual(self.c.talk(new,'ask_about_entries')['code'],'entries_disputed')

    def test_dry_host_come_back_vs_reload_true_player_fact(self):
        c = self.visit('cache')
        self.assertTrue(self.c.observe_ledger(c, observer=self.obs))
        self.assertTrue(self.c.load(2, observer=self.obs))
        f = Scope(2, 1, 1, 'francis')
        self.assertTrue(self.c.observe(f, SEATS['francis'], 2, observer=self.obs))
        self.assertEqual(self.c.talk(c)['code'],'stale')
        self.assertEqual(self.c.talk(f,'show_ledger')['code'],'refused')
        self.assertIsNone(self.c.wire_view(f,'ask_about_entries'))

    def test_actual_regional_cli_rejects_replayed_words_and_allows_fresh_show(self):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_player_step_bench.py'
        command = [sys.executable, '-B', str(script), '--regional']
        trace = subprocess.run(command,
                               input=('3\n1\n1\n1\n1\n1\n1\n2\nЧто значат эти записи?\n'
                                      '1\n3\nЧто значат эти записи?\n1\nЧто значат эти записи?\nq\n'),
                               text=True, capture_output=True, check=True, timeout=5).stdout
        self.assertEqual(trace.count('Этот ход сейчас недоступен'),2)
        self.assertEqual(trace.count('Фрэнсис: Книга передо мной'),1)
        self.assertIn('На этом всё.', trace)
