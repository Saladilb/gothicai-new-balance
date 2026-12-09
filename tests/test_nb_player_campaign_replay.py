from pathlib import Path
import subprocess
import sys
import unittest

from nb_player_campaign import Run

CLI = Path(__file__).resolve().parents[1] / 'tools' / 'nb_player_campaign.py'


def run(words):
    return subprocess.run([sys.executable,'-B',str(CLI)],input=words,text=True,
                          capture_output=True,check=True,timeout=10).stdout


class PlayerCampaignReplayTest(unittest.TestCase):
    def test_same_entry_repeats_two_distinct_hosts_then_resumes(self):
        text = run('3\n2\nr\nrecognized\n4\nr\nb\n5\nr\n2\nq\n')
        self.assertIn('Повтор: глава 2. Сводка из рудников',text)
        self.assertIn('В главе 2 доступны: 1. Доложить неполное',text)
        self.assertIn('Все три доклада сверены.',text)
        self.assertIn('Повтор отменён. Следующий снимок на месте.',text)
        self.assertIn('Повтор: глава 3. Дело Беннета',text)
        self.assertEqual(text.count('Сравнение закончено.'),2)
        self.assertIn('Глава 5. Корабль и Ирдората',text)
        self.assertNotIn('seek_fajeth',text)
        self.assertNotIn('ask_about_letter',text)
        self.assertIn('отдельно спросить Гаронда о письме',text)
        self.assertIn('Беннет:',text)
        self.assertIn('Ли:',text)

    def test_revisit_does_not_skip_or_import_and_valid_invalid_remain_local(self):
        r = Run()
        with self.assertRaises(ValueError):
            r.revisit('partial')
        self.assertEqual(r.cursor,0)
        r.choose('decline')
        original = r.choose('hold')
        with self.assertRaises(ValueError):
            r.revisit('recognized')
        self.assertEqual(r.cursor,2)
        new = r.revisit('resolved')
        self.assertEqual(r.cursor,2)
        self.assertEqual(original['chapter'],new['chapter'])
        self.assertEqual(original['trace'][-1]['result'],'hold_conclusion')
        self.assertEqual(new['trace'][-1]['result'],'discuss_letter')
        self.assertFalse(new['imports_previous_facts'])
        self.assertEqual(r.choose('recognized')['trace'][-1]['result'],'thanks_for_help')
        self.assertEqual(r.revisit('rumor')['trace'][-1]['result'],'crew_rumor')
        self.assertEqual(r.cursor,3)

    def test_final_snapshot_can_be_replayed_and_eof_exits_cleanly(self):
        text = run('3\n1\n1\n1\nr\n4\n')
        self.assertIn('Последний снимок завершён',text)
        self.assertIn('Повтор: глава 5. Корабль и Ирдората',text)
        self.assertIn('Мы уже на Ирдоратах',text)
        self.assertEqual(text.count('Последний снимок завершён'),2)
