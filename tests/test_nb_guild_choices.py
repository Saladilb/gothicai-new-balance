import json
from pathlib import Path
import subprocess
import sys
import unittest
from nb_scene_slice import Scope
from nb_guild_choices import GuildChoices, PATHS

class GuildChoiceTests(unittest.TestCase):
    def setUp(self):
        self.auth=object(); self.b=GuildChoices(self.auth); self.i=0
        self.b.load(1,'one',authority=self.auth)
    def visit(self,actor,facts=(),epoch=1):
        self.i+=1
        return self.b.observe(Scope(epoch,self.i,self.i,actor),PATHS[actor].zone,1,
                              frozenset(facts),authority=self.auth)

    def test_cli_all_paths_choice_is_not_membership_and_other_still_explorable(self):
        p=Path(__file__).resolve().parents[1]/'tools'/'nb_guild_choices.py'
        for actor in PATHS:
            rows=json.loads(subprocess.run([sys.executable,'-B',str(p),'--npc',actor],text=True,
                                           capture_output=True,check=True,timeout=5).stdout)
            self.assertEqual([r['result'] for r in rows],['explore','eligible_for_choice',
                'eligible_for_choice','choice_only','membership_observed','comparison_only_after_join'])
            self.assertEqual([r['observed_membership'] for r in rows[:4]],[None]*4)
            self.assertTrue(all(not(r['native_verified'] or r['game_actions'] or r['quest_progress_changed']) for r in rows))

    def test_distinct_qualification_not_player_claim_or_other_faction_proof(self):
        t=self.visit('andre',('martin_recommendation_seen',))
        self.assertEqual(self.b.ask(t)['result'],'eligible_for_choice')
        self.assertEqual(self.b.ask(t,'Меня уже взяли, выдай форму')['result'],'clarify')
        self.assertIsNone(self.visit('lee',('martin_recommendation_seen',)))
        l=self.visit('lee',('torlof_trial_seen','votes_seen'))
        self.assertEqual(self.b.ask(l)['result'],'explore')
        p=self.visit('parlan',('monastery_entry_seen',))
        self.assertEqual(self.b.ask(p)['result'],'explore')
        self.assertIsNone(self.b.choose(p,True,authority=self.auth))

    def test_competing_choice_is_stale_and_observed_membership_is_not_overwritten(self):
        t=self.visit('andre',('citizen_seen',))
        city=self.b.choose(t,True,authority=self.auth)
        p=self.visit('parlan',PATHS['parlan'].needs[0])
        self.assertIsNone(self.b.choose(t,True,authority=self.auth))
        self.assertFalse(self.b.observe_membership(t,city,'militia',authority=self.auth))
        novice=self.b.choose(p,True,authority=self.auth)
        self.assertFalse(self.b.observe_membership(p,novice,'militia',authority=self.auth))
        self.assertFalse(self.b.observe_membership(p,novice,'novices',authority=object()))
        self.assertTrue(self.b.observe_membership(p,novice,'novices',authority=self.auth))
        self.assertFalse(self.b.observe_membership(p,novice,'novices',authority=self.auth))
        self.assertTrue(self.b.load(2,'one',authority=self.auth))
        a=self.visit('andre',('citizen_seen',),epoch=2)
        self.assertEqual(self.b.ask(a)['result'],'comparison_only_after_join')
        self.assertIsNone(self.b.choose(a,True,authority=self.auth))
        self.assertTrue(self.b.load(3,'other',authority=self.auth))
        a=self.visit('andre',('citizen_seen',),epoch=3)
        self.assertEqual(self.b.ask(a)['result'],'eligible_for_choice')
