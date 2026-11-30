from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_resource_frontier as rule
from experiments.measure_cnf_resource_components import packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class ResourceFrontierTests(TestCase):
    def verify_optimum(self, columns, n, expected, policy):
        order, best, witness, layers = rule.optimize((n, columns), packed.Meter(), policy)
        self.assertEqual(best, expected)
        self.assertEqual(sorted(order), list(range(len(columns))))
        used = gain = 0
        for j, mask in zip(order, witness):
            self.assertFalse(used & mask)
            chosen = [v for v in range(n) if mask & (1 << v)]
            self.assertTrue(all(pair in columns[j] for pair in combinations(chosen, 2)))
            used |= mask
            gain += max(0, len(chosen)-1)
        self.assertEqual(gain, expected)
        table = dict(pairs=[[list(e) for e in columns[j]] for j in order],
                     layers=[list(map(list, layer.items())) for layer in layers])
        self.assertEqual(rule.check_table(table, n, len(columns), packed.Meter()), expected)
        self.assertEqual(layers[-1], {0: expected})

    def test_all_three_column_edits_with_late_or_retired_demands(self):
        pools = (((0, 1), (0, 2), (1, 2), (3, 4)),
                 ((1, 2), (1, 3), (2, 3), (0, 4)),
                 ((0, 2), (2, 4), (0, 4), (1, 3)))
        choices = []
        for pool in pools:
            local = []
            for bits in range(16):
                edges = tuple(e for i, e in enumerate(pool) if bits & (1 << i))
                groups = [0] + [sum(1 << v for v in subset) for k in range(2, 6)
                                for subset in combinations(range(5), k)
                                if all(e in edges for e in combinations(subset, 2))]
                local.append((edges, groups))
            choices.append(local)
        for data in product(*choices):
            columns, moves = zip(*data)
            best = max(sum(max(0, m.bit_count()-1) for m in (x, y, z))
                       for x, y, z in product(*moves) if not (x & y or x & z or y & z))
            for policy in ('ordered', 'canonical'):
                self.verify_optimum(columns, 5, best, policy)

    def test_large_row_numbers_and_projection_before_conflict(self):
        columns = (((0, 70),), ((2, 70), (2, 71), (70, 71)), ((5, 6),))
        self.verify_optimum(columns, 72, 3, 'canonical')

    def test_cold_deficit_transfers_and_rejects_tampering(self):
        matrix, raw = encoded_grid(12, 6, 117063)
        holes = []
        for j in range(3):
            a, c = 4*j, 2*j
            holes.extend([(c, a, a+1), (c, a+2, a+3), (c+1, a, a+2)])
            if j:
                holes.append((c+1, a+2, a+3))
        source = delete_edges(raw, matrix, holes)
        mode, answer = rule.decide(source, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('frontier-deficit', 'unsat'))
        proof = answer.evidence
        relaxed = delete_edges(raw, matrix, holes + [(1, 2, 3)])
        with patch.object(rule.previous, 'layout', side_effect=AssertionError), \
             patch.object(rule, 'optimize', side_effect=AssertionError), \
             patch.object(rule.previous, 'options', side_effect=AssertionError), \
             patch.object(rule, 'resource_order', side_effect=AssertionError):
            stronger = delete_edges(raw, matrix, holes[1:])
            self.assertEqual(rule.check(stronger + [[88888]], proof, packed.Meter()), 'unsat')
            with self.assertRaises(ValueError):
                rule.check(relaxed, proof, packed.Meter())
            for key, replacement in (('blocks', proof['blocks'][1:]),
                                     ('tables', proof['tables'] + [proof['tables'][0]])):
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof, key: replacement}, packed.Meter())
            for field in ('pairs', 'layers'):
                bad = deepcopy(proof)
                if field == 'pairs':
                    bad['tables'][0][field][0].pop()
                else:
                    bad['tables'][0][field][-1] = [[0, 0]]
                with self.assertRaises(ValueError):
                    rule.check(source, bad, packed.Meter())
        self.assertEqual(rule.decide(relaxed, packed.Meter())[1].verdict, 'sat')

    def test_signed_source_against_all_row_assignments(self):
        matrix, raw = encoded_grid(6, 3, 13231)
        assignments = [{(choice[a], a, b) for a, b in combinations(range(6), 2) if choice[a] == choice[b]}
                       for choice in product(range(3), repeat=6)]
        candidates = ((0, 0, 1), (0, 0, 2), (0, 1, 2), (1, 2, 3), (1, 2, 4), (1, 3, 4),
                      (2, 4, 5), (2, 0, 5), (2, 1, 3))
        direct = set()
        for bits in range(512):
            holes = {e for i, e in enumerate(candidates) if bits & (1 << i)}
            expected = 'sat' if any(required <= holes for required in assignments) else 'unsat'
            mode, result = rule.decide(delete_edges(raw, matrix, holes), packed.Meter())
            self.assertEqual(result.verdict, expected)
            if mode.startswith('frontier'):
                direct.add(expected)
        self.assertEqual(direct, {'sat', 'unsat'})
