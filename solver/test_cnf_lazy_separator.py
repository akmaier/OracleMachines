from collections import Counter
from copy import deepcopy
from itertools import product
from unittest.mock import patch
import json
import unittest
from experiments import cnf_lazy_separator as e


class LazySeparatorTests(unittest.TestCase):
    def compare_summary(self,pivot,buckets,children,seps,messages,limit=None):
        stats,debit=e.summary(len(buckets)-1,pivot,buckets,children,seps,messages,Counter(),limit)
        active,expected=e.prior.cnf_inputs(len(buckets)-1,buckets,children,seps,messages,Counter(),limit)
        self.assertEqual(debit,expected)
        if active is None:self.assertIsNone(stats)
        else:self.assertEqual(stats,e.prior.estimates(active,pivot,Counter())[1:])
        return stats,debit

    def test_single_table_exact_polarities(self):
        self.compare_summary(2,[[],[]],[[],[0]],[[2,3],[]],[dict(kind='table',data=[[False,False],[True,False]])])

    def test_same_scope_uses_live_intersection_not_union(self):
        ms=[dict(kind='table',data=[[False,False],[False,True]]),dict(kind='table',data=[[False,True],[True,True]])]
        stats,_=self.compare_summary(2,[[],[],[]],[[],[],[0,1]],[[2,3],[2,3],[]],ms)
        self.assertEqual(stats[0],2)

    def test_different_scope_orders_are_aligned(self):
        ms=[dict(kind='table',data=[[False,False],[True,False]]),dict(kind='table',data=[[False,False],[False,True]])]
        self.compare_summary(2,[[],[],[]],[[],[],[0,1]],[[2,3],[3,2],[]],ms)

    def test_explicit_clause_overlap_is_deduplicated(self):
        ms=[dict(kind='table',data=[[True,False],[True,True]])];c=Counter()
        stats,_=e.summary(1,2,[[],[(2,3),(-3,2),(-2,3)]],[[],[0]],[[2,3],[]],ms,c)
        self.assertEqual(c['lazy_duplicate_explicit_clauses'],2)
        expected,_=self.compare_summary(2,[[],[(2,3),(-3,2),(-2,3)]],[[],[0]],[[2,3],[]],ms)
        self.assertEqual(stats,expected)

    def test_disjoint_live_sets_keep_all_full_scope_blockers(self):
        ms=[dict(kind='table',data=[[False,False]]),dict(kind='table',data=[[True,True]])]
        stats,_=self.compare_summary(2,[[],[],[]],[[],[],[0,1]],[[2,3],[2,3],[]],ms)
        self.assertEqual(stats[0],4) # Do not simplify the old proposal into one empty clause.

    def test_distinct_scopes_do_not_collapse(self):
        ms=[dict(kind='table',data=[[False,True]]),dict(kind='table',data=[[True,False]])]
        self.compare_summary(2,[[],[],[]],[[],[],[0,1]],[[2,3],[2,4],[]],ms)

    def test_neutral_scope_and_clause_children(self):
        ms=[dict(kind='table',data=[[False,True]]),dict(kind='clause',data=[[2,5],[-2,6],[3,4]])]
        self.compare_summary(2,[[],[],[(2,5)]],[[],[],[0,1]],[[3,4],[2,3,4,5,6],[]],ms)

    def test_true_false_tables_match_original_constant_folding(self):
        for rows in ([],[[False],[True]]):
            self.compare_summary(2,[[],[(2,3)]],[[],[0]],[[2],[]],[dict(kind='table',data=rows)])

    def test_failed_conversion_admission_does_not_scan_live_cells(self):
        c=Counter();stats,debit=e.summary(1,2,[[],[]],[[],[0]],[[2],[]],[dict(kind='table',data=[[True]])],c,0)
        self.assertIsNone(stats);self.assertEqual(debit,4);self.assertEqual(c['lazy_live_cells'],0)

    def test_summary_never_materializes_forbidden_tuples(self):
        rows=[list(r) for r in product((False,True),repeat=8) if r[0]]
        with patch.object(e.prior,'cnf_inputs',side_effect=AssertionError):
            stats,debit=e.summary(1,2,[[],[]],[[],[0]],[list(range(2,10)),[]],[dict(kind='table',data=rows)],Counter())
        self.assertEqual(stats[0],0);self.assertGreater(debit,0)

    def test_table_choice_avoids_conversion_but_preserves_virtual_debit(self):
        source=[[1,2],[-1,2],[-2,3]]
        old,od=e.prior.discover(source);new,nd=e.discover(source)
        self.assertEqual(old,new);self.assertEqual(od['conversion_units'],nd['conversion_units'])
        self.assertGreater(nd['avoided_conversion_units'],0)
        self.assertTrue(e.check(source,new)['answer'])

    def test_wide_parent_keeps_required_conversion(self):
        source=[[1,2],[-1,2],list(range(2,25))]
        old,od=e.prior.discover(source);new,nd=e.discover(source)
        self.assertEqual(old,new);self.assertGreater(nd['materialized_conversion_units'],0)
        self.assertTrue(e.check(source,new)['answer'])

    def test_limits_preserve_original_prefix_and_diagnostics(self):
        source=[[1,2],[-1,2],list(range(2,20))]
        for opts in ({},{'conversion_limit':0},{'state_limit':0},{'work_limit':0},{'work_limit':0,'state_limit':0},{'order_limit':0}):
            old,od=e.prior.discover(source,**opts);new,nd=e.discover(source,**opts)
            self.assertEqual(old,new)
            self.assertTrue(all(nd[k]==v for k,v in od.items()))

    def test_small_sat_unsat_empty_and_tautology(self):
        for source,answer in (([],True),([[]],False),([[1,-1]],True),([[1,2],[1],[2]],True),([[1],[-1]],False)):
            p,_=e.discover(source);self.assertIs(e.check(source,p)['answer'],answer)

    def test_source_edits_and_bad_payloads_still_rejected(self):
        source=[[1],[-1]];p,_=e.discover(source)
        with self.assertRaises(ValueError):e.check(source[:-1],p)
        bad=deepcopy(p);bad['messages'][0]['data']=[[True]]
        with self.assertRaises(ValueError):e.check(source,bad)

    def test_invalid_inputs_and_limits(self):
        for source in ([[0]],[[True]],[[1.0]],'cnf'):
            with self.assertRaises(ValueError):e.discover(source)
        for opts in ({'conversion_limit':True},{'work_limit':-1},{'state_limit':1.2}):
            with self.assertRaises(ValueError):e.discover([],**opts)

    def test_cold_check_uses_unchanged_checker(self):
        source=[[1,2],[-1,2],list(range(2,25))];p,_=e.discover(source)
        self.assertIs(e.check,e.prior.check)
        with patch.object(e,'discover',side_effect=AssertionError),patch.object(e,'summary',side_effect=AssertionError),patch.object(e,'choose',side_effect=AssertionError),patch.object(e.prior,'discover',side_effect=AssertionError):
            self.assertTrue(e.check(source,json.loads(json.dumps(p)))['answer'])


if __name__=='__main__':unittest.main()
