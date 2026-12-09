import subprocess
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from nb_player_step_bench import Menu


class HunterJourneyTests(unittest.TestCase):
    def open(self):
        menu = Menu(hunter_journey=True)
        self.assertTrue(menu.choose('hunter_journey'))
        self.assertEqual(menu.slots['hunter_journey'].row['native_verified'], False)
        return menu

    def follow(self, menu, *keys):
        for key in keys:
            self.assertTrue(menu.choose(key), (key, menu.message()))

    def test_own_reply_requires_offer_and_observation(self):
        menu = self.open()
        self.follow(menu, 'camp', 'last', 'engrom', 'see', 'offer', 'backoff', 'talbin')
        self.assertFalse(menu.choose('response'))
        self.follow(menu, 'sighting', 'engrom', 'offer', 'hear', 'talbin', 'response', 'plan')
        self.assertIn('Его отказ услышан', menu.message())
        self.assertFalse(menu.choose('arrive'))

    def test_stay_blocks_travel_without_changing_account(self):
        menu = self.open()
        self.follow(menu, 'camp', 'plan', 'stay')
        self.assertFalse(menu.choose('pass'))
        self.assertIn('Останусь', menu.message())
        self.follow(menu, 'plan')
        self.assertIn('ничего не знаю', menu.message())

    def test_passage_fresh_presence_and_separate_arrival(self):
        menu = self.open()
        self.follow(menu, 'camp', 'plan', 'pass', 'check', 'return', 'pass')
        self.assertFalse(menu.choose('start'))
        self.follow(menu, 'check', 'start')
        self.assertIn('Прибытие не наблюдалось', menu.message())
        self.follow(menu, 'arrive')
        self.assertIn('за перевалом', menu.message())
        self.assertNotIn('умер', menu.message())

    def test_slots_cancel_pending_help_and_no_knowledge_leak(self):
        menu = self.open()
        self.follow(menu, 'camp', 'engrom', 'see', 'offer', 'back', 'hunters')
        self.assertNotIn('обоих за перевал', menu.message())
        self.follow(menu, 'back', 'hunter_journey', 'engrom')
        self.assertFalse(menu.choose('hear'))

    def cli(self, keys):
        # Compute actual numeric selections from this same public interface.
        menu = Menu(hunter_journey=True)
        steps = []
        for key in keys:
            steps.append(str([o.key for o in menu.options()].index(key)+1))
            self.assertTrue(menu.choose(key))
        return subprocess.run([sys.executable, '-B', str(TOOLS / 'nb_player_step_bench.py'), '--hunter-journey'],
                              input='\n'.join(steps+['q','']), capture_output=True, text=True, check=True).stdout

    def test_numeric_cli_on_distinct_outcomes(self):
        stays = self.cli(('hunter_journey','camp','engrom','see','backoff','talbin','sighting','stay'))
        moves = self.cli(('hunter_journey','camp','engrom','see','offer','hear','talbin','response',
                          'plan','pass','check','start','arrive'))
        self.assertIn('Останусь у костра', stays)
        self.assertNotIn('мы за перевалом', stays)
        self.assertIn('Его отказ услышан', moves)
        self.assertIn('мы за перевалом', moves)
