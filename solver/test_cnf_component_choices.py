from dataclasses import replace
from itertools import combinations
from random import Random
import unittest

from experiments import measure_cnf_component_choices as cases

rule = cases.rule


def classify(raw,matrix):
    stats = {}
    verdict,placement = rule.classify(raw,dict(format=rule.choices.FORMAT,matrix=matrix),rule.packed.Meter(),stats)
    if placement is not None:
        cases.stars.old.parent.verify_model(raw,matrix,placement)
    return verdict,placement,stats


class BinaryComponentTests(unittest.TestCase):
    def test_column_collision_chain_changes_on_one_signed_clause(self):
        for edit,raw,matrix in cases.variants('collision-chain',9,4,581,small=True):
            verdict,_,stats = classify(raw,matrix)
            self.assertEqual(verdict,'unsat' if edit=='critical' else 'sat')
            self.assertEqual((stats['method'],stats['column_collisions']),('binary-components',2))
            self.assertNotIn('vertices',stats)

    def test_third_column_can_be_the_only_solution(self):
        for edit,raw,matrix in cases.variants('third-column',8,4,581,small=True):
            verdict,placement,stats = classify(raw,matrix)
            self.assertEqual(stats['choice_boundary'],'wider-domain')
            self.assertEqual(verdict,'unsat' if edit=='critical' else 'sat')
            if placement is not None:
                self.assertEqual(placement[:4],[2]*4)

    def test_failed_singleton_extension_leaves_both_verdicts_possible(self):
        for edit,raw,matrix in cases.variants('linked-singleton',8,4,581,small=True):
            verdict,_,stats = classify(raw,matrix)
            expected = cases.reference(raw,matrix)['expected']
            self.assertEqual(expected,'unsat' if edit=='critical' else 'sat')
            self.assertEqual(stats['choice_boundary'],'singleton-extension')
            self.assertIn(verdict,(expected,'open'))

    def test_two_isolated_endpoints_are_checked_after_matching(self):
        rows,domains = [(0,1),(2,3)], [[0],[1]]
        # Both spare columns can hold either remaining row. The proposed lift
        # assigns row 4 to 2 and row 5 to 3, which violates the raw link.
        stats = {}
        result = rule.choices.binary_placement(6,4,rows,domains,[0,0,1,1,-1,-1],
                      [((2,4),(3,5))],rule.packed.Meter(),stats)
        self.assertIsNone(result)
        self.assertEqual(stats['choice_boundary'],'singleton-extension')

    def test_units_and_shared_columns_against_all_small_placements(self):
        rng = Random(93320)
        h,w = 7,4
        for _ in range(120):
            matrix = [[(r*w+j+1)*rng.choice([-1,1]) for j in range(w)] for r in range(h)]
            domains = [rng.sample(range(w),rng.randint(1,2)) for _ in range(3)]
            groups = [(2*i,2*i+1) for i in range(3)]
            lower = {(j,*g) for g,domain in zip(groups,domains) for j in domain}
            raw = [r.copy() for r in matrix]
            raw += [[-matrix[a][j],-matrix[b][j]] for j in range(w) for a,b in combinations(range(h),2)
                    if (j,a,b) not in lower]
            for _ in range(15):
                a,b = rng.sample(range(h),2)
                j,k = rng.sample(range(w),2)
                raw.append([-matrix[a][j],-matrix[b][k]])
            verdict,_,_ = classify(raw,matrix)
            self.assertIn(verdict,(cases.reference(raw,matrix)['expected'],'open'))

    def test_original_certificate_and_budget_remain_available(self):
        _,raw,matrix = next(cases.variants('collision-chain',9,4,581,small=True))
        stats = {}
        verdict,_ = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),rule.packed.Meter(),stats)
        self.assertEqual((verdict,stats['method']),('sat','clique'))
        meter = rule.packed.Meter(limits=replace(rule.packed.Limits(),work=5))
        with self.assertRaises(rule.packed.LimitReached):
            rule.choices.binary_placement(6,4,[(0,1),(2,3)],[[0,1],[2,3]],[0,0,1,1,-1,-1],
                                          [((0,0),(2,2))],meter,{})
