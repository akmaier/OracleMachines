from itertools import combinations, permutations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_star_resources as rule
from experiments.measure_cnf_joint_occupancy import packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class StarResourceTests(TestCase):
    def test_all_stars_on_four_active_demands_in_three_columns(self):
        matrix, raw = encoded_grid(5, 3, 5530)
        pairs = list(combinations(range(4), 2))
        stars = [s for k in range(4) for s in combinations(pairs, k)
                 if not s or set.intersection(*(set(e) for e in s))]
        self.assertEqual(len(stars), 23)
        names = sorted(abs(v) for row in matrix for v in row)
        worlds = 1 << len(names)
        full = (1 << worlds) - 1
        literals = {}
        for i, name in enumerate(names):
            bits = sum(1 << k for k in range(worlds) if k & (1 << i))
            literals[name], literals[-name] = bits, full ^ bits
        clauses = {}
        for row in raw:
            bits = 0
            for v in row:
                bits |= literals[v]
            clauses[tuple(row)] = bits
        for choices in product(stars, repeat=3):
            holes = [(c, a, b) for c, edges in enumerate(choices) for a, b in edges]
            source = delete_edges(raw, matrix, holes)
            truth = full
            for clause in source:
                truth &= clauses[tuple(clause)]
            mode, answer = rule.decide(source, packed.Meter())
            self.assertIn(mode, ('star-model', 'star-deficit', 'rectangle'))
            self.assertEqual(answer.verdict, 'sat' if truth else 'unsat')

    def test_disconnected_centers_and_replayed_barrier(self):
        matrix, raw = encoded_grid(9, 6, 1706)
        # Several isolated centers have the same owner and can be interchanged.
        holes = [(c, 0, i) for c in range(6) for i in range(1, 9)]
        cnf = delete_edges(raw, matrix, holes)
        messy = list(reversed(cnf)) + [matrix[1] + [matrix[1][0]], cnf[0], [matrix[0][0], -matrix[0][0]]]
        mode, answer = rule.decide(messy, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('star-deficit', 'unsat'))
        proof = answer.evidence
        self.assertTrue(proof['barrier'])
        with patch.object(rule, 'layout', side_effect=AssertionError), \
             patch.object(rule.matching, 'select_pairs', side_effect=AssertionError):
            self.assertEqual(rule.check(cnf + [[999999]], proof, packed.Meter()), 'unsat')
            for change in ({'barrier': []}, {'barrier': [True]}, {'matrix': [proof['matrix'][0]] * 9}):
                with self.assertRaises(ValueError):
                    rule.check(cnf, {**proof, **change}, packed.Meter())
            # The first column now allows a triple. The old obstruction must decline.
            with self.assertRaises(ValueError):
                rule.check(delete_edges(raw, matrix, holes + [(0, 1, 2)]), proof, packed.Meter())
        distinct = [(c, min(c, i), max(c, i)) for c in range(6) for i in range(9) if i != c]
        self.assertEqual(rule.decide(delete_edges(raw, matrix, distinct), packed.Meter())[1].verdict, 'sat')

    def test_exhaustive_padded_three_dimensional_matching(self):
        matrix, raw = encoded_grid(6, 3, 1761)
        triples = list(product(range(2), repeat=3))
        for bits in range(256):
            allowed = {edge for i, edge in enumerate(triples) if bits & (1 << i)}
            feasible = any(all((x, y[x], z[x]) in allowed for x in range(2))
                           for y in permutations(range(2)) for z in permutations(range(2)))
            # A forced third triple pads the reduction to width three.
            holes = [(z, x, 3+y) for x, y, z in allowed] + [(2, 2, 5)]
            cnf = delete_edges(raw, matrix, holes)
            self.assertEqual(rule.decide(cnf, packed.Meter())[1].verdict, 'sat' if feasible else 'unsat')

    def test_uncolored_matching_can_reuse_one_resource_twice(self):
        matrix, raw = encoded_grid(6, 3, 1707)
        # The union contains a perfect matching, but its first two edges
        # initially have the same unique supporting column.
        holes = [(0, 0, 1), (0, 2, 3), (1, 0, 2), (2, 4, 5)]
        cnf = delete_edges(raw, matrix, holes)
        self.assertIsNone(rule.layout(cnf, packed.Meter()))
        self.assertEqual(rule.decide(cnf, packed.Meter())[1].verdict, 'unsat')
        sat = delete_edges(raw, matrix, holes + [(1, 2, 3)])
        self.assertEqual(rule.decide(sat, packed.Meter())[1].verdict, 'sat')
