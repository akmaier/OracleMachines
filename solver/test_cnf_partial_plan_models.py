import json
import unittest
from collections import Counter
from itertools import combinations, product

from experiments.verify_partial_plan_models import (
    OPTIONS, REPORT, PolarityHornInventory, holds, overlap_model, selected_model, small_model, transport,
)


class PartialPlanModelTests(unittest.TestCase):
    def test_overlap_witness_with_repeated_clauses_after_restriction(self):
        pool = [(1,), (-1,), (2,), (-2,), (1, 2), (-1, 2), (1, -2), (-1, -2)]
        for size in range(len(pool) + 1):
            for cnf in combinations(pool, size):
                assignments = [dict(enumerate(bits, 1)) for bits in product((False, True), repeat=2)]
                maximum = max(sum(not holds([clause], a) for clause in cnf) for a in assignments)
                for cap in (2, 3):
                    model = overlap_model(cnf, cap, Counter())
                    self.assertEqual(model is not None, maximum <= cap and any(holds(cnf, a) for a in assignments))
                    if model is not None:
                        self.assertTrue(holds(cnf, model))

    def test_case_1484_lifts_through_conditioning_closure(self):
        source = json.loads(REPORT.read_bytes())['cases'][1484]['source']
        inventory = PolarityHornInventory(**OPTIONS)
        try:
            edge = inventory.inspect(source)['root']
            self.assertIsNone(selected_model(inventory, edge['key'], None, {}, Counter()))
            for terminal in (small_model, lambda c, w: overlap_model(c, 3, w)):
                root = selected_model(inventory, edge['key'], terminal, {}, Counter())
                self.assertTrue(holds(source, transport(edge, root)))
        finally:
            inventory.close()
