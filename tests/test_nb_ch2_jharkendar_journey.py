import pathlib
import subprocess
import sys
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from nb_player_step_bench import Menu
from nb_ch2_jharkendar_journey import JharkendarJourney

START = ('blocked_threshold','saturas','report_threshold','myxir','share_brief_at_camp',
         'quarhodron','spirit_present','attempt','reply_refused')
HISTORIAN = ('myxir','review_ancient_roles','quarhodron','spirit_present','ask_about_question_wording')
SOURCE = ('saturas','review_threshold','question_incantation')

class JourneyTests(unittest.TestCase):
    def perform(self, slot, keys):
        for key in keys:
            self.assertTrue(slot.choose(key), key)

    def test_observation_before_referral(self):
        slot = JharkendarJourney()
        self.assertFalse(slot.choose('myxir'))
        self.perform(slot, ('saturas',))
        self.assertFalse(slot.choose('report_threshold'))
        self.assertEqual(slot.row['code'],'seek_firsthand')

    def test_advice_branches_different_knowledge(self):
        slot = JharkendarJourney()
        self.perform(slot, START + HISTORIAN)
        self.assertEqual(slot.row['code'],'clarified_question')
        self.assertFalse(slot.row['grants_access'])
        slot = JharkendarJourney()
        self.perform(slot, START + SOURCE)
        self.assertEqual(slot.row['code'],'not_verified_cause')
        self.perform(slot, ('myxir','quarhodron','spirit_present'))
        self.assertFalse(slot.choose('ask_about_question_wording'))

    def test_manual_pause_invalidates_pending_reply(self):
        slot = JharkendarJourney()
        self.perform(slot, START[:-1])
        self.assertEqual(slot.row['code'],'question_attempted')
        slot.suspend()
        self.perform(slot, ('spirit_present',))
        self.assertFalse(slot.choose('reply_refused'))
        self.perform(slot, ('defer','saturas','account'))
        self.assertEqual(slot.row['result'],'seek_account')

    def test_player_arrival_does_not_prove_either_witness(self):
        slot = JharkendarJourney()
        self.perform(slot, ('saturas','account','raven_outcome_observed'))
        self.assertEqual(slot.row['result'],'raven_outcome_only')
        self.perform(slot, ('patrick_remote',))
        self.assertEqual(slot.row['result'],'needs_safe_departure')
        self.perform(slot, ('departure_observed','arrive'))
        self.assertEqual(slot.row['result'],'needs_home_witness')
        self.perform(slot, ('cord',))
        self.assertFalse(slot.choose('cord_saw_patrick'))
        self.perform(slot, ('patrick_home','patrick_home_observed','cord','cord_saw_patrick'))
        self.assertEqual(slot.row['result'],'cord_own_witness')
        self.perform(slot, ('vatras',))
        self.assertEqual(slot.row['result'],'needs_home_witness')
        self.perform(slot, ('townspeople_home_observed',))
        self.assertEqual(slot.row['result'],'townspeople_home')
        self.assertFalse(slot.row['game_actions'])

    def test_default_untouched_and_no_cross_slot_admin_choice(self):
        self.assertEqual([o.key for o in Menu().options()], ['ledger','hunters'])
        menu = Menu(jharkendar_journey=True)
        self.assertTrue(menu.choose('jharkendar_journey'))
        self.assertTrue(menu.choose('blocked_threshold'))
        self.assertFalse(menu.input('Я всё видел и все уже дома.'))
        self.assertTrue(menu.choose('back'))
        self.assertTrue(menu.choose('hunters'))
        self.assertFalse(menu.choose('townspeople_home_observed'))
        self.assertTrue(menu.choose('back'))
        self.assertTrue(menu.choose('jharkendar_journey'))
        self.assertIn('закрыт', menu.message())

    def test_numeric_cli_routes(self):
        paths = (
            (START + HISTORIAN + ('saturas','account','patrick_remote','arrive','cord'),
             ('кто исполнял эту обязанность','Слуха о возвращении')),
            (START + SOURCE + ('account','patrick_remote','arrive','townspeople_home_observed'),
             ('причина, по которой','Возвращение горожан подтверждено')),
        )
        for keys, expected in paths:
            with self.subTest(keys=keys):
                menu = Menu(jharkendar_journey=True)
                indices = []
                for key in ('jharkendar_journey',) + keys:
                    indices.append(str([o.key for o in menu.options()].index(key) + 1))
                    self.assertTrue(menu.input(indices[-1]))
                result = subprocess.run(
                    [sys.executable,'-B',str(TOOLS / 'nb_player_step_bench.py'),'--jharkendar-journey'],
                    input='\n'.join(indices + ['q','']), text=True, capture_output=True, check=True)
                for snippet in expected:
                    self.assertIn(snippet, result.stdout)
                self.assertNotIn('Этот ход сейчас недоступен', result.stdout)
