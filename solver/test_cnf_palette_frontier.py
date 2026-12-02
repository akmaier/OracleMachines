import unittest
from itertools import product

from experiments import cnf_palette_frontier as frontier
from experiments import measure_cnf_palette_coloring as colors


class PaletteFrontierTests(unittest.TestCase):
    def test_domain_orders_and_every_two_vertex_conflict_table(self):
        choices = [(7, 1, 8), (9, 2, 4)]
        entries = list(product(*choices))
        for mask in range(512):
            blocked = {pair for i, pair in enumerate(entries) if mask & (1 << i)}
            denied = blocked | {(j, i) for i, j in blocked}
            for order in ([0, 1], [1, 0]):
                model = frontier.frontier(choices, [{1}, {0}], denied, order,
                                          frontier.packed.Meter(), {})
                if mask == 511:
                    self.assertIsNone(model)
                else:
                    self.assertIn(tuple(model), set(entries)-blocked)

    def test_extra_source_clause_on_singleton_declines(self):
        raw, matrix = colors.instance(2, 3, [(0,1)], 427)
        self.assertEqual(frontier.solve(raw, frontier.packed.Limits())['verdict'], 'sat')
        raw.append([-matrix[0][1], -matrix[-1][-1]])
        result = frontier.solve(raw, frontier.packed.Limits())
        self.assertEqual((result['verdict'], result['stop']), ('open', 'link-outside-private-pairs'))

    def test_budget_exhaustion_preserves_unknown(self):
        raw, _ = colors.instance(2, 3, [(0,1)], 629)
        for limits, stop in ((frontier.packed.Limits(work=100), 'work'),
                             (frontier.packed.Limits(storage=520), 'storage'),
                             (frontier.packed.Limits(storage=0), 'storage')):
            run = frontier.solve(raw, limits)
            self.assertEqual((run['verdict'], run['stop']), ('open', stop))
            self.assertEqual(sum(run['stages'].values()), run['work'])
