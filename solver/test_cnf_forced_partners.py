from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_forced_partners as rule
from experiments.measure_cnf_forced_partners import packed, path_shape
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


def instance(k, h, kind):
    width, height, holes = path_shape(k, h, kind)
    matrix, raw = encoded_grid(height, width, 91245)
    return matrix, delete_edges(raw, matrix, holes)


class ForcedPartnerTests(TestCase):
    def test_leaf_trace_on_every_six_vertex_graph(self):
        edges = list(combinations(range(6), 2))
        edge_bit = {p: 1 << i for i, p in enumerate(edges)}
        matchings = [sum(edge_bit[p] for p in triple) for triple in combinations(edges, 3)
                     if len({v for p in triple for v in p}) == 6]
        for mask in range(1 << len(edges)):
            neighbors = [0]*6
            for i, (a, b) in enumerate(edges):
                if mask & (1 << i):
                    neighbors[a] |= 1 << b
                    neighbors[b] |= 1 << a
            trace, stranded = rule.peel(neighbors, packed.Meter())
            required = sum(edge_bit[tuple(sorted(pair))] for pair in trace)
            for matching in matchings:
                if mask & matching == matching:
                    self.assertIsNone(stranded)
                    self.assertEqual(required & matching, required)
            if len(trace) == 3:
                self.assertIn(required, matchings)

    def test_decisions_and_bounds_against_all_row_assignments(self):
        matrix, raw = encoded_grid(6, 3, 55891)
        fixed = {(0,0,1), (0,2,3), (0,4,5), (1,1,2), (2,3,4)}
        edits = ((1,0,1), (1,2,3), (1,4,5), (2,0,1), (2,2,3), (2,4,5),
                 (2,0,5), (0,1,2), (0,0,2), (0,3,4), (0,3,5))
        viable = []
        for choices in product(range(3), repeat=6):
            required = {(choices[a],a,b) for a,b in combinations(range(6), 2) if choices[a] == choices[b]}
            if required <= fixed | set(edits):
                viable.append(required)
        direct = set()
        for mask in range(1 << len(edits)):
            holes = fixed | {p for i,p in enumerate(edits) if mask & (1 << i)}
            source = delete_edges(raw, matrix, holes)
            expected = 'sat' if any(r <= holes for r in viable) else 'unsat'
            columns = [[(a,b) for col,a,b in holes if col == j] for j in range(3)]
            result = rule.forced_evidence(matrix, columns, source, packed.Meter())
            if result is not None:
                mode, proof = result
                self.assertEqual(rule.check(source, proof, packed.Meter()), expected)
                direct.add(mode)
            self.assertEqual(rule.decide(source, packed.Meter())[1].verdict, expected)
        self.assertTrue({'forced-pair-model', 'forced-pair-shortage'} <= direct)

    def test_cascading_paths_and_guards(self):
        for kind, expected, method in [('conflict','unsat','forced-pair-shortage'), ('repaired','sat','forced-pair-model'),
                                       ('odd-paths','unsat','stranded-demand'), ('slack','sat','frontier-model'),
                                       ('triangle','sat','frontier-model'), ('cycle-conflict','unsat','frontier-deficit'),
                                       ('cycle-repaired','sat','frontier-model')]:
            matrix, source = instance(4, 4, kind)
            mode, answer = rule.decide(source, packed.Meter())
            self.assertEqual((mode, answer.verdict), (method, expected), kind)
            if kind == 'conflict':
                trace = answer.evidence['trace']
                self.assertEqual(len(trace), len(matrix)//2)
                self.assertEqual(len(answer.evidence['hall']), 2)

    def test_cold_replay_rejects_repaired_sources_and_tampered_traces(self):
        matrix, source = instance(4, 5, 'conflict')
        proof = rule.decide(source, packed.Meter())[1].evidence
        _, repaired = instance(4, 5, 'repaired')
        _, triangle = instance(4, 5, 'triangle')
        with patch.object(rule, 'peel', side_effect=AssertionError), patch.object(rule, 'sharing_graph', side_effect=AssertionError):
            for other in (triangle, repaired, [r for r in source if set(r) != set(matrix[0])]):
                with self.assertRaises(ValueError):
                    rule.check(other, proof, packed.Meter())
            strengthened = [c + c[:1] for c in source] + [[2, -2, 1], [1]]
            self.assertEqual(rule.check(strengthened, proof, packed.Meter()), 'unsat')
            for trace, hall in ((proof['trace'][:1], [0,0]), (proof['trace'], [0]), (proof['trace']*2, proof['hall'])):
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof, 'trace':trace, 'hall':hall}, packed.Meter())
            bad = deepcopy(proof)
            bad['trace'][0][1] = bad['trace'][0][0]
            with self.assertRaises(ValueError):
                rule.check(source, bad, packed.Meter())
            wrong_size = {**proof, 'matrix':proof['matrix'][:-1]}
            with self.assertRaises(ValueError):
                rule.check(source, wrong_size, packed.Meter())

    def test_hall_deficit_with_an_unpeeled_cycle(self):
        matrix, raw = encoded_grid(8, 4, 9123)
        columns = [[(0,1),(2,3)], [(4,5),(6,7)], [(5,6)], [(4,7)]]
        source = delete_edges(raw, matrix, [(j,a,b) for j,col in enumerate(columns) for a,b in col])
        mode, proof = rule.forced_evidence(matrix, columns, source, packed.Meter())
        self.assertEqual((mode,len(proof['trace'])), ('forced-pair-shortage',2))
        self.assertEqual(rule.check(source, proof, packed.Meter()), 'unsat')

    def test_high_bit_stranded_demand(self):
        matrix, raw = encoded_grid(68, 34, 74111)
        proof = dict(format=rule.FORMAT, matrix=matrix, trace=[], stranded=67)
        self.assertEqual(rule.check(raw, proof, packed.Meter()), 'unsat')
        with self.assertRaises(ValueError):
            rule.check(delete_edges(raw, matrix, [(33, 64, 67)]), proof, packed.Meter())
