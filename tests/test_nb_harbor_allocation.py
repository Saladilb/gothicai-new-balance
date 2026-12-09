import os
from pathlib import Path
import subprocess
import sys
import unittest

from nb_harbor_allocation import Harbor, Plan, ASK

class HarborTests(unittest.TestCase):
    def set_up_actor(self, actor):
        h = Harbor()
        h.select('inspect')
        h.select(actor)
        h.select('share')
        return h

    def test_same_request_different_interests_and_private_knowledge(self):
        h = Harbor()
        h.select('inspect'); h.select('matteo'); h.select('share')
        self.assertIn(ASK + '\nНет раздаче', h.select('ask'))
        h.select('back'); h.select('lares')
        self.assertIn('вслепую', h.select('ask'))
        self.assertNotIn('prepare', h.options())
        h.select('share')
        self.assertIn(ASK + '\nДа.', h.select('ask'))
        self.assertEqual(h.aware, {'matteo', 'lares'})
        self.assertEqual(h.stock, 4)

    def test_ordinary_market_and_direct_gift_differ(self):
        for actor,expected in [('matteo',(2,2,0)),('lares',(2,0,2))]:
            with self.subTest(actor=actor):
                h = self.set_up_actor(actor); h.select('prepare')
                self.assertEqual(h.stock, 4)
                ticket = h.plan
                h.select('confirm')
                self.assertEqual((h.stock,h.ordinary_stock,h.distributed_stock),expected)
                self.assertEqual(h.confirm(ticket),'Передача не подтверждена.')
                self.assertNotIn('prepare', h.options())

    def test_rework_cost_and_partially_recovered_stock(self):
        h = self.set_up_actor('baltram')
        h.select('prepare'); h.select('confirm')
        self.assertEqual((h.stock,h.processed_stock,h.work_fee,h.distributed_stock),(3,2,1,0))
        h.select('back'); h.select('lares'); h.select('share')
        self.assertNotIn('prepare', h.options())

    def test_cancel_or_leave_revokes_exact_ticket(self):
        h = self.set_up_actor('matteo'); h.select('prepare'); ticket = h.plan
        self.assertEqual(h.confirm(Plan(ticket.actor,ticket.use,ticket.text)),'Передача не подтверждена.')
        h.select('cancel'); h.select('prepare'); self.assertIsNot(h.plan,ticket)
        self.assertEqual(h.confirm(ticket),'Передача не подтверждена.')
        ticket = h.plan
        h.select('back'); h.select('matteo')
        self.assertEqual(h.confirm(ticket),'Передача не подтверждена.')
        self.assertEqual(h.stock,4)

    def test_invalid_hands_dont_create_stock_or_local_knowledge(self):
        h = Harbor()
        for invalid in ([],{},None,1,'share','prepare','confirm'):
            self.assertEqual(h.select(invalid),'Этот выбор сейчас недоступен.')
        h.select('matteo')
        self.assertEqual(h.select('share'),'Этот выбор сейчас недоступен.')
        self.assertEqual((h.stock,h.inspected,h.aware),(4,False,set()))
        self.assertIsNone(h.result)

    def test_numeric_main_real_entry_two_alternatives(self):
        root = Path(__file__).resolve().parents[1]
        for actor,marker in [('1','две целые теперь на прилавке'),('3','раздал две целые соседям')]:
            with self.subTest(actor=actor):
                proc = subprocess.run([sys.executable,'-B',str(root/'tools/nb_player_step_bench.py'),'--harbor-allocation'],
                        input='4\n'+actor+'\n2\n2\n2\nq\n',text=True,capture_output=True,encoding='utf-8',
                        env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},timeout=5,check=True)
                self.assertIn(marker,proc.stdout)
                self.assertIn('Не канон',proc.stdout)
