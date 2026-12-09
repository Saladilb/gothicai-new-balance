import json
from pathlib import Path
import subprocess
import sys
import unittest

from nb_context_dispatch_benchmark import cases, dispatch, sample
from nb_scene_dialogue_wire import RecordingStub, encode
from nb_campaign_route import Route


class ContextDispatchBenchmarkTest(unittest.TestCase):
    def test_exact_packets_equal_apart_from_actually_sent_facts(self):
        for case in cases():
            before, after = RecordingStub(), RecordingStub()
            self.assertEqual(dispatch(case,case.baseline,before),dispatch(case,case.focused,after))
            a, b = [json.loads(s.payloads[0]) for s in (before,after)]
            self.assertEqual(encode(a),before.payloads[0])
            self.assertEqual(encode(b),after.payloads[0])
            self.assertEqual(a.pop('player_input'), b.pop('player_input'))
            self.assertEqual(a.pop('facts'),case.baseline['facts'])
            self.assertEqual(b.pop('facts'),case.focused['facts'])
            self.assertEqual(a,b)

    def test_three_distinct_reducing_zones_and_witness_comparison_not_counted_as_saving(self):
        rows = sample()
        self.assertGreaterEqual(len({r['zone'] for r in rows if r['saved_bytes']>0}),3)
        self.assertTrue(all(r['after_facts']==[r['required']] for r in rows))
        rows = {r['name']:r for r in rows}
        rumor, witness = rows['missing_statement'], rows['missing_witness']
        self.assertEqual((rumor['saved_bytes'],witness['saved_bytes']),(0,0))
        self.assertEqual(rumor['input'],witness['input'])
        self.assertNotEqual(rumor['provenance'],witness['provenance'])
        self.assertNotEqual(rumor['preserved_result']['text'],witness['preserved_result']['text'])
        self.assertEqual(rumor['preserved_result']['next'], ['witness','camp'])
        self.assertEqual(witness['preserved_result']['next'], ['follow_lucia','farm'])

    def test_missing_stale_or_extra_sent_fact_is_not_a_byte_saving(self):
        case = next(cases())
        out = RecordingStub()
        for candidate in (
            dict(case.focused,facts=[]),
            dict(case.focused,facts=[{'id':case.required,'text':'Неверная прежняя реплика'}]),
            dict(case.focused,facts=[*case.focused['facts'],{'id':'foreign.obligation','text':'Не выводить'}]),
            dict(case.focused,result='stale_route',facts=[]),
        ):
            self.assertIsNone(dispatch(case,candidate,out))
        route = Route()
        previous, _ = route.visit('city','harad',1,('harad_orc_task',))
        route.load()
        self.assertIsNone(dispatch(case,route.ask(previous,case.question),out))
        all_cases = {case.name: case for case in cases()}
        self.assertIsNone(dispatch(all_cases['missing_statement'],all_cases['missing_witness'].baseline,out))
        self.assertEqual(out.payloads,[])

    def test_actual_cli_reports_denominator_and_no_false_savings(self):
        command = [sys.executable,'-B',str(Path(__file__).resolve().parents[1] /
                                            'tools' / 'nb_context_dispatch_benchmark.py')]
        rows = json.loads(subprocess.check_output([*command,'--json']))
        self.assertEqual(rows,sample())
        self.assertEqual(len(rows),6)
        text = subprocess.check_output(command,text=True)
        self.assertIn('не токены или задержка',text)
        self.assertIn('Всего:',text)
