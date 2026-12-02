from dataclasses import replace
from itertools import combinations
from random import Random
import unittest

from experiments import measure_cnf_conditioned_columns as cases

rule = cases.rule


def repeated_columns(width):
    rows = [(0,1),(2,3),(4,5)]
    domains = [list(range(width)),[0,1],[2,3]]
    owner = [0,0,1,1,2,2]+[-1]*(width-3)
    links = [((1,2),(3,4))]
    links += [((j,0),(0,2)) for j in range(1,width)]
    links += [((j,0),(2,4)) for j in range(width) if j!=2]
    return width+3,width,rows,domains,owner,links


class ConditionedColumnTests(unittest.TestCase):
    def test_equal_residuals_run_the_implication_solver_once(self):
        args = repeated_columns(30)
        counts, repeated = {},{}
        cached_meter,uncached_meter = rule.packed.Meter(),rule.packed.Meter()
        self.assertEqual(rule.choices.condition_column(*args,cached_meter,counts),('unsat',None))
        self.assertEqual(rule.choices.condition_column(*args,uncached_meter,repeated,reuse=False),('unsat',None))
        self.assertEqual(counts['tested_columns'],30)
        self.assertGreater(counts['reused_conflicts'],20)
        self.assertEqual(counts['residual_solves'],1)
        self.assertGreater(repeated['residual_solves'],20)
        self.assertLess(cached_meter.work,uncached_meter.work)

    def test_interrupted_exhaustion_cannot_prove_unsat(self):
        args = repeated_columns(20)
        meter = rule.packed.Meter()
        rule.choices.condition_column(*args,meter,{})
        limited = rule.packed.Meter(limits=replace(rule.packed.Limits(),work=meter.work-1))
        with self.assertRaises(rule.packed.LimitReached):
            rule.choices.condition_column(*args,limited,{})

    def test_two_exceptional_rows_can_have_either_verdict(self):
        for motif in ('two-wide','two-isolated'):
            for edit,raw,matrix in cases.variants(motif,8,4,914,small=True):
                stats = {}
                result,_ = rule.classify(raw,dict(format=rule.choices.CONDITIONED_FORMAT,matrix=matrix),
                                         rule.packed.Meter(),stats)
                self.assertEqual(stats['column_boundary'],'multiple-exceptions')
                expected = cases.previous.reference(raw,matrix)['expected']
                self.assertEqual(expected,'unsat' if edit=='critical' else 'sat')
                self.assertIn(result,(expected,'open'))

    def test_single_exception_against_independent_enumeration(self):
        rng = Random(197911)
        h,w = 7,4
        rows = [(0,1),(2,3),(4,5)]
        owner = [0,0,1,1,2,2,-1]
        for trial in range(160):
            wide = trial % 2 == 0
            domains = [rng.sample(range(w),rng.randint(1,2)) for _ in rows]
            if wide:
                domains[0] = rng.sample(range(w),rng.randint(3,4))
            matrix = [[(r*w+j+1)*rng.choice([-1,1]) for j in range(w)] for r in range(h)]
            allowed = {(j,*g) for g,domain in zip(rows,domains) for j in domain}
            raw = [r.copy() for r in matrix]
            raw += [[-matrix[a][j],-matrix[b][j]] for j in range(w) for a,b in combinations(range(h),2)
                    if (j,a,b) not in allowed]
            links = [] if wide else [((0,6),(1,2))]
            for _ in range(15):
                a,b = rng.sample(range(6 if wide else 7),2)
                j,k = rng.sample(range(w),2)
                links.append(((j,a),(k,b)))
            raw.extend([[-matrix[a][j],-matrix[b][k]] for (j,a),(k,b) in links])
            verdict,placement = rule.choices.condition_column(h,w,rows,domains,owner,links,rule.packed.Meter(),{})
            self.assertEqual(verdict,cases.previous.reference(raw,matrix)['expected'])
            if placement is not None:
                cases.stars.old.parent.verify_model(raw,matrix,placement)

    def test_old_formats_and_signed_one_clause_edits(self):
        for edit,raw,matrix in cases.previous.variants('third-column',8,4,884,small=True):
            for format_id,method in ((rule.choices.FORMAT,'clique'),(rule.choices.CONDITIONED_FORMAT,'conditioned-column')):
                stats = {}
                verdict,placement = rule.classify(raw,dict(format=format_id,matrix=matrix),rule.packed.Meter(),stats)
                self.assertEqual((stats['method'],verdict),(method,'unsat' if edit=='critical' else 'sat'))
                if placement is not None:
                    cases.stars.old.parent.verify_model(raw,matrix,placement)
