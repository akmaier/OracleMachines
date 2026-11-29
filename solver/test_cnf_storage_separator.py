from collections import Counter
from itertools import product
import unittest

from experiments import cnf_storage_separator as storage


class StorageSeparatorTests(unittest.TestCase):
    def test_all_two_variable_clause_sets_and_exact_capacity_boundaries(self):
        universe = [tuple(sorted(i * sign for i, sign in enumerate(signs, 1) if sign))
                    for signs in product((-1, 0, 1), repeat=2)]
        for mask in range(1 << len(universe)):
            clauses = [c for i, c in enumerate(universe) if mask & (1 << i)]
            parts = storage.clause.partition(clauses, 1, Counter())
            rows = storage.clause.project(parts, Counter())
            size = sum(1 + len(c) for c in rows)
            for cap in {0, max(0, size - 1), size, size + 1}:
                result, report = storage.bounded_project(parts, cap, Counter())
                self.assertEqual(result, rows if size <= cap else None)
                self.assertLessEqual(report['held_units'], cap)
                if result is None:
                    self.assertLess(cap, report['overflow_units'])
                    self.assertLessEqual(report['overflow_units'], size)

    def test_overflow_skips_remaining_pairs(self):
        rows, report = storage.bounded_project(([(2,), (3,)], [(4,), (5,)], []), 2, Counter())
        self.assertIsNone(rows)
        self.assertEqual(report['pairs_visited'], 1)
        self.assertEqual(report['held_units'], 0)

    def test_canonical_empty_dominates_large_neutral(self):
        self.assertEqual(storage.bounded_project(([()], [()], [(2, 3)]), 1, Counter())[0], [()])

    def test_input_and_limit_validation(self):
        for source in ([[0]], [[True]], 'cnf'):
            with self.assertRaises(ValueError):
                storage.discover(source)
        for value in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                storage.discover([], message_limit=value)
