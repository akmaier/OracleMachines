from dataclasses import replace
from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_shared_row_boundary as rule
from experiments import measure_cnf_shared_row_boundary as measure

Meter = rule.packed.Meter


class SharedBoundaryTests(TestCase):
    def test_permutation_covers_the_source_once(self):
        for size in (1,2,7,32,63,64,65,215,1004):
            self.assertEqual(sorted(rule.sample_positions(size,Meter())),list(range(size)))

    def test_single_edit_flips_56_row_verdict_using_same_matrix(self):
        missing = dict(family='crossed',height=56,repair=False,sample=1,seed=1337)
        raw = measure.control_source(missing)
        repaired = measure.control_source(dict(missing,repair=True))
        meter = Meter()
        mode,answer = rule.decide(raw,meter)
        self.assertEqual((mode,answer.verdict),('shared-row-boundary','unsat'))
        self.assertLess(meter.counts['sample_boundary_clause']//2,len(raw)//2)
        self.assertGreater(meter.counts['inferred_boundary_cell'],0)
        with patch.object(rule,'coordinates',side_effect=AssertionError):
            self.assertEqual(rule.check(raw,answer.evidence,Meter()),'unsat')
            verdict,placement = rule.classify(repaired,answer.evidence,Meter())
        self.assertEqual(verdict,'sat')
        matrix = answer.evidence['matrix']
        true = {v if j==placement[r] else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
        self.assertTrue(all(any(v in true for v in clause) for clause in repaired))

    def test_shared_column_can_join_previously_disconnected_row_sets(self):
        # The last column can choose either pair and therefore couples both components.
        lower = [[0,1,0,0],[0,0,0,4],[0,1,0,4]]
        self.assertEqual(len(rule.components(lower,Meter())),1)
        self.assertEqual(rule.packing(lower,Meter())[0],2)

    def test_three_separate_deficits_and_one_repair(self):
        for repair,expected in [(False,'unsat'),(True,'sat')]:
            rec = dict(family='three-blocks',height=20,repair=repair,sample=0,seed=1203)
            raw = measure.control_source(rec)
            proof = rule.coordinates(raw,16,Meter())
            split,joined = Meter(),Meter()
            self.assertEqual(rule.classify(raw,proof,split)[0],expected)
            self.assertEqual(rule.classify(raw,proof,joined,factor=False)[0],expected)
            self.assertEqual(split.counts['boundary_component'],3)
            self.assertGreater(split.counts['reuse_boundary_relation'],0)
            self.assertLess(split.counts['combine_boundary_option'],joined.counts['combine_boundary_option'])
            self.assertLess(split.peak,joined.peak)

    def test_cliques_and_packings_match_exhaustive_placements(self):
        rng = Random(21881)
        h,w = 5,3
        pairs = list(combinations(range(h),2))
        for _ in range(90):
            allowed = [{pair for pair in pairs if rng.randrange(3)==0} for _ in range(w)]
            lower = [[sum(1<<s for s in range(r) if (s,r) in edges) for r in range(h)] for edges in allowed]
            for graph,edges in zip(lower,allowed):
                options,_ = rule.sharing_options(graph,Meter())
                expected = {sum(1<<i for i in rows) for size in range(2,h+1)
                            for rows in combinations(range(h),size) if all(pair in edges for pair in combinations(rows,2))}
                self.assertEqual(len(options),len(expected))
                self.assertEqual(set(options),expected)
            satisfiable = any(all(p[a]!=p[b] or (a,b) in allowed[p[a]] for a,b in pairs)
                              for p in product(range(w),repeat=h))
            self.assertEqual(w+rule.packing(lower,Meter())[0]>=h,satisfiable)

    def test_every_signed_clause_and_matrix_row_is_bound(self):
        raw = measure.rectangles.generated(3,5,[(0,0,1),(1,2,3)],811)
        proof = rule.coordinates(raw,3,Meter())
        self.assertEqual(rule.check(raw,proof,Meter()),'sat')
        matrix = proof['matrix']
        broken = [r[:] for r in matrix]
        broken[0][0] = -broken[1][0]
        for damage in [dict(proof,matrix=broken),dict(proof,matrix=matrix[:2]+matrix[3:]),dict(proof,truth=True)]:
            with self.assertRaises(ValueError):
                rule.check(raw,damage,Meter())
        for clause in [[],[False,0],[matrix[0][0]],[-matrix[0][0],-matrix[1][1]],['bad']]:
            with self.assertRaises(ValueError):
                rule.check([*raw,clause],proof,Meter())
        missing = [c for c in raw if set(c)!=set(matrix[0])]
        with self.assertRaises(ValueError):
            rule.check(missing,proof,Meter())
        repeated = [*raw,raw[0],matrix[0]+matrix[0][:1],[987654,-987654]]
        self.assertEqual(rule.check(repeated,proof,Meter()),'sat')

    def test_one_intercolumn_clause_can_block_or_preserve_the_only_pairing(self):
        for link,expected in [('uncoupled',True),('blocking',False),('neutral',True)]:
            rec = dict(family='link',height=9,sample=0,link=link,seed=1337)
            matrix = measure.old.control_matrix(9,7,rec['seed'])
            raw = measure.control_source(rec)
            conflicts = {frozenset((-c[0],-c[1])) for c in raw if len(c)==2}
            def place(i,selected):
                if i==len(matrix):
                    return True
                return any(place(i+1,selected+[v]) for v in matrix[i]
                           if all(frozenset((v,w)) not in conflicts for w in selected))
            self.assertEqual(place(0,[]),expected)
            self.assertEqual(measure.reference(matrix,raw)['capacity']>=len(matrix),expected)
            if link!='uncoupled':
                with self.assertRaises(ValueError):
                    rule.check(raw,dict(format=rule.FORMAT,matrix=matrix),Meter())

    def test_checker_honors_state_and_source_budgets(self):
        raw = measure.rectangles.generated(3,6,[],77)
        proof = rule.coordinates(raw,3,Meter())
        for limits in [replace(rule.packed.Limits(),work=50),replace(rule.packed.Limits(),storage=600)]:
            with self.assertRaises(rule.packed.LimitReached):
                rule.check(raw,proof,Meter(limits=limits))
        dense = [(1<<r)-1 for r in range(15)]
        with self.assertRaises(rule.packed.LimitReached):
            rule.sharing_options(dense,Meter(limits=replace(rule.packed.Limits(),storage=1200)))
