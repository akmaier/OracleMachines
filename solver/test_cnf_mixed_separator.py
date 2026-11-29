from collections import Counter
from copy import deepcopy
from itertools import product
from unittest.mock import patch
import json
import unittest
from experiments import cnf_mixed_separator as e


def proof(order,*messages):return dict(format=e.FORMAT,empty=False,order=order,messages=[dict(kind=k,data=d) for k,d in messages])


class MixedSeparatorTests(unittest.TestCase):
    def answer(self,source,**options):
        p,d=e.discover(source,**options)
        return (None if p is None else e.check(source,p)['answer']),p,d

    def test_empty_formula_clause_and_tautology(self):
        for source,answer in (([],True),([[]],False),([[5,-5]],True)):
            self.assertIs(self.answer(source)[0],answer)

    def test_table_and_clause_children_recompose(self):
        source=[[1,3],[-1,3],[2,-3],[-2,-3]]
        p=proof([1,2,3],('table',[[True]]),('clause',[[-3]]),('table',[]))
        self.assertIs(e.check(source,p)['answer'],False)

    def test_nonconstant_table_converts_to_exact_blocking_clauses(self):
        source=[[1,3],[-1,3],[2,-3],[-2,-3]]
        p=proof([1,2,3],('table',[[True]]),('clause',[[-3]]),('clause',[[]]))
        c=Counter();self.assertIs(e.check(source,p,c)['answer'],False)
        self.assertGreater(c['mixed_conversion_tuple_tests'],0)

    def test_true_table_folds_back_to_clause_message(self):
        p=proof([1,2],('table',[[False],[True]]),('clause',[]));c=Counter()
        self.assertTrue(e.check([[1,2]],p,c)['answer']);self.assertGreater(c['mixed_constant_table_folds'],0)

    def test_false_table_folds_back_to_false_clause(self):
        p=proof([1,2],('table',[]),('clause',[[]]))
        self.assertFalse(e.check([[1],[-1],[1,2]],p)['answer'])

    def test_conversion_admission_precedes_enumeration(self):
        c=Counter();active,charge=e.cnf_inputs(1,[[],[]],[[],[0]],[[2],[]],[dict(kind='table',data=[[True]])],c,0)
        self.assertIsNone(active);self.assertEqual(charge,4);self.assertEqual(c['mixed_conversion_tuple_tests'],0)

    def test_wide_parent_requires_nonconstant_conversion(self):
        source=[[1,2],[-1,2],list(range(2,25))]
        answer,p,d=self.answer(source)
        self.assertTrue(answer);self.assertGreater(d['conversion_units'],0)
        answer,_,d=self.answer(source,conversion_limit=0)
        self.assertIsNone(answer);self.assertTrue(d['blocked']['conversion_blocked'])

    def test_wide_pure_clause_stays_compact(self):
        answer,p,d=self.answer([list(range(1,25))])
        self.assertTrue(answer);self.assertEqual(d['table_messages'],0);self.assertEqual(d['retained_clause_units'],0)

    def test_positive_semantics_and_ternary_refutation(self):
        _,p,_=self.answer([[1,2],[1],[2]]);self.assertEqual(e.check([[1,2],[1],[2]],p)['model'],{1:True,2:True})
        source=[[v*s for v,s in zip((1,2,3),signs)] for signs in product((-1,1),repeat=3)]
        self.assertFalse(self.answer(source)[0])

    def test_early_refutation_before_wide_component(self):
        answer,p,_=self.answer([[99],[-99],list(range(1,19))],state_limit=2,work_limit=0)
        self.assertFalse(answer);self.assertLess(len(p['messages']),len(p['order']))

    def test_incomplete_nonfalse_prefix_remains_unknown(self):
        source=[[1,2],[-1,3],[-2,-3]];_,p,_=self.answer(source);p['messages']=p['messages'][:1]
        self.assertIsNone(e.check(source,p)['answer'])

    def test_zero_and_order_limits(self):
        for options in ({'state_limit':0,'work_limit':0},{'bag_limit':0,'message_limit':0,'pair_limit':0},{'order_limit':0}):
            self.assertIsNone(self.answer([[1,2],[-1,3],[-2,-3]],**options)[0])

    def test_force_each_representation(self):
        source=[[1,2],[-1,3],[-2,-3]]
        for options in ({'state_limit':0},{'work_limit':0}):self.assertTrue(self.answer(source,**options)[0])

    def test_corrupt_table_and_clause_messages(self):
        source=[[1,3],[-1,3],[2,-3],[-2,-3]]
        p=proof([1,2,3],('table',[[True]]),('clause',[[-3]]),('table',[]))
        for index,rows in ((0,[[False]]),(0,[[1]]),(0,[[True],[True]]),(0,[[True,False]]),(1,[[3]]),(1,[[0]]),(1,[[False]]),(1,[[999]])):
            bad=deepcopy(p);bad['messages'][index]['data']=rows
            with self.assertRaises(ValueError):e.check(source,bad)

    def test_omitted_converted_constraint_rejected(self):
        source=[[1,2],[-1,2],[-2,3]]
        p=proof([1,2,3],('table',[[True]]),('clause',[[3]]),('clause',[]))
        self.assertTrue(e.check(source,p)['answer'])
        p['messages'][1]['data']=[]
        with self.assertRaises(ValueError):e.check(source,p)

    def test_source_edits_are_rechecked(self):
        source=[[1],[-1]];_,p,_=self.answer(source)
        with self.assertRaises(ValueError):e.check(source[:-1],p)
        _,p,_=self.answer([[1,2]])
        with self.assertRaises(ValueError):e.check([[1,2],[-1],[-2]],p)

    def test_sparse_variables_duplicates_and_components(self):
        source=[[101,-909],[101],[15,16],[-16],[888,-888]];_,p,_=self.answer(source)
        result=e.check(source[::-1]+source[:2],p);self.assertTrue(result['answer']);self.assertEqual(set(result['model']),{101,909,15,16,888})

    def test_bad_input_schema_and_limits(self):
        for source in ([[0]],[[True]],[[1.0]],'cnf'):
            with self.assertRaises(ValueError):e.discover(source)
        _,p,_=self.answer([[1,2]])
        for key,value in (('order',[1]),('order',[True,2]),('messages',None),('empty',1),('format','bad')):
            bad=deepcopy(p);bad[key]=value
            with self.assertRaises(ValueError):e.check([[1,2]],bad)
        for options in ({'conversion_limit':True},{'work_limit':-1},{'state_limit':1.1}):
            with self.assertRaises(ValueError):e.discover([],**options)

    def test_raw_empty_clause_requires_empty_certificate(self):
        with self.assertRaises(ValueError):e.check([[]],proof([]))

    def test_cold_checker_disables_selection_and_construction(self):
        source=[[1,2],[-1,2],list(range(2,25))];_,p,_=self.answer(source)
        with patch.object(e,'discover',side_effect=AssertionError),patch.object(e,'choose',side_effect=AssertionError),patch.object(e,'make_table',side_effect=AssertionError),patch.object(e.prior,'project',side_effect=AssertionError),patch.object(e.prior.prior.prior,'min_fill',side_effect=AssertionError):
            self.assertTrue(e.check(source,json.loads(json.dumps(p)))['answer'])


if __name__=='__main__':unittest.main()
