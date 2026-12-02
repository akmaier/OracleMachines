from dataclasses import replace
from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_sampled_permissions as rule
from experiments import measure_cnf_sampled_permissions as measure

Meter = rule.packed.Meter


def satisfies(source,matrix,placement):
    values = {abs(v):(v>0)==(placement[r]==j) for r,row in enumerate(matrix) for j,v in enumerate(row)}
    return all(any(values.get(abs(v),False)==(v>0) for v in clause) for clause in source)


class SampledPermissionTests(TestCase):
    def test_partial_columns_survive_scrambled_and_grouped_orders(self):
        for order in (0,1):
            rec = dict(family='three-blocks',height=64,seed=91023,sample=order,repair=False)
            raw = measure.boundary.control_source(rec)
            meter = Meter()
            proof = rule.recover(raw,meter,*rule.suitable(raw,meter))
            self.assertIsNotNone(proof)
            self.assertGreater(meter.counts['probe_grouped_exclusion' if order else 'sample_exclusion'],0)
            with patch.object(rule,'recover',side_effect=AssertionError):
                self.assertEqual(rule.check(raw,proof,Meter()),'unsat')
                repaired = measure.boundary.control_source(dict(rec,repair=True))
                verdict,placement = rule.classify(repaired,proof,Meter())
            self.assertEqual(verdict,'sat')
            self.assertTrue(satisfies(repaired,proof['matrix'],placement))

    def test_exact_capacity_agrees_with_enumerated_signed_placements(self):
        rng = Random(88021)
        for h in (4,8):
            w = 3
            matrix = [[(-1 if rng.randrange(2) else 1)*(1+r*w+j) for j in range(w)] for r in range(h)]
            all_edges = [[-col[a],-col[b]] for col in zip(*matrix) for a,b in combinations(range(h),2)]
            for k in range(12):
                raw = [*matrix,*rng.sample(all_edges,rng.randrange(len(all_edges)+1))]
                if k%3==0:
                    raw.extend([[-matrix[0][0],-matrix[1][1]],[-matrix[0][0],-matrix[0][1]]])
                raw += [list(reversed(raw[-1])),[1001,-1001]]
                proof = dict(format=rule.FORMAT,matrix=matrix)
                verdict,placement = rule.classify(raw,proof,Meter())
                expected = any(satisfies(raw,matrix,p) for p in product(range(w),repeat=h))
                self.assertEqual(verdict,'sat' if expected else 'unsat')
                if placement is not None:
                    self.assertTrue(satisfies(raw,matrix,placement))

    def test_matching_and_disjoint_private_optima_use_same_bound_index(self):
        for family in ('incomparable','cycles','edge'):
            for variant in ('short','edit'):
                rec = dict(family=family,scale=3,variant=variant,seed=2026121420)
                _,raw,expected = measure.control(rec)
                trace = {}
                mode,answer = rule.decide(raw,Meter(),trace=trace)
                self.assertEqual((mode,answer.verdict),('sampled-permissions',expected))
                meter = Meter()
                value,placement = rule.classify(raw,answer.evidence,meter)
                self.assertEqual(value,expected)
                self.assertEqual(meter.counts['bind_linked_exclusion'],sum(len(c)==2 for c in raw)*13)
                self.assertGreater(meter.counts['pair_resource_graph' if family=='incomparable' else 'index_private_support'],0)
                if placement is not None:
                    self.assertTrue(satisfies(raw,answer.evidence['matrix'],placement))

    def test_all_binary_source_bounds_the_cost_of_declining(self):
        meter = Meter()
        self.assertIsNone(rule.suitable([[-1,-2]]*100_000,meter))
        self.assertEqual(meter.work,4*rule.MAX_WIDTH_PROBES_PER_END)

    def test_matrix_missing_demands_rogue_clauses_and_meter_limits(self):
        h,w = 6,4
        matrix = [[1+r*w+j for j in range(w)] for r in range(h)]
        raw = matrix+[[-c[a],-c[b]] for c in zip(*matrix) for a,b in combinations(range(h),2)]
        proof = dict(format=rule.FORMAT,matrix=matrix)
        for source in (raw[1:],raw+[[]],raw+[[True,-2]],raw+[[-1,999]]):
            with self.assertRaises(ValueError):
                rule.check(source,proof,Meter())
        with self.assertRaises(ValueError):
            rule.check(raw,dict(proof,verdict='sat'),Meter())
        for limits in (replace(rule.packed.Limits(),work=20),replace(rule.packed.Limits(),storage=600)):
            with self.assertRaises(rule.packed.LimitReached):
                rule.check(raw,proof,Meter(limits=limits))
