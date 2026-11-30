from copy import deepcopy
from itertools import product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_pair_resource_matching as rule
from experiments.measure_cnf_resource_frontier import packed, rectangles


class PairResourceTests(TestCase):
    def test_all_three_by_three_support_graphs_and_thresholds(self):
        for bits in range(512):
            columns = [[(2*i, 2*i+1) for i in range(3) if bits & (1 << (3*j+i))] for j in range(3)]
            domains = rule.pair_domains(columns, 6, packed.Meter())
            optimum = 0
            for choices in product(*[[-1, *options] for options in domains.values()]):
                used = [j for j in choices if j >= 0]
                if len(set(used)) == len(used):
                    optimum = max(optimum, len(used))
            for needed in range(5):
                chosen, cover = rule.match_resources(domains, 3, needed, packed.Meter())
                if needed <= optimum:
                    self.assertIsNone(cover)
                    self.assertEqual(len(chosen), needed)
                    self.assertEqual(len(set(chosen.values())), needed)
                    self.assertTrue(all(j in domains[p] for p, j in chosen.items()))
                else:
                    left, right = cover
                    self.assertIsNone(chosen)
                    self.assertEqual(len(left) + len(right), optimum)
                    self.assertTrue(all(p in left or j in right for p in domains for j in domains[p]))
            holes = [(j, a, b) for j, pairs in enumerate(columns) for a, b in pairs]
            source = rectangles.generated(3, 6, holes, 46200 + bits)
            _, result = rule.decide(source, packed.Meter())
            self.assertEqual(result.verdict, 'sat' if optimum == 3 else 'unsat')

    def test_cold_cover_compiles_and_transfers(self):
        edges = [(j, 2*i, 2*i+1) for i in range(8) for j in range(3 if i < 4 else 8)]
        raw = rectangles.generated(8, 16, edges, 98714)
        mode, answer = rule.decide(raw, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('pair-resource-deficit', 'unsat'))
        core = answer.evidence
        self.assertFalse(rule.prior.capacity.check(raw, core)['answer'])
        with patch.object(rule, 'match_resources', side_effect=AssertionError), \
             patch.object(rule.components, 'layout', side_effect=AssertionError):
            noisy = [c + [c[0]] for c in raw] + [[987, -987], [966]]
            self.assertEqual(rule.check(noisy, core, packed.Meter()), 'unsat')
            required = frozenset(core['demands'][0])
            group = next(group for group in core['groups'] if len(group) >= 2)
            edge = frozenset((-group[0], -group[1]))
            for clause in (required, edge):
                with self.assertRaises(ValueError):
                    rule.check([c for c in raw if frozenset(c) != clause], core, packed.Meter())
            bad = deepcopy(core)
            bad['groups'][0].pop()
            with self.assertRaises(ValueError):
                rule.check(raw, bad, packed.Meter())

    def test_pair_overlap_and_raw_model_alphabet(self):
        self.assertIsNone(rule.pair_domains([[(0, 1)], [(1, 2)]], 3, packed.Meter()))
        p = 4
        holes = [(j, 0 if i == p-1 else 2*i, 2*i+1) for j in range(p)
                 for i in range(p) if i != (j-1) % p]
        for extra, expected in (([], 'unsat'), ([(p-1, 2*p-2, 2*p-1)], 'sat')):
            mode, answer = rule.decide(rectangles.generated(p, 2*p, holes+extra, 8123), packed.Meter())
            self.assertFalse(mode.startswith('pair-resource'))
            self.assertEqual(answer.verdict, expected)
        disjoint = [(j, 2*i, 2*i+1) for j in range(p) for i in range(p) if i != (j-1) % p]
        raw = rectangles.generated(p, 2*p, disjoint, 8123) + [[9999999, -9999999]]
        mode, answer = rule.decide(raw, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('pair-resource-model', 'sat'))
        self.assertIn(9999999, answer.evidence['names'])

    def test_high_capacity_group_bits_and_repeated_exclusions(self):
        group = list(range(1, 72))
        demands = [[1], [2], group[2:]]
        core = dict(format=rule.prior.capacity.FORMAT, demands=demands, groups=[group])
        raw = demands + [[-a, -b] for b in group for a in range(1, b)]
        self.assertEqual(rule.check(raw, core, packed.Meter()), 'unsat')
        # Repeating a neighboring exclusion cannot stand in for the missing high bit.
        edited = [c for c in raw if c != [-65, -71]] + [[-64, -71, -71]]
        with self.assertRaises(ValueError):
            rule.check(edited, core, packed.Meter())
        with self.assertRaises(ValueError):
            rule.prior.capacity.check(edited, core)

    def test_streaming_checker_agrees_on_general_capacity_payloads(self):
        fmt = rule.prior.capacity.FORMAT
        examples = [
            ([[]], [[]], []),
            ([[1], [-1]], [[-1], [1]], [[-1, 1]]),
            ([[1, 1], [2, 3, 3], [-1, -2], [-3, -1], [-2, -3]], [[1], [2, 3]], [[1, 2, 3]]),
            ([[1, 2], [3], [-1, -2], [-1, -3], [-2, -3]], [[1, 2], [3]], [[1, 2, 3]]),
            ([[-1, 1], []], [[-1, 1], []], [[-1, 1]]),
        ]
        for raw, demands, groups in examples:
            core = dict(format=fmt, demands=demands, groups=groups)
            for bits in range(1 << len(raw)):
                source = [c for i, c in enumerate(raw) if bits & (1 << i)]
                try:
                    rule.prior.capacity.check(source, core)
                except ValueError:
                    with self.assertRaises(ValueError):
                        rule.check(source, core, packed.Meter())
                else:
                    self.assertEqual(rule.check(source, core, packed.Meter()), 'unsat')
