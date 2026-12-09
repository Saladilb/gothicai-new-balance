import unittest
from nb_scene_slice import Fact, Group, Scope, context_slice
from nb_relevant_context import SpeechRule, scoped_context
from nb_relevance_bench import fixtures, render

class ContextBudgetTest(unittest.TestCase):
    def test_scoped_budget_and_critical_coverage(self):
        rows=render()
        self.assertEqual(len(rows),7)
        for row in rows:
            self.assertTrue(row['critical_preserved'])
            self.assertLessEqual(row['after_bytes'],row['before_bytes'])
            self.assertLessEqual(row['after_facts'],row['before_facts'])
            self.assertTrue(set(row['required']) <= set(row['after_ids']))
            self.assertFalse(set(row['before_ids']+row['after_ids']) & {'stale','private','leak'})
        self.assertGreater(sum(r['before_bytes']-r['after_bytes'] for r in rows),0)
        self.assertEqual({r['scene'] for r in rows if r['before_bytes']==r['after_bytes']},{'reload','all_needed'})

    def test_review_lanes_are_byte_for_byte_equivalent_in_payload_and_refs(self):
        _,scope,facts,_=next(fixtures())
        extra=(Fact(scope,'action',Group.ACTION,'Точное условие действия.'),)
        for hints in (('promise',),('world_action',),('world_action','promise'),()):
            self.assertEqual(scoped_context(scope,scope,hints,facts+extra,rule=SpeechRule(('persona',))),
                             context_slice(scope,scope,hints,facts+extra))

    def test_stale_private_or_wrong_actor_cannot_become_critical(self):
        _,scope,facts,_=next(fixtures())
        for key in ('private','stale','leak','unknown'):
            result=scoped_context(scope,scope,('speech',),facts,rule=SpeechRule((key,)))
            self.assertFalse(result.complete)
            self.assertEqual(result.model_payload(),[])
        with self.assertRaisesRegex(ValueError,'stale_or_wrong_scene'):
            scoped_context(scope,Scope(1,1,1,'xardas'),('speech',),facts,rule=SpeechRule(('persona',)))

    def test_group_capacity_cannot_drop_a_required_fact_silently(self):
        s=Scope(1,1,1,'xardas')
        facts=tuple(Fact(s,key,Group.LOCAL,'Условия, которые нельзя молча отбросить.') for key in ('a','b','c'))
        ans=scoped_context(s,s,('speech',),facts,rule=SpeechRule(('a','b','c')))
        self.assertFalse(ans.complete)
        self.assertEqual(ans.model_payload(),[])

    def test_supplement_never_displaces_required_fact(self):
        s=Scope(1,1,1,'xardas')
        facts=tuple(Fact(s,key,Group.LOCAL,'Условия.',i) for i,key in enumerate(('a','b','c')))
        ans=scoped_context(s,s,('speech',),facts,rule=SpeechRule(('c','b'),('a',)))
        self.assertTrue(ans.complete)
        self.assertEqual([x['id'] for x in ans.model_payload()],['c','b'])
