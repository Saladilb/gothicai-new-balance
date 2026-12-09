import json
from pathlib import Path
import subprocess
import sys
import unittest


class HelpOutcomeAcceptanceTest(unittest.TestCase):
    def run_cli(self,*flags):
        script = Path(__file__).resolve().parents[1] / 'tools' / 'nb_help_outcome_acceptance.py'
        return json.loads(subprocess.check_output([sys.executable,'-B',str(script),'--json',*flags]))

    def test_three_distinct_contracts_from_actual_cli(self):
        rows = self.run_cli()
        self.assertEqual([r['scene'] for r in rows],['herb','valley','island'])
        for r in rows:
            self.assertFalse(any(r[key] for key in ('native_verified','engine_changed','game_actions','shared_save')))
        self.assertEqual([p['result'] for p in rows[0]['points']],
                         ['no_local_errand','parcel_not_delivered','help_acknowledged','ordinary_conversation'])
        self.assertEqual([p['result'] for p in rows[1]['points']],
                         ['stepped_back','refusal_observed','earlier_refusal_only','reaction_told','intention_not_departure'])
        self.assertEqual([p['result'] for p in rows[2]['points']],
                         ['no_local_presence','girion_unseen','firsthand_hall_partial','girion_unseen','sighting_only'])

    def test_there_is_one_current_refusal_and_past_fact_still_works(self):
        r, = self.run_cli('--scene','valley')
        points = {p['stage']:p for p in r['points']}
        self.assertIn('Не трогай',points['observed_current_reply']['text'])
        self.assertNotIn('Не трогай',points['return_no_new_reply']['text'])
        self.assertIn('report_reaction',points['return_no_new_reply']['options'])
        self.assertIn('услышал',points['past_observation_recounted']['text'])
