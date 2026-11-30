from copy import deepcopy
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_pair_resource_split as rule
from experiments.measure_cnf_resource_frontier import packed, rectangles
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class SplitPairResourceTests(TestCase):
    def test_complete_source_verdicts_against_row_assignments(self):
        matrix, raw = encoded_grid(6, 3, 17041)
        assignments = [{(a[i], i, j) for i in range(6) for j in range(i+1, 6) if a[i] == a[j]}
                       for a in product(range(3), repeat=6)]
        types = ((0, 1), (1, 2), (2, 3))
        candidates = [(c, *p) for c in range(3) for p in types]
        direct = set()
        for bits in range(512):
            holes = {c for i, c in enumerate(candidates) if bits & (1 << i)} | {(0, 4, 5), (2, 4, 5)}
            expected = 'sat' if any(r <= holes for r in assignments) else 'unsat'
            source = delete_edges(raw, matrix, holes)
            for reuse in (True, False):
                mode, result = rule.decide(source, packed.Meter(), reuse=reuse)
                self.assertEqual(result.verdict, expected)
                if mode.startswith('split-pair'):
                    direct.add(expected)
        self.assertEqual(direct, {'sat', 'unsat'})

    def test_exact_pivot_detection_in_all_five_row_graphs(self):
        pairs = [(a, b) for a in range(5) for b in range(a+1, 5)]
        for bits in range(1 << len(pairs)):
            chosen = [p for i, p in enumerate(pairs) if bits & (1 << i)]
            conflicts = [{a, b} for i, a in enumerate(chosen) for b in chosen[i+1:] if set(a) & set(b)]
            pivots = set.intersection(*conflicts) if conflicts else set()
            found = rule.find_split([chosen, list(reversed(chosen))], 5, packed.Meter())
            if pivots:
                pivot, domains = found
                self.assertIn(pivot, pivots)
                self.assertEqual(domains, dict.fromkeys(chosen, [0, 1]))
            else:
                self.assertIsNone(found)

    def test_common_support_must_obey_each_applicable_cover(self):
        matrix, raw = encoded_grid(6, 3, 94106)
        pairs = [[0, 1], [2, 3], [4, 5], [1, 2]]
        source = delete_edges(raw, matrix, [(0, 0, 1), (1, 2, 3), (2, 4, 5), (0, 1, 2)])
        proof = dict(format=rule.FORMAT, matrix=matrix, pairs=pairs,
                     covers=[dict(pairs=[0, 1], columns=[]), dict(pairs=[2, 3], columns=[])])
        self.assertEqual(rule.decide(source, packed.Meter())[1].verdict, 'sat')
        with self.assertRaises(ValueError):
            rule.check(source, proof, packed.Meter())
        # Forbid the common pair on its only resource. The same covers now suffice.
        with patch.object(rule, 'find_split', side_effect=AssertionError), \
             patch.object(rule.matching, 'augment', side_effect=AssertionError):
            self.assertEqual(rule.check(source + [[-matrix[4][2], -matrix[5][2]]], proof, packed.Meter()), 'unsat')

    def test_unlisted_pair_can_enable_three_demands_on_one_resource(self):
        matrix, raw = encoded_grid(6, 3, 78403)
        holes = [(0, 0, 1), (0, 1, 2), (1, 3, 4)]
        proof = dict(format=rule.FORMAT, matrix=matrix, pairs=[[0, 1], [3, 4], [1, 2]],
                     covers=[dict(pairs=[0, 1], columns=[]), dict(pairs=[1, 2], columns=[])])
        self.assertEqual(rule.check(delete_edges(raw, matrix, holes), proof, packed.Meter()), 'unsat')
        triangle = delete_edges(raw, matrix, holes + [(0, 0, 2)])
        self.assertEqual(rule.decide(triangle, packed.Meter())[1].verdict, 'sat')
        with self.assertRaises(ValueError):
            rule.check(triangle, proof, packed.Meter())

    def test_proof_rechecks_both_branches_and_source(self):
        n = 6
        holes = [(j, 0 if i == n-1 else 2*i, 2*i+1) for j in range(n)
                 for i in range(n) if i != (j-1) % n]
        source = rectangles.generated(n, 2*n, holes, 90123)
        mode, answer = rule.decide(source, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('split-pair-deficit', 'unsat'))
        proof = answer.evidence
        with patch.object(rule, 'solve_split', side_effect=AssertionError), \
             patch.object(rule.components, 'layout', side_effect=AssertionError):
            self.assertEqual(rule.check([c + c[:1] for c in source] + [[2, -2]], proof, packed.Meter()), 'unsat')
            for field, part in [('covers', proof['covers'][:1]), ('pairs', proof['pairs'][:-1] + [proof['pairs'][0]])]:
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof, field: part}, packed.Meter())
            for branch in range(2):
                bad = deepcopy(proof)
                bad['covers'][branch] = dict(pairs=[], columns=[])
                with self.assertRaises(ValueError):
                    rule.check(source, bad, packed.Meter())
            demand = set(proof['matrix'][0])
            with self.assertRaises(ValueError):
                rule.check([c for c in source if set(c) != demand], proof, packed.Meter())
            repaired = rectangles.generated(n, 2*n, holes + [(n-1, 2*n-2, 2*n-1)], 90123)
            with self.assertRaises(ValueError):
                rule.check(repaired, proof, packed.Meter())

    def test_augmenting_path_can_reassign_common_pair(self):
        # Both rivals are needed, and either initial choice of a common resource
        # can be extended by rerouting it onto resource 2.
        matrix, raw = encoded_grid(6, 3, 18712)
        domains = {(4, 5): [0, 1, 2], (0, 1): [0], (2, 3): [1], (1, 2): [2]}
        holes = [(j, a, b) for (a, b), cols in domains.items() for j in cols]
        source = delete_edges(raw, matrix, holes)
        for reuse in (True, False):
            mode, proof = rule.solve_split(matrix, domains, (1, 2), source, packed.Meter(), reuse)
            self.assertEqual(mode, 'split-pair-model')
            self.assertEqual(rule.check(source, proof, packed.Meter()), 'sat')
