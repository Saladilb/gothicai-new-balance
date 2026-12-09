import subprocess
import sys
import unittest
from pathlib import Path

from nb_workshop_access import REGIONS, Workshop

class WorkshopTests(unittest.TestCase):
    def test_advice_remains_available_even_after_an_alternative_paid(self):
        w=Workshop(REGIONS['city'])
        w.step('visit_0')
        self.assertIn('край',w.step('ask'))
        self.assertEqual(w.material,[True,True])
        w.step('accept');w.step('host');w.step('visit_1')
        self.assertIn('полосу',w.step('ask'))
        self.assertNotIn('accept',w.options())
        self.assertEqual(w.material,[False,True])

    def test_cannot_confirm_paid_attempt_without_observed_work(self):
        w=Workshop(REGIONS['city'])
        w.step('visit_0');w.step('accept')
        self.assertIn('не проверена',w.step('rush'))
        w.step('host')
        self.assertIn('ничего не разрешает',w.step('confirm'))
        self.assertIsNone(w.access)
        self.assertEqual(w.trace,[('spent',0)])

    def test_repair_preserves_material_and_access_stays_specific(self):
        w=Workshop(REGIONS['farm'])
        w.step('visit_1');w.step('accept');w.step('rush');w.step('inspect')
        self.assertEqual(w.material,[True,False])
        w.step('host');w.step('confirm')
        w.step('visit_0');self.assertIsNone(w.step('benefit'))
        w.step('host');w.step('visit_1');self.assertIn('стяжку',w.step('benefit'))
        self.assertIsNone(w.step('benefit'))
        self.assertEqual(w.trace,[('spent',1),('checked',1),('granted',1),('used',1)])

    def test_switch_consumes_old_material_voids_evidence_and_not_unlimited(self):
        w=Workshop(REGIONS['city'])
        w.step('visit_0');w.step('accept');w.step('inspect');w.step('host');w.step('return')
        self.assertEqual(w.material,[False,True]);self.assertEqual(w.tests,[False,False])
        self.assertIsNone(w.step('confirm'))
        w.step('visit_1');w.step('accept');w.step('host')
        self.assertIsNone(w.step('return'))
        self.assertIn('Не вижу',w.step('confirm'))

    def test_invalid_choice_no_mutation(self):
        w=Workshop(REGIONS['city'])
        for inp in (None,2,{},'inspect','accept','visit_4'):
            self.assertIsNone(w.step(inp))
        self.assertEqual(w.trace,[])

    def cli(self, script):
        root=Path(__file__).resolve().parents[1]
        return subprocess.check_output([sys.executable,'-B',str(root/'tools/nb_player_step_bench.py'),'--workshop-access'],input=script,text=True)

    def test_numeric_city_success_and_isolated_farm(self):
        s=self.cli('1\n2\n4\n4\n5\n3\n4\n2\n4\n1\n2\n3\n4\nq\n')
        for text in ('пригодность не проверена','Доступ только у наставника Харад','На этом добровольная проба закончена','Ходжес: материал принят'):
            self.assertIn(text,s)
        self.assertEqual(s.count('Доступ только у наставника'),1)

    def test_numeric_farm_switch_uses_distinct_one_time_reward(self):
        s=self.cli('2\n2\n4\n5\n3\n5\n3\n4\n5\n3\n4\n3\n4\nq\n')
        for text in ('Старое сырьё израсходовано','Доступ только у наставника Ходжес','осмотреть свою пробную стяжку'):
            self.assertIn(text,s)
