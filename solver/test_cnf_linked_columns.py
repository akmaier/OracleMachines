from dataclasses import replace
from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_linked_columns as rule
from experiments import measure_cnf_linked_columns as measure

Meter = rule.packed.Meter


class LinkedColumnTests(TestCase):
    def assert_model(self, raw, matrix, placement):
        self.assertEqual(len(placement),len(matrix))
        true = {v if j==placement[r] else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
        self.assertTrue(all(any(v in true for v in clause) for clause in raw))

    def test_signed_blocking_and_harmless_link_on_same_matrix(self):
        opts = dict(family='link',height=32,sample=0,seed=1337)
        blocking = measure.old.control_source(dict(opts,link='blocking'))
        harmless = measure.old.control_source(dict(opts,link='neutral'))
        mode,answer = rule.decide(blocking,Meter())
        self.assertEqual((mode,answer.verdict),('linked-columns','unsat'))
        with patch.object(rule.prior,'coordinates',side_effect=AssertionError), patch.object(rule,'anchor_coordinates',side_effect=AssertionError):
            verdict,placement = rule.classify(harmless,answer.evidence,Meter())
        self.assertEqual(verdict,'sat')
        self.assert_model(harmless,answer.evidence['matrix'],placement)

    def test_checker_validates_all_source_rows_and_signed_cells(self):
        rec = dict(family='forced',height=9,blocks=1,order='shuffled',repair=True,seed=39)
        raw = measure.control_source(rec)
        matrix = measure.old.old.control_matrix(9,7,rec['seed'])
        proof = dict(format=rule.FORMAT,matrix=matrix)
        corrupt = [r[:] for r in matrix]
        corrupt[0][0] = -matrix[1][1]
        for invalid in [dict(proof,matrix=corrupt),dict(proof,matrix=matrix[:-1]),dict(proof,truth=True)]:
            with self.assertRaises(ValueError):
                rule.check(raw,invalid,Meter())
        for extra in [[],[True,1],[matrix[0][0]],[-matrix[0][0],123456789],[0,2]]:
            with self.assertRaises(ValueError):
                rule.check([*raw,extra],proof,Meter())
        with self.assertRaises(ValueError):
            rule.check([c for c in raw if set(c)!=set(matrix[0])],proof,Meter())
        extended = raw+[list(reversed(c)) for c in raw]+[[987,-987],matrix[1]+matrix[1][:1],[-matrix[0][0],-matrix[0][1]]]
        self.assertEqual(rule.check(extended,proof,Meter()),'sat')

    def test_lower_masks_and_cross_links_match_exhaustive_placements(self):
        rng = Random(928734)
        h,w = 5,3
        pairs = list(combinations(range(h),2))
        cells = list(product(range(w),range(h)))
        for _ in range(90):
            allowed = [{pair for pair in pairs if rng.randrange(3)==0} for _ in range(w)]
            lower = [[sum(1<<s for s in range(r) if (s,r) in edges) for r in range(h)] for edges in allowed]
            links = [(a,b) for a,b in combinations(cells,2) if a[0]!=b[0] and a[1]!=b[1] and rng.randrange(8)==0]
            def valid(p):
                return (all(p[a]!=p[b] or (a,b) in allowed[p[a]] for a,b in pairs)
                        and all(p[a]!=j or p[b]!=k for (j,a),(k,b) in links))
            expected = any(valid(p) for p in product(range(w),repeat=h))
            verdict,p = rule.linked_packing(lower,links,Meter())
            self.assertEqual(verdict=='sat',expected)
            if expected:
                self.assertTrue(valid(p))

    def test_blocked_singletons_can_require_a_different_maximal_packing(self):
        lower = [[0,1,0,0,0],[0,0,1,6,8],[0,1,0,4,2]]
        links = [((0,0),(2,4)),((0,1),(2,3)),((0,2),(1,0)),((0,2),(1,1)),((0,3),(1,4)),
                 ((0,3),(2,4)),((0,4),(1,3)),((0,4),(2,2)),((1,2),(2,3)),((1,4),(2,0))]
        meter = Meter()
        verdict,p = rule.linked_packing(lower,links,meter)
        self.assertEqual(verdict,'sat')
        self.assertTrue(all(p[a]!=p[b] or lower[p[a]][b] & (1<<a) for a,b in combinations(range(5),2)))
        self.assertTrue(all(p[a]!=j or p[b]!=k for (j,a),(k,b) in links))
        self.assertGreater(meter.counts['blocked_singleton_completion'],0)

    def test_conditional_cache_skips_untouched_components(self):
        rec = dict(family='forced',height=32,blocks=2,order='links-first',repair=False,seed=889)
        raw = measure.control_source(rec)
        proof = dict(format=rule.FORMAT,matrix=measure.old.old.control_matrix(32,28,rec['seed']))
        cached,fresh = Meter(),Meter()
        self.assertEqual(rule.classify(raw,proof,cached),('unsat',None))
        self.assertEqual(rule.classify(raw,proof,fresh,reuse=False),('unsat',None))
        self.assertLess(cached.counts['solve_conditional_component'],fresh.counts['solve_conditional_component'])

    def test_two_quotients_and_one_clause_repairs(self):
        for family,n,counter in [('switch',4,'quotient_variables'),('color',6,'choice_variables')]:
            for repair in (False,True):
                rec = dict(family=family,height=32,blocks=n,order='links-first',repair=repair,seed=13561)
                raw = measure.control_source(rec)
                meter = Meter()
                _,answer = rule.decide(raw,meter)
                self.assertEqual(answer.verdict,'sat' if repair else 'unsat')
                self.assertEqual(meter.counts[counter],n)
                self.assertGreater(meter.counts['prepare_anchor_cells'],0)
                verdict,p = rule.classify(raw,answer.evidence,Meter(),quotient=False)
                self.assertEqual(verdict,answer.verdict)
                if repair:
                    self.assert_model(raw,answer.evidence['matrix'],p)

    def test_tight_quotients_decline_slack_and_ordinary_endpoints(self):
        lower = [[0,1,0,0,0,0],[0,1,0,0,0,0],[0,1,0,0,0,0],[0]*6,[0]*6]
        blocks = rule.prior.components(lower,Meter())
        # A link only involving singleton rows must still permit a raw model.
        verdict,p = rule.linked_packing(lower,[((1,3),(3,4))],Meter())
        self.assertEqual(verdict,'sat')
        self.assertTrue(p[3]!=1 or p[4]!=3)
        slack = [col[:-1] for col in lower]
        self.assertIsNone(rule.choice_quotient(slack,[],blocks,Meter()))
        self.assertIsNone(rule.switch_quotient(lower,[],blocks,Meter()))

    def test_budgets_are_enforced(self):
        rec = dict(family='forced',height=12,blocks=1,order='shuffled',repair=False,seed=532)
        raw = measure.control_source(rec)
        proof = dict(format=rule.FORMAT,matrix=measure.old.old.control_matrix(12,10,rec['seed']))
        for limits in [replace(rule.packed.Limits(),work=50),replace(rule.packed.Limits(),storage=600)]:
            with self.assertRaises(rule.packed.LimitReached):
                rule.check(raw,proof,Meter(limits=limits))

    def test_one_spare_place_between_two_obstructions(self):
        opts = dict(family='slack',height=32,blocks=8,order='shuffled',seed=2026120908)
        for repair,expected in [(False,'unsat'),(True,'sat')]:
            rec = dict(opts,repair=repair)
            raw = measure.control_source(rec)
            w,h,_,_,parts = measure.geometry(rec)
            matrix = measure.old.old.control_matrix(h,w,rec['seed'])
            ref = measure.reference(matrix,raw,parts)
            self.assertEqual((ref['slack'],ref['verdict']),(1,expected))
            meter = Meter()
            _,answer = rule.decide(raw,meter)
            self.assertEqual(answer.verdict,expected)
            self.assertEqual(meter.counts['choice_variables'],0)
