from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_component_matching as rule
from experiments.measure_cnf_component_matching import fresh_panel, packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class ComponentMatchingTests(TestCase):
    def test_local_optima_on_all_4096_three_resource_edits(self):
        types = ((0, 1), (0, 2), (1, 2), (2, 3))
        options = []
        for bits in range(16):
            edges = tuple(p for i, p in enumerate(types) if bits & (1 << i))
            groups = [(0, 0)] + [(sum(1 << v for v in group), k-1) for k in range(2, 5)
                                    for group in combinations(range(4), k)
                                    if all(p in edges for p in combinations(group, 2))]
            options.append((edges, groups))
        for triple in product(options, repeat=3):
            columns, groups = zip(*triple)
            expected = max(x+y+z for (a,x),(b,y),(c,z) in product(*groups) if not (a & b or a & c or b & c))
            best, order, template = rule.compile_local((4, columns), packed.Meter())
            self.assertEqual(best, expected)
            self.assertEqual(rule.check_template(template, 4, 3, packed.Meter()), expected)
            self.assertEqual(template['upper']['pairs'], [[list(p) for p in columns[j]] for j in order])

    def test_composed_source_against_every_row_assignment(self):
        matrix, raw = encoded_grid(7, 4, 89415)
        fixed = {(0, 0, 1), (0, 1, 2), (2, 3, 4), (2, 4, 5), (3, 4, 5)}
        edits = ((0, 0, 2), (1, 0, 1), (1, 0, 2), (1, 1, 2), (2, 5, 6),
                 (3, 3, 4), (3, 5, 6), (2, 3, 5), (3, 3, 6))
        permitted = fixed | set(edits)
        assignments = []
        for choices in product(range(4), repeat=7):
            required = {(choices[a], a, b) for a, b in combinations(range(7), 2) if choices[a] == choices[b]}
            if required <= permitted:
                assignments.append(required)
        direct = set()
        for bits in range(512):
            holes = fixed | {p for i,p in enumerate(edits) if bits & (1 << i)}
            expected = 'sat' if any(r <= holes for r in assignments) else 'unsat'
            mode, result = rule.decide(delete_edges(raw, matrix, holes), packed.Meter())
            self.assertEqual(result.verdict, expected)
            if mode.startswith('component-'):
                direct.add(expected)
        self.assertEqual(direct, {'sat', 'unsat'})

    def test_coupling_and_repair_select_methods(self):
        for group, name, source, expected in fresh_panel(1801):
            if name not in {'local-4-separate', 'local-4-contended', 'local-4-repaired',
                            'local-4-bridge-repaired', 'local-4-bridge-conflict', 'methods-4-2-enough'}:
                continue
            meter = packed.Meter()
            _, answer = rule.decide(source, meter)
            self.assertEqual(answer.verdict, expected)
            if group == 'dense-bridge':
                self.assertEqual(meter.counts['local_matching'], 0)
                self.assertGreater(meter.counts['frontier_transition'], 0)
            else:
                self.assertGreater(meter.counts['local_matching'], 0)
                if name == 'local-4-separate' or group == 'mixed-methods':
                    self.assertGreater(meter.counts['local_split'], 0)
                if name != 'local-4-separate':
                    self.assertGreater(meter.counts['local_frontier'], 0)

    def test_replay_checks_component_maps_bounds_witnesses_and_raw_source(self):
        source = next(s for _, name, s, _ in fresh_panel(1801) if name == 'methods-8-4-deficit')
        meter = packed.Meter()
        mode, answer = rule.decide(source, meter)
        self.assertEqual((mode, answer.verdict), ('component-deficit', 'unsat'))
        self.assertGreater(meter.counts['local_reuse'], 0)
        proof = answer.evidence
        with patch.object(rule, 'compile_local', side_effect=AssertionError), \
             patch.object(rule.components, 'layout', side_effect=AssertionError), \
             patch.object(rule.frontier, 'optimize', side_effect=AssertionError):
            self.assertEqual(rule.check([r+r[:1] for r in source]+[[2,-2],[7]], proof, packed.Meter()), 'unsat')
            for field, altered in (('blocks', proof['blocks']+proof['blocks'][:1]),
                                   ('templates', proof['templates']+proof['templates'][:1])):
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof, field:altered}, packed.Meter())
            for i, t in enumerate(proof['templates']):
                bad = deepcopy(proof)
                bad['templates'][i]['packing'] = [0]*len(t['packing'])
                with self.assertRaises(ValueError):
                    rule.check(source, bad, packed.Meter())
                bad = deepcopy(proof)
                upper = bad['templates'][i]['upper']
                if 'layers' in upper:
                    upper['layers'][-1] = [[0, 0]]
                else:
                    upper['covers'].pop()
                with self.assertRaises(ValueError):
                    rule.check(source, bad, packed.Meter())
            left, right = proof['blocks'][:2]
            j = left['columns'][0]
            a, b = left['rows'][0], right['rows'][0]
            forbidden = {-proof['matrix'][a][j], -proof['matrix'][b][j]}
            with self.assertRaises(ValueError):
                rule.check([row for row in source if set(row) != forbidden], proof, packed.Meter())

    def test_high_row_exclusion_is_required_even_without_a_local_block(self):
        matrix, raw = encoded_grid(68, 3, 68124)
        proof = dict(format=rule.FORMAT, matrix=matrix, blocks=[], templates=[])
        self.assertEqual(rule.check(raw, proof, packed.Meter()), 'unsat')
        with self.assertRaises(ValueError):
            rule.check(delete_edges(raw, matrix, [(2, 64, 67)]), proof, packed.Meter())
