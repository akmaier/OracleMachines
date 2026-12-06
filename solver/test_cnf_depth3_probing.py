import unittest
from collections import Counter
from itertools import product

from experiments.claude_depth3_probing import depth3
from experiments.verify_cnf_frontier_certificates import rup_check


class DepthThreeBudgetTests(unittest.TestCase):
    def test_exact_budget_for_refutation_and_fixed_point(self):
        cube = list(product((1, -1), (2, -2), (3, -3)))
        for cnf, outcome in ((cube, 'refuted'), (cube[1:], 'fixed_point')):
            counts = Counter()
            status, proof = depth3(cnf, counts)
            self.assertEqual(status, outcome)
            self.assertEqual(proof is not None, outcome == 'refuted')
            if proof is not None:
                self.assertTrue(rup_check(cnf, proof))
            calls = counts['up_calls']
            for budget in (0, 1, calls - 1, calls):
                work = Counter()
                actual = depth3(cnf, work, budget)
                expected = ('budget', None) if budget < calls else (status, proof)
                self.assertEqual(actual, expected)
                self.assertEqual(work['up_calls'], budget)
