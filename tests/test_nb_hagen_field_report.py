import unittest
from nb_hagen_field_report import FieldReport, FLAGS, PATHS, Scope, ZONE, demo


class TestFieldReport(unittest.TestCase):
    def setUp(self):
        self.observer = object()
        self.report = FieldReport(self.observer)
        self.assertTrue(self.report.load(1, observer=self.observer))
        self.seat = Scope(1, 1, 1, 'hagen')
        self.assertTrue(self.report.enter(self.seat, ZONE, 3, observer=self.observer))

    def snapshot(self, eligible=True, holding=True, saw=False):
        return self.report.snapshot(self.seat, mission_running=eligible,
                                    sealed_dispatch_in_inventory=holding, saw_siege=saw,
                                    observer=self.observer)

    def test_chapter_and_quest_gate(self):
        for path in ('chapter_two', 'inactive_mission', 'dossier_only'):
            self.assertEqual(demo(path)[-1]['code'], 'no_dispatch_presented')
            self.assertNotIn('show_dispatch', demo(path)[-1]['choices'])

    def test_oral_alone(self):
        row = demo('oral_only')[-1]
        self.assertEqual(row['code'], 'oral_not_dispatch')
        self.assertNotIn('show_dispatch', row['choices'])

    def test_hold_is_not_show(self):
        row = demo('letter_held')[-1]
        self.assertIn('show_dispatch', row['choices'])
        self.assertNotIn('ask_priorities', row['choices'])

    def test_real_alternatives(self):
        for path, code in [('show_and_ask', 'separate_questions'), ('show_and_report', 'siege_context'),
                           ('show_and_hold', 'oral_held')]:
            shown, detail = demo(path)
            self.assertEqual(shown['code'], 'dispatch_shown')
            self.assertEqual(detail['code'], code)
        self.assertNotIn('report_siege', demo('show_and_hold')[0]['choices'])

    def test_no_fabricated_observation(self):
        self.assertTrue(self.snapshot())
        self.report.talk(self.seat, 'show_dispatch')
        row = self.report.talk(self.seat, 'report_siege', words='Так точно, я сам видел.')
        self.assertEqual(row['code'], 'supplement_optional')

    def test_wrong_observer_and_non_boolean(self):
        self.assertFalse(self.snapshot(holding=1))
        self.assertFalse(self.report.snapshot(self.seat, mission_running=True,
                                              sealed_dispatch_in_inventory=True,
                                              saw_siege=True, observer=object()))
        self.assertEqual(self.report.talk(self.seat, 'show_dispatch')['code'], 'no_dispatch_presented')

    def test_only_exact_scope_and_location(self):
        self.snapshot()
        self.assertEqual(self.report.talk(Scope(1, 1, 1, 'hagen'), 'show_dispatch')['code'], 'stale')
        self.assertFalse(self.report.enter(Scope(1, 2, 2, 'hagen'), 'port', 3, observer=self.observer))
        self.assertEqual(self.report.talk(self.seat, 'show_dispatch')['code'], 'stale')

    def test_lost_custody_and_replay(self):
        self.snapshot()
        self.assertEqual(self.report.talk(self.seat, 'show_dispatch')['code'], 'dispatch_shown')
        self.assertNotEqual(self.report.talk(self.seat, 'show_dispatch')['code'], 'dispatch_shown')
        self.snapshot(holding=False)
        self.assertEqual(self.report.talk(self.seat, 'report_siege')['code'], 'no_dispatch_presented')

    def test_reload_and_flags(self):
        self.assertEqual([x['code'] for x in demo('reload')], ['dispatch_shown', 'stale', 'no_dispatch_presented'])
        for path in PATHS:
            for row in demo(path):
                self.assertEqual({key: row[key] for key in FLAGS}, FLAGS)
