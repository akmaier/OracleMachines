import random
import unittest
from collections import Counter
from itertools import product

from experiments.cnf_binary_block_join import binary_block_join
from experiments.cnf_binary_block_projection import fold_to_binary, project_binary, projected_block_join
from experiments.cnf_residual_dag import holds
from experiments.measure_cnf_binary_block_projection import masked_cycle
from experiments.measure_cnf_binary_block_join import presentation


class BinaryProjectionTests(unittest.TestCase):
    def test_exact_extension_for_every_boundary_assignment(self):
        clauses = [(2,), (-2,), (9,), (-9,), (2, 9), (2, -9), (-2, 9), (-2, -9)]
        assignments = [dict(zip((2, 9), bits)) for bits in product((False, True), repeat=2)]
        for mask in range(256):
            raw = [c for i, c in enumerate(clauses) if mask & (1 << i)]
            for ports in (set(), {2}, {9}, {2, 9}):
                relation = project_binary(raw, ports, Counter())
                self.assertTrue(all(abs(l) in ports for c in relation for l in c))
                for values in assignments:
                    expected = any(holds(raw, other) and all(other[v] == values[v] for v in ports)
                                   for other in assignments)
                    self.assertEqual(holds(relation, values), expected)

    def test_compilers_against_truth_and_existing_positive_and_negative_decisions(self):
        rng = random.Random(901)
        names = (3, 10, 21, 84)
        clauses = [tuple(s*v for s,v in zip(signs, names) if s)
                   for signs in product((-1, 0, 1), repeat=4)]
        assignments = [dict(zip(names, bits)) for bits in product((False, True), repeat=4)]
        for _ in range(500):
            raw = rng.sample(clauses, rng.randrange(26)) + [(111, -111)]
            feasible = any(holds(raw, a) for a in assignments)
            old, _ = binary_block_join(raw, Counter())
            for materialize in (False, True):
                result, model = projected_block_join((iter(c) for c in raw), Counter(),
                                                     materialize=materialize)
                if old is not None:
                    self.assertEqual(result, old)
                if result is not None:
                    self.assertEqual(result, feasible)
                if result:
                    self.assertTrue(holds(raw, model))
                    self.assertIn(111, model)

    def test_fold_into_an_already_present_binary_clause(self):
        raw = [(-8, 1, 2), (1, 2, 8), (1, 2)]
        self.assertEqual(fold_to_binary(raw, Counter()), ((1, 2),))

    def test_mixed_projection_lifts_signed_rows(self):
        for size in (3, 4):
            raw, _ = presentation(masked_cycle(size, 3, 3, mixed=True), 2026)
            for explicit in (True, False):
                work = Counter()
                sat, model = projected_block_join(raw, work, materialize=explicit)
                self.assertEqual(sat, size==4)
                self.assertEqual(work['row_blocks'], 1)
                self.assertEqual(work['binary_blocks'], size)
                if sat:
                    self.assertTrue(holds(raw, model))
