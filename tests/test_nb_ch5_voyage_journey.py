import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from nb_player_step_bench import Menu

class VoyageJourneyTests(unittest.TestCase):
    def entered(self):
        m=Menu(voyage_journey=True)
        self.assertTrue(m.choose('voyage_journey'))
        return m

    def moves(self,m,*moves):
        for step in moves:
            self.assertTrue(m.choose(step), (step,m.message()))

    def candidate(self, who, visit):
        return visit,'resolve',who,'confirm_terms','consent','select','girion'

    def test_quay_negative_invalidates_and_leaving_needs_fresh_confirmation(self):
        m=self.entered()
        self.assertFalse(m.input('Я уже приплыл на Ирдораты'))
        self.assertFalse(m.choose('arrival'))
        self.moves(m,*self.candidate('jack','brian'),'captain_present','crew_checked','ship_checked')
        self.assertIn('ещё у причала',m.message())
        self.moves(m,'negative')
        self.assertFalse(m.choose('arrival'))
        self.moves(m,'captain_present','back','voyage_journey')
        self.assertFalse(m.choose('arrival'))
        self.moves(m,'captain_present','crew_checked','ship_checked','arrival')
        self.assertIn('Мы уже на Ирдоратах',m.message())

    def test_counterpart_and_consent_independent(self):
        m=self.entered()
        self.moves(m,'brian','resolve','jorgen')
        self.assertFalse(m.choose('confirm_terms'))
        self.assertFalse(m.choose('select'))
        self.moves(m,'pyrokar','resolve','jorgen','confirm_terms')
        self.assertFalse(m.choose('select'))
        self.moves(m,'consent','select','withdraw','girion')
        self.assertFalse(m.choose('captain_present'))
        self.assertIn('Сначала реши',m.message())

    def test_changing_captain_uses_new_quay_receipt_and_default_unaffected(self):
        m=self.entered()
        self.moves(m,*self.candidate('jack','brian'),'captain_present','crew_checked','ship_checked',
                   *self.candidate('jorgen','pyrokar'))
        self.assertFalse(m.choose('arrival'))
        self.moves(m,'captain_present','crew_checked','ship_checked')
        self.assertEqual(m.slots[m.active].receipt.captain,'jorgen')
        self.assertNotIn('voyage_journey',{o.key for o in Menu().options()})

    def test_two_paths_on_real_numeric_entry(self):
        for who, visit in [('jack','brian'),('jorgen','pyrokar')]:
            m=Menu(voyage_journey=True)
            seq=[]
            for move in ('voyage_journey',*self.candidate(who,visit),'captain_present',
                         'crew_checked','ship_checked','arrival'):
                seq.append(str([o.key for o in m.options()].index(move)+1))
                self.assertTrue(m.input(seq[-1]))
            result=subprocess.run([sys.executable,'-B',str(ROOT/'tools/nb_player_step_bench.py'),
                                   '--voyage-journey'],input='\n'.join((*seq,'q','')),
                                  text=True,capture_output=True,check=True)
            self.assertIn('Пока мы ещё у причала',result.stdout)
            self.assertIn('Мы уже на Ирдоратах',result.stdout)
            self.assertNotIn('Этот ход сейчас недоступен',result.stdout)
