from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_pedro_escort_choice import Escort, SEATS, Scope

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_pedro_escort_choice.py'

class EscortChoiceTest(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=Escort(self.auth); self.i=0
        self.assertTrue(self.b.load(1,observer=self.auth))

    def go(self,actor):
        self.i+=1; s=Scope(1,self.i,self.i,actor)
        self.assertTrue(self.b.observe(s,SEATS[actor],6,observer=self.auth))
        return s

    def test_choice_is_not_arrival_clue_or_permission(self):
        c=self.go('pedro_cell')
        self.assertNotEqual(self.b.say(c,'offer_escort')['code'],'escort_discussed')
        self.b.say(c,'ask_terms')
        self.assertEqual(self.b.say(c,'offer_escort')['code'],'escort_discussed')
        self.assertFalse(self.b.note(c,'pedro_near_ship',observer=self.auth))
        p=self.go('pedro_ship')
        self.assertEqual(self.b.say(p,'ask_hall',player_words='Мы у корабля')['code'],'no_local_presence')
        self.assertFalse(self.b.note(replace(p),'pedro_near_ship',observer=self.auth))
        self.assertFalse(self.b.note(p,'pedro_near_ship',observer=object()))
        self.assertTrue(self.b.note(p,'pedro_near_ship',observer=self.auth))
        self.assertFalse(self.b.note(p,'pedro_near_ship',observer=self.auth))
        self.assertEqual(self.b.say(p,'ask_hall')['code'],'firsthand_hall_partial')
        self.assertFalse(self.b.say(p,'ask_hall')['grants_access'])
        self.assertEqual(self.b.say(p,'heard_enough')['options'],('ordinary_ship_chat',))
        self.assertEqual(self.b.say(p,'ask_hall')['code'],'heard_enough')

    def test_withdraw_has_no_receipt_but_resume_is_allowed(self):
        c=self.go('pedro_cell')
        self.b.say(c,'ask_terms'); self.b.say(c,'offer_escort')
        self.assertEqual(self.b.say(c,'leave_for_now')['options'],('ask_terms',))
        p=self.go('pedro_ship')
        self.assertFalse(self.b.note(p,'pedro_near_ship',observer=self.auth))
        c=self.go('pedro_cell')
        self.b.say(c,'ask_terms'); self.b.say(c,'offer_escort')
        p=self.go('pedro_ship')
        self.assertTrue(self.b.note(p,'pedro_near_ship',observer=self.auth))

    def test_girion_only_own_sighting_and_reload(self):
        c=self.go('pedro_cell')
        self.b.say(c,'ask_terms'); self.b.say(c,'offer_escort')
        p=self.go('pedro_ship')
        self.assertTrue(self.b.note(p,'pedro_near_ship',observer=self.auth))
        self.b.say(p,'ask_hall')
        g=self.go('girion')
        self.assertEqual(self.b.say(g,'ask_where_seen')['options'],('check_locally',))
        self.assertTrue(self.b.note(g,'girion_saw_pedro',observer=self.auth))
        after=self.b.say(g,'ask_where_seen')
        self.assertEqual(after['options'],('ask_pedro_directly',))
        self.assertNotIn('ход',after['text'])
        self.assertTrue(self.b.load(2,observer=self.auth))
        self.assertEqual(self.b.say(g)['code'],'stale')
        next_g=Scope(2,1,1,'girion')
        self.assertTrue(self.b.observe(next_g,SEATS['girion'],6,observer=self.auth))
        self.assertFalse(self.b.note(next_g,'girion_saw_pedro',observer=self.auth))
        self.assertEqual(self.b.say(next_g)['code'],'girion_unseen')

    def test_eight_real_cli_paths(self):
        results={'defer':'held','offer_only':'escort_discussed','withdraw':'held','hall':'firsthand_hall_partial',
                 'coast':'coast_inference','interrogation':'firsthand_interrogation','enough':'heard_enough',
                 'reload':'stale'}
        for path,goal in results.items():
            with self.subTest(path=path):
                data=subprocess.check_output([sys.executable,'-B',str(CLI),'--path',path],text=True)
                rows=[json.loads(line) for line in data.splitlines()]
                self.assertIn(goal,[r['code'] for r in rows])
                self.assertTrue(all(not r['engine_changed'] and not r['native_verified'] and
                                    not r['grants_access'] for r in rows))
