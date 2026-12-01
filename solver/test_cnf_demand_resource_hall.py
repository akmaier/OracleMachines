from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_demand_resource_hall as rule
from experiments.measure_cnf_demand_resource_hall import overlap_shape, packed, rectangles, reference_projection, trial
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class DemandResourceHallTests(TestCase):
    def test_projected_shortages_against_exhaustive_assignments(self):
        matrix, raw = encoded_grid(6, 3, 644910)
        edges = [(a, b) for a in range(3) for b in range(3, 6)]
        base = {(i % 2, a, b) for i, (a, b) in enumerate(edges)}
        edits = [(2, a, b) for a, b in edges] + [(1-i%2, *edges[i]) for i in range(3)]
        all_holes = base | set(edits)
        viable = []
        for choices in product(range(3), repeat=6):
            occupied = {(choices[a], a, b) for a, b in combinations(range(6), 2) if choices[a] == choices[b]}
            if occupied <= all_holes:
                viable.append(occupied)
        accepted, rejected = 0, 0
        for mask in range(1 << len(edits)):
            holes = base | {hole for i, hole in enumerate(edits) if mask & (1 << i)}
            columns = [[(a, b) for col, a, b in sorted(holes) if col == j] for j in range(3)]
            meter = packed.Meter()
            partners, _ = rule.forced.sharing_graph(columns, 6, meter)
            rows = rule.projected_rows(columns, partners, meter)
            possible = any(required <= holes for required in viable)
            source = delete_edges(raw, matrix, holes)
            if rows is not None:
                self.assertFalse(possible)
                proof = dict(format=rule.FORMAT, matrix=matrix, rows=rows)
                self.assertEqual(rule.check(source, proof, packed.Meter()), 'unsat')
                accepted += 1
            if possible:
                with self.assertRaises(ValueError):
                    rule.check(source, dict(format=rule.FORMAT, matrix=matrix, rows=[0, 1, 2]), packed.Meter())
                rejected += 1
            if mask % 103 == 0:
                self.assertEqual(rule.decide(source, packed.Meter())[1].verdict, 'sat' if possible else 'unsat')
        self.assertGreater(accepted, 0)
        self.assertGreater(rejected, 0)

    def test_matching_extracts_a_proper_subset_of_an_independent_class(self):
        # The whole left class can see four columns. Its first three rows need two.
        support = [[0], [1], [0, 1], [2, 3]]
        columns = [[(i, i+4) for i in range(4) if j in support[i]] for j in range(4)]
        meter = packed.Meter()
        partners, _ = rule.forced.sharing_graph(columns, 8, meter)
        self.assertIsNone(rule.projected_rows(columns, partners, meter, equal_only=True))
        rows = rule.projected_rows(columns, partners, meter)
        self.assertEqual(len(rows), 3)
        matrix, raw = encoded_grid(8, 4, 61464)
        source = delete_edges(raw, matrix, [(j, a, b) for j, edges in enumerate(columns) for a, b in edges])
        evidence = dict(format=rule.FORMAT, matrix=matrix, rows=rows)
        self.assertEqual(rule.check(source, evidence, packed.Meter()), 'unsat')
        self.assertEqual(reference_projection(source, matrix, rows), dict(rows=3, resources=2, distinct_domains=3))

    def test_cold_replay_rebinds_every_selected_row_and_permission(self):
        width, height, holes = overlap_shape(4, 6, 'shortage')
        matrix, raw = encoded_grid(height, width, 413878)
        source = delete_edges(raw, matrix, holes)
        mode, answer = rule.decide(source, packed.Meter())
        self.assertEqual((mode, answer.verdict), ('demand-resource-shortage', 'unsat'))
        proof = answer.evidence
        self.assertEqual(reference_projection(source, proof['matrix'], proof['rows']),
                         dict(rows=6, resources=5, distinct_domains=6))
        with patch.object(rule, 'projected_rows', side_effect=AssertionError), \
             patch.object(rule.previous, 'augment', side_effect=AssertionError), \
             patch.object(rule.components, 'layout', side_effect=AssertionError):
            decorated = [clause + clause[:1] for clause in source] + [[71, -71]]
            self.assertEqual(rule.check(decorated, proof, packed.Meter()), 'unsat')
            for invalid in ([], [True], [-1], [height], proof['rows']*2, proof['rows'][:-1]):
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof, 'rows': invalid}, packed.Meter())
            with self.assertRaisesRegex(ValueError, 'Missing source demand'):
                demand = set(proof['matrix'][proof['rows'][0]])
                rule.check([c for c in source if set(c) != demand], proof, packed.Meter())
            for kind in ('one-crossing', 'two-crossings', 'resource-repair'):
                with self.assertRaises(ValueError):
                    rule.check(delete_edges(raw, matrix, overlap_shape(4, 6, kind)[2]), proof, packed.Meter())
        for kind, expected in [('resource-repair','sat'), ('one-crossing','unsat'), ('two-crossings','sat')]:
            edited = delete_edges(raw, matrix, overlap_shape(4, 6, kind)[2])
            self.assertEqual(rule.decide(edited, packed.Meter())[1].verdict, expected)

    def test_rejects_slack_unselected_triangle_and_high_bit_sharing(self):
        matrix, raw = encoded_grid(68, 34, 68829)
        rows = [0, 64, 67]
        holes = [(0, 0, 2), (0, 1, 64), (1, 3, 67)]
        proof = dict(format=rule.FORMAT, matrix=matrix, rows=rows)
        self.assertEqual(rule.check(delete_edges(raw, matrix, holes), proof, packed.Meter()), 'unsat')
        for edit, message in [([(3, 64, 67)], 'can share'), ([(2, 4, 5), (2, 5, 6), (2, 4, 6)], 'triple'),
                              ([(2, 1, 67)], 'no strict shortage')]:
            with self.assertRaisesRegex(ValueError, message):
                rule.check(delete_edges(raw, matrix, holes+edit), proof, packed.Meter())
        with self.assertRaisesRegex(ValueError, 'Double occupancy'):
            rule.check(raw, {**proof, 'matrix': matrix[:-1]}, packed.Meter())

    def test_graph_bipartition_recovers_a_shortage_split_by_greedy_coloring(self):
        width, height, holes = overlap_shape(4, 10, 'one-crossing')
        source = rectangles.generated(width, height, holes, 270102)
        with patch.object(rule, 'bipartition', return_value=[]):
            before, _ = trial(source, 'unsat')
        self.assertEqual((before['verdict'], before['stop']), ('open', 'work'))
        after, proof = trial(source, 'unsat')
        self.assertEqual((after['mode'], after['verdict']), ('demand-resource-shortage', 'unsat'))
        self.assertEqual(reference_projection(source, proof['matrix'], proof['rows'])['resources'], 18)
        # An odd cycle can use one resource per edge without allowing any triple.
        self.assertEqual(rule.bipartition([6, 5, 3], [0, 1, 2], 1, packed.Meter()), [])
