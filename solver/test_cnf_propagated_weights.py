import random
import unittest
from collections import Counter
from itertools import combinations, product

from experiments.cnf_binary_block_join import binary_block_join, local_rows
from experiments.cnf_propagated_weights import propagated_weights
from experiments.cnf_residual_dag import holds, normalize, propagate, restrict
from experiments.measure_cnf_binary_block_join import three_color, two_row_cycle


def scan_weights(raw):
    cnf, labels = normalize(raw)
    width = max(map(len, cnf), default=0)
    fixed = {}
    while True:
        units, _, conflict = propagate(restrict(cnf, fixed), Counter())
        if conflict is not None:
            return None
        fixed.update(units)
        pivot = next((v for v in range(1, len(labels)+1) if v not in fixed), None)
        if pivot is None:
            physical = {abs(l): False for c in raw for l in c}
            physical.update({v: fixed[i] for i, v in enumerate(labels, 1)})
            return physical
        score = 0
        for clause in restrict(cnf, fixed):
            if pivot in clause:
                score += 1 << (width-len(clause))
            elif -pivot in clause:
                score -= 1 << (width-len(clause))
        fixed[pivot] = score > 0


class PropagatedWeightTests(unittest.TestCase):
    def test_reference_scan_and_join_soundness(self):
        names = [7, 42, 63, 101]
        rng = random.Random(142)
        raw_clauses = [tuple(s*v for s, v in zip(signs, names) if s)
                       for signs in product((-1, 0, 1), repeat=len(names))]
        for _ in range(800):
            raw = rng.sample(raw_clauses, rng.randrange(26)) + [(111, -111)]
            self.assertEqual(propagated_weights((iter(c) for c in raw), Counter()), scan_weights(raw))
            answer, model = binary_block_join((iter(c) for c in raw), Counter())
            if answer is not None:
                self.assertEqual(answer, any(holds(raw, dict(zip(names, bits)))
                                              for bits in product((False, True), repeat=4)))
            if answer:
                self.assertTrue(holds(raw, model))
                self.assertIn(111, model)

    def test_boundary_rows_allow_many_internal_extensions(self):
        clauses = [(1, 2, 3)]
        rows = local_rows(clauses, {1, 2, 3}, {1}, Counter())
        self.assertEqual({r[1] for r in rows}, {True, False})
        self.assertTrue(all(holds(clauses, r) for r in rows))
        self.assertEqual(sum(holds(clauses, dict(zip((1, 2, 3), bits)))
                             for bits in product((False, True), repeat=3)), 7)

    def test_two_row_composition_and_three_row_decline(self):
        for size in (3, 4):
            answer, model = binary_block_join(two_row_cycle(size, 6, 4), Counter())
            self.assertEqual(answer, size % 2 == 0)
            raw = three_color(size, combinations(range(size), 2))
            self.assertEqual(binary_block_join(raw, Counter()), (None, None))
