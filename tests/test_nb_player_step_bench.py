from pathlib import Path
import subprocess
import sys
import unittest

from nb_player_step_bench import Menu

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_player_step_bench.py'

class PlayerStepTest(unittest.TestCase):
    def play(self,m,*keys):
        for key in keys:
            self.assertTrue(m.input(key),key)

    def test_ledger_live_decisions_not_presets(self):
        m=Menu()
        self.play(m,'1')
        ledger=m.slots['ledger']
        self.assertFalse(m.input('receipt'))
        self.assertFalse(m.input('select_transfer'))
        self.assertEqual(ledger.host.owner,'hero')
        self.play(m,'show','select_transfer','keep')
        self.assertFalse(m.input('receipt'))
        self.play(m,'visit_other','show','select_transfer')
        self.assertEqual(ledger.host.owner,'hero')
        self.play(m,'receipt')
        self.assertEqual(ledger.host.owner,'thorben')
        self.assertFalse(m.input('receipt'))
        self.play(m,'ask_why_it_matters')
        self.assertEqual(ledger.row['code'],'thorben_gratitude')
        self.play(m,'visit_other')
        self.assertEqual(ledger.row['code'],'no_custody')
        self.assertNotIn('Торбен',m.message())

    def test_valley_rejects_fake_reaction_then_allows_real_choice(self):
        m=Menu(); self.play(m,'2')
        valley=m.slots['hunters']
        self.assertFalse(m.input('report_reaction'))
        self.play(m,'ask_last_seen','check_engrom','offer_help','back_off')
        self.assertFalse(m.input('wait_for_response'))
        self.play(m,'return_camp','report_sighting')
        self.assertFalse(m.input('ask_talbin_plans'))
        self.play(m,'check_direct_reaction','offer_help','wait_for_response','return_camp')
        self.assertFalse(m.input('ask_talbin_plans'))
        self.play(m,'report_reaction','ask_talbin_plans')
        self.assertEqual(valley.row['code'],'intention_not_departure')
        self.assertFalse(valley.row['grants_access'])

    def test_slots_do_not_export_facts_and_inflight_is_retired(self):
        m=Menu(); self.play(m,'1','show','select_transfer','back','2')
        self.assertFalse(m.input('receipt'))
        self.assertNotIn('книг',m.message().lower())
        self.play(m,'ask_last_seen','check_engrom','offer_help','wait_for_response','return_camp','report_reaction','back','1')
        self.assertFalse(m.input('receipt'))
        self.assertNotIn('Энгром',m.message())
        self.assertEqual(m.slots['ledger'].host.owner,'hero')
        self.play(m,'show','select_transfer','receipt','back','2')
        self.assertFalse(m.input('receipt'))
        self.assertEqual(m.slots['hunters'].row['code'],'reaction_told')
        self.play(m,'back','1')
        self.assertEqual(m.slots['ledger'].host.owner,'hanna')

    def test_cli_numbered_interface_and_rejection(self):
        keys='1\n99\n1\n1\n2\nq\n'  # 1 slot, 1 show, 1 select, 2 await receipt
        data=subprocess.check_output([sys.executable,'-B',str(CLI)],input=keys,text=True)
        self.assertIn('Этот ход сейчас недоступен.',data)
        self.assertIn('Показать книгу, не отдавая её',data)
        self.assertIn('Но пока она не у меня',data)
        self.assertIn('Книга у меня.',data)
