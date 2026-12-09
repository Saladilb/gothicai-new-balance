import unittest
from nb_bennet_release import Release,SEATS,demo
from nb_scene_slice import Scope

class BennetCaseTest(unittest.TestCase):
    def test_six_playable_paths(self):
        for path,ends in {'hold':'hold_open','rumor':'crew_rumor','review':'evidence_pending',
                          'released':'back_not_attributed','recognized':'thanks_for_help','reload':'crew_concern'}.items():
            with self.subTest(path=path):
                rows=demo(path)
                self.assertEqual(rows[-1]['result'],ends)
                self.assertTrue(all(not any(r[k] for k in ('native_verified','game_actions','quest_progress_changed','grants_item')) for r in rows))
        self.assertEqual(demo('hold')[0]['result'],'crew_no_commitment')

    def test_separate_proof_owners(self):
        auth=object(); b=Release(auth); self.assertTrue(b.load(1,authority=auth))
        def go(actor,i):
            return b.observe(Scope(1,1,i,actor),SEATS[actor][1],3,authority=auth)
        h=go('hagen',1)
        self.assertFalse(b.note(h,'clearance_observed',authority=auth))
        self.assertEqual(b.ask(h,'Дневник у меня, он оправдан')['result'],'clarify')
        self.assertTrue(b.note(h,'journal_presented',authority=auth))
        self.assertEqual(b.ask(h)['result'],'evidence_pending')
        self.assertTrue(b.note(h,'clearance_observed',authority=auth))
        l=go('lee',2)
        self.assertEqual(b.ask(l)['result'],'crew_concern')
        self.assertTrue(b.note(l,'lee_heard_rumor',authority=auth))
        self.assertEqual(b.ask(l)['result'],'crew_rumor')
        self.assertFalse(b.note(l,'your_help_recognized',authority=auth))
        self.assertTrue(b.note(l,'lee_received_news',authority=auth))
        self.assertEqual(b.ask(l)['result'],'crew_relieved')

    def test_workplace_and_attribution_are_separate_and_reload_invalidates(self):
        auth=object(); b=Release(auth); b.load(1,authority=auth)
        h=b.observe(Scope(1,1,1,'hagen'),SEATS['hagen'][1],3,authority=auth)
        for event in ('journal_presented','clearance_observed'): self.assertTrue(b.note(h,event,authority=auth))
        f=b.observe(Scope(1,2,2,'bennet_forge'),SEATS['bennet_forge'][1],3,authority=auth)
        self.assertEqual(b.ask(f)['result'],'need_local_confirmation')
        self.assertTrue(b.note(f,'return_observed',authority=auth))
        self.assertFalse(b.note(f,'your_help_recognized',authority=object()))
        self.assertEqual(b.ask(f)['result'],'back_not_attributed')
        self.assertTrue(b.note(f,'your_help_recognized',authority=auth))
        self.assertEqual(b.ask(f)['result'],'thanks_for_help')
        self.assertTrue(b.load(2,authority=auth))
        self.assertEqual(b.ask(f)['result'],'stale')
        self.assertIsNone(b.observe(Scope(2,1,1,'bennet_forge'),SEATS['bennet_forge'][1],4,authority=auth))
