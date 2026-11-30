from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_joint_occupancy as rule
from experiments.measure_cnf_exceptional_resource import packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class JointOccupancyTests(TestCase):
    def test_all_graphs_on_five_vertices(self):
        pairs = list(combinations(range(5), 2))
        for bits in range(1 << len(pairs)):
            conflict = [0] * 5
            forbidden = []
            for k, (i, j) in enumerate(pairs):
                if bits & (1 << k):
                    conflict[i] |= 1 << j
                    conflict[j] |= 1 << i
                    forbidden.append((1 << i) | (1 << j))
            legal = [m for m in range(32) if all(m & edge != edge for edge in forbidden)]
            maximal = {m for m in legal if all(m == n or m & n != m for n in legal)}
            family = rule.occupancy_family(conflict, packed.Meter())
            self.assertEqual(set(family), maximal)
            rule.verify_family(family, conflict, packed.Meter())
        # Every singleton and every edge is covered, but the allowed triple is missing.
        with self.assertRaisesRegex(ValueError, 'Missing compatible extension'):
            rule.verify_family([3, 5, 6], [0, 0, 0], packed.Meter())

    def test_all_two_column_edits_on_four_active_rows(self):
        for height in (4, 5):
            self.compare_to_truth_table(height)

    def compare_to_truth_table(self, height):
        # An optional fifth row cannot share with any demand on either edited column.
        matrix, raw = encoded_grid(height, 3, 20261130 + height)
        names = sorted(abs(v) for row in matrix for v in row)
        worlds = 1 << len(names)
        full = (1 << worlds) - 1
        literals = {}
        for i, name in enumerate(names):
            truth = sum(1 << k for k in range(worlds) if k & (1 << i))
            literals[name], literals[-name] = truth, full ^ truth
        values = {}
        for clause in raw:
            value = 0
            for lit in clause:
                value |= literals[lit]
            values[tuple(clause)] = value
        pairs = list(combinations(range(4), 2))
        edits = [[pair for k, pair in enumerate(pairs) if mask & (1 << k)] for mask in range(64)]
        for left, right in product(edits, repeat=2):
            exceptional = [(0, *pair) for pair in left] + [(1, *pair) for pair in right]
            for ordinary in ([], [(2, 1, 3)]):
                source = delete_edges(raw, matrix, exceptional + ordinary)
                truth = full
                for clause in source:
                    truth &= values[tuple(clause)]
                mode, result = rule.decide(source, packed.Meter())
                self.assertNotEqual(mode, 'search')
                self.assertEqual(result.verdict, 'sat' if truth else 'unsat')

    def test_matching_barrier_is_needed_after_the_join(self):
        matrix, raw = encoded_grid(10, 6, 1705)
        stars = [(0, 0, 1), (0, 0, 2), (1, 3, 4), (1, 3, 5)]
        ordinary = [(2, 6, 7), (3, 6, 8), (4, 6, 9)]
        source = delete_edges(raw, matrix, stars + ordinary)
        mode, answer = rule.decide(source, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('joint-deficit', 'unsat'))
        self.assertTrue(any(answer.evidence['barriers']))
        with self.assertRaisesRegex(ValueError, 'Unproved joint occupancy deficit'):
            rule.check(source, {**answer.evidence, 'barriers': [[]]}, packed.Meter())
        released = delete_edges(raw, matrix, stars + ordinary + [(5, 7, 8)])
        self.assertEqual(rule.decide(released, packed.Meter())[1].verdict, 'sat')

    def test_cold_certificate_after_edits(self):
        matrix, raw = encoded_grid(9, 6, 1702)
        stars = [(0, 0, 1), (0, 0, 2), (1, 3, 4), (1, 3, 5)]
        source = delete_edges(raw, matrix, stars + [(2, 0, 3)])
        mode, answer = rule.decide(source, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('joint-deficit', 'unsat'))
        proof = answer.evidence
        sat = delete_edges(raw, matrix, stars + [(2, 0, 3), (3, 6, 7)])
        self.assertEqual(rule.decide(sat, packed.Meter())[1].verdict, 'sat')
        with patch.object(rule, 'layout', side_effect=AssertionError), \
             patch.object(rule, 'occupancy_family', side_effect=AssertionError), \
             patch.object(rule.matching, 'select_pairs', side_effect=AssertionError):
            self.assertEqual(rule.check(source + [[999999]], proof, packed.Meter()), 'unsat')
            with self.assertRaises(ValueError):
                rule.check(sat, proof, packed.Meter())
            for key, replacement in [('barriers', []), ('barriers', [[True]]), ('families', [[], []]),
                                     ('families', [proof['families'][0][1:], proof['families'][1]])]:
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof, key: replacement}, packed.Meter())
            bad = deepcopy(proof)
            bad['matrix'][0] = bad['matrix'][1]
            with self.assertRaises(ValueError):
                rule.check(source, bad, packed.Meter())

    def test_component_orientation_and_odd_cycle(self):
        matrix, raw = encoded_grid(8, 3, 1703)
        holes = [(c, a, b) for c in (0, 1) for a, b in combinations(range(8), 2)
                 if a // 2 != b // 2]
        source = delete_edges(raw, matrix, holes)
        self.assertEqual(rule.decide(source, packed.Meter())[0], 'colored-model')
        # The six choices of the first three rows form three exclusions. Each
        # pair of components meets in a row and must have opposite colors.
        matrix, _ = encoded_grid(3, 3, 1704)
        source = [row.copy() for row in matrix]
        source.extend([-matrix[a][2], -matrix[b][2]] for a, b in combinations(range(3), 2))
        source.extend([-matrix[i][0], -matrix[(i+1) % 3][1]] for i in range(3))
        self.assertIsNone(rule.layout(source, packed.Meter()))
        self.assertEqual(rule.decide(source, packed.Meter())[1].verdict, 'sat')
