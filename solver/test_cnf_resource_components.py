from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_resource_components as rule
from experiments.measure_cnf_star_resources import packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class ResourceComponentTests(TestCase):
    def test_all_three_column_edits_on_three_rows_with_two_intact_rows(self):
        matrix, raw = encoded_grid(5, 3, 91931)
        pairs = list(combinations(range(3), 2))
        options = [[pair for i, pair in enumerate(pairs) if bits & (1 << i)] for bits in range(8)]
        names = sorted(abs(v) for row in matrix for v in row)
        worlds = 1 << len(names)
        full = (1 << worlds) - 1
        literals = {}
        for i, name in enumerate(names):
            bits = sum(1 << k for k in range(worlds) if k & (1 << i))
            literals[name], literals[-name] = bits, full ^ bits
        truth = {}
        for clause in raw:
            bits = 0
            for v in clause:
                bits |= literals[v]
            truth[tuple(clause)] = bits
        seen = set()
        for columns in product(options, repeat=3):
            source = delete_edges(raw, matrix, [(c, a, b) for c, edges in enumerate(columns) for a, b in edges])
            yes = full
            for clause in source:
                yes &= truth[tuple(clause)]
            mode, result = rule.decide(source, packed.Meter())
            self.assertEqual(result.verdict, 'sat' if yes else 'unsat')
            seen.add(mode)
        self.assertIn('component-model', seen)

    def test_all_local_clique_patterns_on_four_demands(self):
        pairs = list(combinations(range(4), 2))
        cases = []
        for mask in range(64):
            edges = tuple(e for i, e in enumerate(pairs) if mask & (1 << i))
            feasible = {0} | {sum(1 << v for v in group) for k in range(2, 5)
                              for group in combinations(range(4), k)
                              if all(pair in edges for pair in combinations(group, 2))}
            self.assertEqual(set(rule.options(edges, 4, packed.Meter())), feasible - {0})
            cases.append((edges, feasible))
        # Each column may contain arbitrary cliques. Both choices compete for rows.
        for (a, left), (b, right) in product(cases, repeat=2):
            expected = max(max(0, x.bit_count()-1) + max(0, y.bit_count()-1)
                           for x, y in product(left, right) if not x & y)
            best, _, layers = rule.optimize((4, (a, b)), packed.Meter())
            self.assertEqual(best, expected)
            table = [list(map(list, layer.items())) for layer in layers]
            self.assertEqual(rule.check_table(table, (a, b), 4, packed.Meter()), expected)

    def test_six_demand_overlaps_against_row_assignments(self):
        matrix, raw = encoded_grid(6, 3, 91932)
        assignments = [{(cols[a], a, b) for a, b in combinations(range(6), 2) if cols[a] == cols[b]}
                       for cols in product(range(3), repeat=6)]
        candidates = [(0, 0, 1), (0, 0, 2), (0, 1, 2), (1, 2, 3), (1, 2, 4), (1, 3, 4),
                      (2, 4, 5), (2, 0, 5), (2, 1, 3)]
        direct = set()
        for bits in range(512):
            holes = {edge for j, edge in enumerate(candidates) if bits & (1 << j)}
            expected = 'sat' if any(required <= holes for required in assignments) else 'unsat'
            mode, result = rule.decide(delete_edges(raw, matrix, holes), packed.Meter())
            self.assertEqual(result.verdict, expected)
            if mode.startswith('component'):
                direct.add(expected)
        self.assertEqual(direct, {'sat', 'unsat'})

    def test_independent_tables_and_edits(self):
        matrix, raw = encoded_grid(12, 6, 91302)
        holes = []
        for j in range(3):
            a, c = 4*j, 2*j
            holes.extend([(c, a, a+1), (c, a+2, a+3), (c+1, a, a+2)])
            if j:
                holes.append((c+1, a+2, a+3))
        source = delete_edges(raw, matrix, holes)
        meter = packed.Meter()
        mode, result = rule.decide(source, meter)
        self.assertEqual((mode, result.verdict), ('component-deficit', 'unsat'))
        self.assertEqual(meter.counts['packing_reuse'], 1)
        proof = result.evidence
        relaxed = delete_edges(raw, matrix, holes + [(1, 2, 3)])
        with patch.object(rule, 'layout', side_effect=AssertionError), patch.object(rule, 'optimize', side_effect=AssertionError), \
             patch.object(rule, 'options', side_effect=AssertionError):
            self.assertEqual(rule.check(source + [[99999], [1, -1]], proof, packed.Meter()), 'unsat')
            with self.assertRaises(ValueError):
                rule.check(relaxed, proof, packed.Meter())
            with self.assertRaisesRegex(ValueError, 'crosses submitted components'):
                rule.check(delete_edges(raw, matrix, holes + [(0, 0, 4)]), proof, packed.Meter())
            bad = deepcopy(proof)
            bad['blocks'][0]['rows'][0] = bad['blocks'][1]['rows'][0]
            with self.assertRaises(ValueError):
                rule.check(source, bad, packed.Meter())
            bad = deepcopy(proof)
            bad['tables'][0][0] = [[0, 0]]
            with self.assertRaises(ValueError):
                rule.check(source, bad, packed.Meter())
            with self.assertRaises(ValueError):
                rule.check(source, {**proof, 'blocks': proof['blocks'][1:]}, packed.Meter())
        # Duplicate a raw literal in every binary clause and add a tautology on a fresh variable.
        messy = [c + [c[0]] if len(c) == 2 else c for c in relaxed] + [[500000, -500000]]
        self.assertEqual(rule.decide(messy, packed.Meter())[1].verdict, 'sat')

    def test_nonmaximal_occupancy_and_joined_resources(self):
        for height, expected in ((12, 'sat'), (13, 'unsat')):
            matrix, raw = encoded_grid(height, 6, 90123+height)
            holes = [(c, a, b) for c, group in enumerate(((0, 1, 2, 3), (2, 3, 4, 5), (6, 7, 8)))
                     for a, b in combinations(group, 2)]
            source = delete_edges(raw, matrix, holes)
            for factor, reuse in ((True, True), (True, False), (False, False)):
                m = packed.Meter()
                mode, proof = rule.propose(source, m, factor=factor, reuse=reuse)
                self.assertTrue(mode.startswith('component'))
                self.assertEqual(rule.check(source, proof, m), expected)
