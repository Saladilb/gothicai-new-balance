import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from nb_midgame_decision_map import model, render, investigate

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'tools'/'nb_midgame_decision_map.py'
MAP=ROOT/'DECISION_MAP.ru.md'

class DecisionMapTest(unittest.TestCase):
    def test_exact_package_map_is_generated_from_fixtures(self):
        data=subprocess.check_output([sys.executable,'-B',str(CLI)])
        self.assertEqual(MAP.read_bytes(),data)
        actual=subprocess.check_output([sys.executable,'-B',str(CLI),'--check',str(MAP)])
        self.assertIn(b'exact match',actual)
        with tempfile.TemporaryDirectory() as d:
            drift=Path(d)/'drift.md'; drift.write_bytes(data+b'\n')
            self.assertNotEqual(subprocess.run([sys.executable,'-B',str(CLI),'--check',str(drift)],
                                              capture_output=True).returncode,0)

    def test_actual_successors_and_independent_topics(self):
        result=model()
        self.assertFalse(result['native_verified'])
        self.assertFalse(result['fixture_continuation_across_benches'])
        cards={c['id']:c for c in result['cards']}
        ids=lambda key: [o['id'] for o in cards[key]['options']]
        self.assertEqual(ids('unpresented'),[])
        self.assertEqual(ids('document'),['verify_destination'])
        self.assertEqual(cards['document']['successor']['option'],'verify_destination')
        self.assertEqual(cards['witness']['successor']['option'],'follow_lucia')
        self.assertEqual(ids('mine_wait'),['check_departure'])
        self.assertEqual(ids('mine_left'),['ask_water_mages'])
        self.assertEqual(ids('hero_here'),['seek_home_witness'])
        self.assertEqual(ids('group_here'),['check_farm'])
        self.assertEqual(ids('cord_saw'),['ask_vatras'])
        for c in cards.values():
            if c['bench']=='return':
                self.assertIsNone(c['successor'])
                self.assertEqual(c['control'],'conversation_topic_only')
            self.assertIn('d78aec9d5364c45b204f6f72edb56ea6b6399acb/',c['source'])

    def test_one_window_and_drift_checks(self):
        data=subprocess.check_output([sys.executable,'-B',str(CLI),'--window','mainland','--format','json'])
        self.assertEqual([x['window'] for x in json.loads(data)['cards']],['mainland']*3)
        rows=investigate('witness')
        report=next(row for row in rows if row['node']=='report')
        report['options']=['verify_destination']
        with patch('nb_midgame_decision_map.investigate',return_value=rows):
            with self.assertRaisesRegex(ValueError,'decision drift'):
                model()
        self.assertIn('не проверялся',render(model('mainland')))
