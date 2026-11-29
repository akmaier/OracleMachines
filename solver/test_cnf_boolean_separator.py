from collections import Counter
from copy import deepcopy
from itertools import product
from unittest.mock import patch
import json
import unittest
from experiments import cnf_boolean_separator as e


class BooleanSeparatorTests(unittest.TestCase):
    def test_arbitrary_ternary_sat_and_unsat(self):
        sources=[[[1,2,3],[-1,-2,-3]],[[sign*v for sign,v in zip(signs,(1,2,3))] for signs in product((-1,1),repeat=3)]]
        for source,expected in zip(sources,(True,False)):
            proof,diag=e.discover(source)
            self.assertTrue(diag['syntax_covered']);self.assertIs(e.check(source,proof)['answer'],expected)

    def test_positive_interaction_needs_multiple_true_choices(self):
        source=[[1,2],[1],[2]]
        self.assertIsNone(e.prior.discover(source)[0])
        proof,_=e.discover(source)
        self.assertEqual(e.check(source,proof)['model'],{1:True,2:True})

    def test_empty_formula_clause_and_tautology(self):
        for source,expected in (([],True),([[]],False),([[1,1,-1]],True)):
            proof,_=e.discover(source);self.assertIs(e.check(source,proof)['answer'],expected)

    def test_source_empty_clause_cannot_use_regular_certificate(self):
        proof=dict(format=e.FORMAT,empty=False,order=[],tables=[])
        with self.assertRaises(ValueError):e.check([[]],proof)

    def test_sparse_signed_support_and_duplicate_replay(self):
        source=[[-101,7009,34],[101,-7009],[-34,101],[999,-999]]
        proof,_=e.discover(source)
        got=e.check(source[::-1]+source[:2],proof)
        self.assertTrue(got['answer']);self.assertEqual(set(got['model']),{101,7009,34,999})

    def test_early_empty_message_before_large_bag(self):
        source=[[99],[-99],list(range(1,19))]
        proof,diag=e.discover(source)
        self.assertEqual(diag['reason'],'empty-message')
        self.assertGreater(diag['maximum_bag_states'],e.BAG_LIMIT)
        self.assertLess(len(proof['tables']),len(proof['order']))
        self.assertIs(e.check(source,proof)['answer'],False)

    def test_positive_prefix_is_unknown(self):
        source=[[1,2,3],[-1,-2,-3]];proof,_=e.discover(source)
        proof['tables'].pop();self.assertIsNone(e.check(source,proof)['answer'])

    def test_state_and_bag_limits_preserve_unknown(self):
        source=[[1,2,3]]
        for kwargs in ({'state_limit':0},{'state_limit':8},{'bag_limit':4}):
            proof,diag=e.discover(source,**kwargs)
            self.assertTrue(diag['syntax_covered']);self.assertIsNone(e.check(source,proof)['answer'])

    def test_order_limit_does_not_reject_syntax(self):
        proof,diag=e.discover([[1,2,3]],order_limit=0)
        self.assertIsNone(proof);self.assertTrue(diag['syntax_covered']);self.assertEqual(diag['reason'],'order-limit')

    def test_corrupt_live_dead_and_foreign_rows(self):
        source=[[1,2,3]];proof,_=e.discover(source)
        for rows in ([],[[0,1]],[[True]],proof['tables'][0]*2,proof['tables'][0][::-1]):
            bad=deepcopy(proof);bad['tables'][0]=rows
            with self.assertRaises(ValueError):e.check(source,bad)

    def test_invalid_order_and_schema(self):
        source=[[1,2,3]];proof,_=e.discover(source)
        for key,value in (('order',[1,2]),('order',[1,1,2]),('order',[True,2,3]),('tables',None),('empty',1),('format','bad')):
            bad=deepcopy(proof);bad[key]=value
            with self.assertRaises(ValueError):e.check(source,bad)

    def test_source_addition_and_deletion_are_checked(self):
        source=[[1,2,3],[-1],[-2],[-3]];proof,_=e.discover(source)
        self.assertIs(e.check(source,proof)['answer'],False)
        with self.assertRaises(ValueError):e.check(source[:-1],proof)
        source=[[1,2],[1]];proof,_=e.discover(source)
        with self.assertRaises(ValueError):e.check(source+[[-1]],proof)

    def test_complete_clause_scope_is_checked(self):
        clauses,graph=e.layout([[1,2,3]],Counter())
        order=[1,2,3]
        with self.assertRaises(ValueError):e.prepare(clauses,{1:set(),2:set(),3:set()},order,Counter())
        seps,children,buckets=e.prepare(clauses,graph,order,Counter())
        self.assertEqual(sum(map(len,buckets)),len(clauses));self.assertEqual(set(seps[0]),{2,3})

    def test_disconnected_components(self):
        source=[[1,2],[-1,2],[10,11,12],[-10,-11]]
        proof,_=e.discover(source);self.assertTrue(e.check(source,proof)['answer'])

    def test_invalid_raw_input_and_limits(self):
        for source in ([[0]],[[True]],[[1.0]],'cnf'):
            with self.assertRaises(ValueError):e.discover(source)
        for kwargs in ({'bag_limit':True},{'state_limit':-1},{'order_limit':1.0}):
            with self.assertRaises(ValueError):e.discover([],**kwargs)

    def test_cold_check_without_discovery_or_construction(self):
        source=[[1,2,3],[-1],[-2],[-3]];proof,_=e.discover(source)
        with patch.object(e,'discover',side_effect=AssertionError),patch.object(e,'make_table',side_effect=AssertionError),patch.object(e.prior,'min_fill',side_effect=AssertionError):
            self.assertIs(e.check(source,json.loads(json.dumps(proof)))['answer'],False)


if __name__=='__main__':unittest.main()
