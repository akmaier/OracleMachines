from collections import Counter
from copy import deepcopy
from itertools import product
from unittest.mock import patch
import json
import unittest
from experiments import cnf_clause_separator as e


class ClauseSeparatorTests(unittest.TestCase):
    def answer(self, source, **options):
        proof,diag=e.discover(source,**options)
        return (None if proof is None else e.check(source,proof)['answer']),proof,diag

    def test_empty_and_tautology_cases(self):
        for source,answer in (([],True),([[]],False),([[5,-5,5]],True)):
            self.assertIs(self.answer(source)[0],answer)

    def test_positive_semantics_and_ternary_refutation(self):
        source=[[1,2],[1],[2]]
        _,proof,_=self.answer(source);self.assertEqual(e.check(source,proof)['model'],{1:True,2:True})
        source=[[v*s for v,s in zip((1,2,3),signs)] for signs in product((-1,1),repeat=3)]
        self.assertIs(self.answer(source)[0],False)

    def test_wide_pure_clause_has_true_message(self):
        source=[list(range(1,25))];answer,proof,diag=self.answer(source)
        self.assertIs(answer,True);self.assertTrue(all(m==[] for m in proof['messages']))
        self.assertEqual(diag['retained_literals'],0)
        self.assertIsNone(e.prior.check(source,e.prior.discover(source)[0])['answer'])

    def test_projection_keeps_neutral_clauses(self):
        clauses=[(-1,3),(1,2),(4,5)]
        self.assertEqual(e.project(e.partition(clauses,1,Counter()),Counter()),[(2,3),(4,5)])

    def test_tautological_resolvents_and_deduplication(self):
        clauses=[(-3,-1),(-2,-1),(1,2),(1,3)]
        self.assertEqual(e.project(e.partition(clauses,1,Counter()),Counter()),[(-3,2),(-2,3)])

    def test_pure_negative_literal(self):
        source=[[-1,2],[-1,-2]];_,proof,_=self.answer(source)
        self.assertFalse(e.check(source,proof)['model'][1])

    def test_false_message_is_distinct_from_true_message(self):
        answer,proof,_=self.answer([[1],[-1]])
        self.assertIs(answer,False);self.assertEqual(proof['messages'],[[[]]])
        proof['messages']=[[]]
        with self.assertRaises(ValueError):e.check([[1],[-1]],proof)

    def test_early_refutation_before_expensive_component(self):
        source=[[99],[-99],list(range(1,19))]
        answer,proof,diag=self.answer(source,work_limit=10)
        self.assertIs(answer,False);self.assertLess(len(proof['messages']),len(proof['order']))
        self.assertEqual(diag['reason'],'empty-message')

    def test_nonempty_prefix_is_unknown(self):
        source=[[1,2],[-1,3]];_,proof,_=self.answer(source)
        proof['messages']=proof['messages'][:1]
        self.assertIsNone(e.check(source,proof)['answer'])

    def test_all_resource_stops(self):
        source=[[1,2],[-1,3],[-2,-3]]
        for kwargs,reason in (({'work_limit':0},'work-limit'),({'pair_limit':0},'pair-limit'),({'message_limit':0},'message-limit'),({'order_limit':0},'order-limit')):
            answer,_,diag=self.answer(source,**kwargs);self.assertIsNone(answer);self.assertEqual(diag['reason'],reason)

    def test_omitted_added_and_malformed_messages(self):
        source=[[1,2],[-1,3],[-2,-3]];_,proof,_=self.answer(source)
        for rows in ([],[[0]],[[True]],[[999]],[[1.0]],proof['messages'][0]*2):
            bad=deepcopy(proof);bad['messages'][0]=rows
            with self.assertRaises(ValueError):e.check(source,bad)

    def test_changed_source_is_rechecked(self):
        source=[[1],[-1]];_,proof,_=self.answer(source)
        with self.assertRaises(ValueError):e.check(source[:-1],proof)
        _,proof,_=self.answer([[1,2]])
        with self.assertRaises(ValueError):e.check([[1,2],[-1],[-2]],proof)

    def test_sparse_support_duplicates_and_disconnected_components(self):
        source=[[101,-909],[101],[15,16],[-16],[888,-888]]
        _,proof,_=self.answer(source)
        result=e.check(source[::-1]+source[:2],proof)
        self.assertTrue(result['answer']);self.assertEqual(set(result['model']),{101,909,15,16,888})

    def test_invalid_source_and_schema(self):
        for source in ([[0]],[[True]],[[1.0]],'cnf'):
            with self.assertRaises(ValueError):e.discover(source)
        _,proof,_=self.answer([[1,2]])
        for key,value in (('order',[1]),('order',[True,2]),('messages',None),('empty',1),('format','bad')):
            bad=deepcopy(proof);bad[key]=value
            with self.assertRaises(ValueError):e.check([[1,2]],bad)
        for kwargs in ({'work_limit':-1},{'pair_limit':True},{'message_limit':1.2}):
            with self.assertRaises(ValueError):e.discover([],**kwargs)

    def test_empty_clause_requires_source_certificate(self):
        with self.assertRaises(ValueError):e.check([[]],dict(format=e.FORMAT,empty=False,order=[],messages=[]))

    def test_cold_checker_does_not_call_projection_or_discovery(self):
        source=[[1,2],[-1,3],[-2,-3]];_,proof,_=self.answer(source)
        with patch.object(e,'discover',side_effect=AssertionError),patch.object(e,'project',side_effect=AssertionError),patch.object(e,'partition',side_effect=AssertionError),patch.object(e.prior.prior,'min_fill',side_effect=AssertionError):
            self.assertTrue(e.check(source,json.loads(json.dumps(proof)))['answer'])


if __name__=='__main__':unittest.main()
