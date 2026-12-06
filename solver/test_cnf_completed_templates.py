import unittest
from collections import Counter
from itertools import combinations, product

from experiments.cnf_two_center_router import complete_template, discover, physical_normalize, replay
from experiments.measure_cnf_covered_templates import essential_copy


class CompletedTemplateTests(unittest.TestCase):
    def test_disconnected_unpinned_parity_cycle(self):
        anchor = (0, 1)
        # Bits 2, 3 and 4 are disjoint from the anchor. Two equalities force the third.
        path = [anchor, (6, 0), (12, 0)]
        self.assertIsNotNone(complete_template([*path, (10, 0)], anchor, 4, Counter()))
        self.assertIsNone(complete_template([*path, (2, 8)], anchor, 4, Counter()))

    def test_partial_completion_against_all_three_bit_assignments(self):
        types = [(p, n) for p in range(8) for n in range(8) if p | n and not p & n]
        assignments = list(product((False, True), repeat=3))

        def agrees(values, demand):
            p, n = demand
            return all(not (p & (1 << i)) or v for i, v in enumerate(values)) and all(
                not (n & (1 << i)) or not v for i, v in enumerate(values))

        for demands in combinations(types, 3):
            for anchor in demands:
                # Directly enumerate possible orientations and extensions of each original type.
                extensions = [a for a in assignments if agrees(a, anchor)]
                eligible = [d for d in demands if any(agrees(a, d) or agrees(a, d[::-1]) for a in extensions)]
                valid = [a for a in extensions if all(agrees(a, d) or agrees(a, d[::-1]) for d in eligible)]
                result = complete_template(demands, anchor, 3, Counter())
                if valid:
                    self.assertIsNotNone(result)
                    self.assertIn(tuple(bool(result & (1 << i)) for i in range(3)), valid)
                else:
                    self.assertIsNone(result)

    def test_checker_rejects_forged_completions(self):
        raw, edges = essential_copy([])
        work = Counter()
        cnf = physical_normalize(raw, work)
        cert = discover(cnf, work, completion=True)
        replay(cnf, cert, work, completion=True)
        assignments = cert['completed_assignments']
        i, = (j for j, signed in enumerate(assignments) if signed is not None)
        signed = assignments[i]
        edge_bit = edges[0][2]
        for wrong in (None, signed[:-1], [True, *signed[1:]], [-v for v in signed],
                      [-v if abs(v) == edge_bit else v for v in signed]):
            changed = assignments.copy()
            changed[i] = wrong
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                replay(cnf, cert | {'completed_assignments': changed}, Counter(), completion=True)
        with self.assertRaises(ValueError):
            replay(cnf, cert, Counter(), covered=True)
