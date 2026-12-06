import unittest
from collections import Counter
from itertools import product

from experiments.claude_depth3_probing import depth3
from experiments.claude_depth4_budget import summarize as summarize_budgets
from experiments.claude_probe_scaling import run_depth, staged_route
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

    def test_staged_route_spends_one_shared_budget(self):
        # Pinning at most two variables leaves every surviving four-literal
        # clause with at least two unset literals. Depth three can refute it.
        cnf = list(product((1, -1), (2, -2), (3, -3), (4, -4)))
        shallow = run_depth(cnf, 2, 1000)
        deep = run_depth(cnf, 3, 1000)
        self.assertEqual(shallow['outcome'], 'fixed_point')
        self.assertEqual(deep['outcome'], 'refuted')
        total = shallow['up_calls'] + deep['up_calls']
        self.assertEqual(staged_route(cnf, shallow, deep, budget=total),
                         dict(outcome='refuted', up_calls=total, proof_depth=3))
        for limit in (shallow['up_calls'], total - 1):
            self.assertEqual(staged_route(cnf, shallow, deep, budget=limit),
                             dict(outcome='budget', up_calls=limit))

    def test_even_success_median_and_cost_of_budget_misses(self):
        rows = []
        for calls, outcome in ((10, 'refuted'), (22, 'refuted'), (100_000, 'budget')):
            run = dict(up_calls=calls, clause_visits=2 * calls, outcome=outcome)
            rows.append(dict(n=80, draw=len(rows), d3_100k=run, d3_1000k=run,
                             d4_100k=run, d4_1000k=run, **{'class': 'test'}))
        group = summarize_budgets(rows)['80']['d3_100k']
        self.assertEqual(group['refuted_up_calls_median'], 16)
        self.assertEqual(group['total_up_calls'], 100_032)
