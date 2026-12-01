from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_singleton_paths as rule
from experiments.measure_cnf_singleton_paths import packed, path_shape, reference_feasible
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class SingletonPathTests(TestCase):
    def test_all_4096_signed_path_edits_against_raw_assignments(self):
        matrix, raw = encoded_grid(7,4,13544)
        base = {(i%2,i,i+1) for i in range(6)}
        edits = [(j,i,i+1) for i in range(6) for j in (2,3)]
        allowed = base | set(edits)
        viable = []
        for assignment in product(range(4), repeat=7):
            required = {(assignment[a],a,b) for a,b in combinations(range(7),2) if assignment[a] == assignment[b]}
            if required <= allowed:
                viable.append(required)
        answers = set()
        for mask in range(1 << len(edits)):
            holes = base | {edge for i,edge in enumerate(edits) if mask & (1 << i)}
            expected = 'sat' if any(r <= holes for r in viable) else 'unsat'
            source = delete_edges(raw, matrix, holes)
            columns = [[(a,b) for j,a,b in sorted(holes) if j==col] for col in range(4)]
            meter = packed.Meter()
            _, proof = rule.singleton_evidence(matrix, columns, source, meter)
            self.assertEqual(rule.check(source, proof, meter), expected)
            answers.add(expected)
            if mask % 89 == 0:
                for reuse,skip in [(True,False),(False,True),(False,False)]:
                    mode, proof = rule.singleton_evidence(matrix, columns, source, packed.Meter(), reuse, skip)
                    self.assertEqual(rule.check(source, proof, packed.Meter()), expected)
                self.assertEqual(rule.decide(source, packed.Meter())[1].verdict, expected)
        self.assertEqual(answers, {'sat','unsat'})

    def test_halls_cover_intervals_and_old_proof_rejects_repaired_source(self):
        w,h,holes = path_shape(6,8,'conflict')
        matrix,raw = encoded_grid(h,w,5667)
        source = delete_edges(raw, matrix, holes)
        meter = packed.Meter()
        mode,answer = rule.decide(source,meter)
        self.assertEqual((mode,answer.verdict), ('singleton-path-shortage','unsat'))
        proof = answer.evidence
        self.assertEqual(len(proof['halls']), 2)
        self.assertLess(meter.counts['singleton_candidate'], 9)
        self.assertGreater(meter.counts['retained_singleton_matches'], 0)
        fixed = delete_edges(raw,matrix,path_shape(6,8,'repair')[2])
        self.assertEqual(rule.decide(fixed,packed.Meter())[1].verdict, 'sat')
        self.assertFalse(reference_feasible(source, matrix))
        self.assertTrue(reference_feasible(fixed, matrix))
        with patch.object(rule.tree, 'augment', side_effect=AssertionError), \
             patch.object(rule, 'paths_from_graph', side_effect=AssertionError):
            decorated = [r+r[:1] for r in source]+[[13,-13]]
            self.assertEqual(rule.check(decorated, proof, packed.Meter()), 'unsat')
            for invalid in [[], proof['halls'][:1], proof['halls']+[[]], [[True]], [[0,0]], [[w-1]]]:
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof,'halls':invalid}, packed.Meter())
            with self.assertRaises(ValueError):
                rule.check(fixed,proof,packed.Meter())
            for kind in ('odd-cycle','triangle'):
                edited = delete_edges(raw,matrix,path_shape(6,8,kind)[2])
                with self.assertRaisesRegex(ValueError,'off-path'):
                    rule.check(edited,proof,packed.Meter())
            with self.assertRaises(ValueError):
                rule.check(source,{**proof,'matrix':proof['matrix'][:-1]},packed.Meter())

    def test_reassigns_a_later_retained_slot_when_the_singleton_moves(self):
        matrix,raw = encoded_grid(7,4,12673)
        domains = {(0,1):[1], (1,2):[0], (2,3):[2], (3,4):[1,2], (4,5):[3], (5,6):[0]}
        source = delete_edges(raw,matrix,[(j,a,b) for (a,b),cols in domains.items() for j in cols])
        meter = packed.Meter()
        # At the first position slots zero and two both need column zero.
        # At the second, slot zero needs column one, currently held by slot one.
        mode, proof = rule.solve_paths(matrix,[list(range(7))],domains,source,meter)
        self.assertEqual((mode, rule.check(source,proof,meter)), ('singleton-path-model','sat'))
        self.assertEqual(meter.counts['singleton_candidate'], 2)
        self.assertEqual(meter.counts['retained_singleton_matches'], 1)

    def test_parity_and_reconnecting_two_of_three_odd_paths(self):
        w,h,holes = path_shape(4,4,'three-odd')
        matrix,raw = encoded_grid(h,w,96851)
        source = delete_edges(raw,matrix,holes)
        mode,answer = rule.decide(source,packed.Meter())
        proof = answer.evidence
        self.assertEqual((mode,answer.verdict,proof['halls']), ('excess-odd-paths','unsat',[]))
        for paths in (proof['paths'][:-1], [[True]]+proof['paths'], proof['paths']+proof['paths'][:1]):
            with self.assertRaises(ValueError):
                rule.check(source,{**proof,'paths':paths},packed.Meter())
        fixed = delete_edges(raw,matrix,path_shape(4,4,'joined')[2])
        self.assertEqual(rule.decide(fixed,packed.Meter())[1].verdict,'sat')
        with self.assertRaises(ValueError):
            rule.check(fixed,proof,packed.Meter())

    def test_source_exclusions_above_row_63_and_missing_demand(self):
        matrix,raw = encoded_grid(65,33,117711)
        paths = [[2*i,2*i+1] for i in range(31)] + [[62],[63],[64]]
        source = delete_edges(raw,matrix,[(i,2*i,2*i+1) for i in range(31)])
        proof = dict(format=rule.FORMAT,matrix=matrix,paths=paths,halls=[])
        self.assertEqual(rule.check(source,proof,packed.Meter()),'unsat')
        for edited in (delete_edges(source,matrix,[(31,63,64)]),
                       [c for c in source if set(c)!=set(matrix[64])]):
            with self.assertRaises(ValueError):
                rule.check(edited,proof,packed.Meter())

    def test_cycle_branching_and_occupancy_guards(self):
        self.assertIsNone(rule.paths_from_graph([6,5,3], packed.Meter()))
        self.assertIsNone(rule.paths_from_graph([14,1,1,1], packed.Meter()))
        w,h,holes = path_shape(4,4,'triangle')
        matrix,raw = encoded_grid(h,w,118716)
        source = delete_edges(raw,matrix,holes)
        columns = [[(a,b) for col,a,b in holes if col==j] for j in range(w)]
        self.assertIsNone(rule.singleton_evidence(matrix,columns,source,packed.Meter()))
        self.assertIsNone(rule.singleton_evidence(matrix[:-1],columns,source,packed.Meter()))
