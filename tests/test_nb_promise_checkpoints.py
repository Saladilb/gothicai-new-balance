import subprocess
import sys
import unittest
from pathlib import Path

from nb_promise_checkpoints import Run, Workbench


class PromiseChecks(unittest.TestCase):
    def moves(self, bench, *keys):
        for k in keys:
            self.assertTrue(bench.choose(k), (k, bench.options()))

    def test_jack_unasked_and_refusal_of_promise_not_failure(self):
        w = Workbench()
        self.moves(w,'jack','decline','save_a','reopen','accept','load_a')
        self.assertEqual(w.runs['jack'].status,'declined')
        self.assertFalse(w.choose('report'))

    def test_jack_reversible_positive_and_negative(self):
        w=Workbench()
        self.moves(w,'jack','accept','visit','request','observe_ok','return','save_a')
        self.assertNotIn('известно Джеку', w.message())
        self.moves(w,'report','save_b')
        self.assertIn('отплытие не подтверждено',w.message())
        self.moves(w,'load_a','report','load_b')
        self.assertEqual(w.runs['jack'].status,'kept')
        self.moves(w,'home','nefarius')
        self.assertFalse(w.choose('load_b'))

    def test_request_revoke_but_confirmed_response_survives_return(self):
        w=Workbench()
        self.moves(w,'jack','accept','visit','request','save_a','load_a')
        self.assertFalse(w.choose('observe_no'))
        self.moves(w,'request','home','nefarius','home','jack')
        self.assertFalse(w.choose('observe_no'))
        self.moves(w,'request','observe_no','home','jack','return','report')
        self.assertEqual(w.runs['jack'].status,'not_fulfilled')
        self.assertIn('другого капитана',w.message())

    def test_nefarius_wait_then_delivery_and_rollback(self):
        w=Workbench()
        self.moves(w,'nefarius','accept','visit','request','observe_no','return','report')
        self.assertIn('Договор остаётся в силе',w.message())
        self.moves(w,'visit','request','observe_ok','return','save_a')
        self.assertFalse(w.choose('report'))
        self.assertIn('не принял фрагменты',w.message())
        self.moves(w,'handoff')
        self.assertIn('Передача фрагментов подтверждена',w.message())
        self.moves(w,'load_a','cancel')
        self.assertIn('Ни передачи',w.message())
        self.assertFalse(w.choose('handoff'))

    def test_checkpoints_revoke_unresolved_post_load_and_reject_wrong_identity(self):
        with self.assertRaises(ValueError):
            Run.resume('jack', ('nefarius', ('accept',)))
        with self.assertRaises(ValueError):
            Run.resume('jack', ('jack', ('accept','report')))
        with self.assertRaises(ValueError):
            Run.resume('jack', ('jack', ('accept','visit','request')))
        with self.assertRaises(ValueError):
            Run.resume('jack', ('jack', ['accept']))

    def test_actual_numeric_cli_jack_rewind_and_other_slot(self):
        p=Path(__file__).resolve().parents[1]/'tools/nb_player_step_bench.py'
        result=subprocess.run([sys.executable,'-B',str(p),'--promise-checkpoints'],
                              input='1\n1\n1\n1\n1\n1\n4\n2\n3\n7\n2\nq\n',
                              text=True,capture_output=True,check=True)
        self.assertIn('Ты задал вопрос, но ответа ещё нет.',result.stdout)
        self.assertIn('Согласие Брайана теперь известно Джеку.',result.stdout)
        self.assertIn('Нефариус: Здесь мы пока ни о чём не договаривались.',result.stdout)
        self.assertNotIn('недоступен.',result.stdout)

    def test_actual_numeric_cli_nefarius_rewind_and_cancel(self):
        p=Path(__file__).resolve().parents[1]/'tools/nb_promise_checkpoints.py'
        result=subprocess.run([sys.executable,'-B',str(p)],
                              input='2\n1\n1\n1\n1\n1\n4\n2\n3\n3\nq\n',
                              text=True,capture_output=True,check=True)
        self.assertIn('Нефариус: Я ещё не принял фрагменты.',result.stdout)
        self.assertIn('Передача фрагментов подтверждена.',result.stdout)
        self.assertIn('Ни передачи фрагментов, ни начала ритуала',result.stdout)
        self.assertNotIn('недоступен.',result.stdout)
