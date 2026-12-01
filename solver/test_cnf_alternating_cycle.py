from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_alternating_cycle as rule
from experiments.measure_cnf_alternating_cycle import cycle_shape, packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


def instance(k, kind):
    w, h, holes = cycle_shape(k, kind)
    matrix, source = encoded_grid(h, w, 99871)
    return matrix, delete_edges(source, matrix, holes)


class AlternatingCycleTests(TestCase):
    def test_recognition_and_branch_coverage_on_every_six_vertex_graph(self):
        edges = list(combinations(range(6), 2))
        bit = {edge:1 << i for i,edge in enumerate(edges)}
        perfect = [sum(bit[p] for p in group) for group in combinations(edges, 3)
                   if len({v for pair in group for v in pair}) == 6]
        accepted = 0
        for mask in range(1 << len(edges)):
            adjacency = [0]*6
            for i,(a,b) in enumerate(edges):
                if mask & (1 << i):
                    adjacency[a] |= 1 << b
                    adjacency[b] |= 1 << a
            cycle = rule.residual_cycle(adjacency, 63, packed.Meter())
            if cycle is not None:
                accepted += 1
                found = {sum(bit[p] for p in branch) for branch in rule.alternating_pairs(cycle)}
                self.assertEqual(found, {m for m in perfect if m & mask == m})
                self.assertEqual(len(found), 2)
        self.assertEqual(accepted, 60)

    def test_all_4096_resource_edits_against_raw_row_assignments(self):
        cycle = list(range(6))
        edges = [tuple(sorted((i, (i+1)%6))) for i in cycle]
        resources = [0, 0, 0, 2, 1, 2]
        base = {(j, *p) for j,p in zip(resources, edges)}
        edits = [(j, *p) for col,p in zip(resources, edges) for j in range(3) if j != col]
        matrix, raw = encoded_grid(6, 3, 39279)
        viable = []
        for choices in product(range(3), repeat=6):
            required = {(choices[a],a,b) for a,b in combinations(cycle, 2) if choices[a] == choices[b]}
            if required <= base | set(edits):
                viable.append(required)
        answers = set()
        for mask in range(1 << len(edits)):
            holes = base | {edit for i,edit in enumerate(edits) if mask & (1 << i)}
            expected = 'sat' if any(r <= holes for r in viable) else 'unsat'
            source = delete_edges(raw, matrix, holes)
            columns = [[(a,b) for col,a,b in holes if col == j] for j in range(3)]
            mode, proof = rule.saturated_evidence(matrix, columns, source, packed.Meter())
            self.assertEqual(rule.check(source, proof, packed.Meter()), expected)
            answers.add(mode)
        self.assertEqual(answers, {'cycle-model','cycle-shortage'})

    def test_second_branch_can_reroute_forced_matching(self):
        matrix, source = instance(4, 'repair-odd')
        width, height, holes = cycle_shape(4, 'repair-odd')
        columns = [[(a,b) for col,a,b in holes if col == j] for j in range(width)]
        _, domains = rule.forced.sharing_graph(columns, height, packed.Meter())
        trace = [[i,i+1] for i in range(0,8,2)]
        common = {tuple(p):domains[tuple(p)] for p in trace}
        seed, cover = rule.pairs.match_resources(common, width, len(trace), packed.Meter())
        self.assertIsNone(cover)
        self.assertEqual(seed[0,1], 0)
        searches = []
        for reuse in (True, False):
            meter = packed.Meter()
            mode, proof = rule.solve_cycle(matrix, source, trace, list(range(8,14)), domains, meter, reuse)
            self.assertEqual((mode, rule.check(source, proof, meter)), ('cycle-model', 'sat'))
            self.assertEqual(meter.counts['cycle_branch'], 2)
            searches.append(meter.counts['cycle_augmentation'])
            values = dict(zip(proof['names'], proof['values']))
            def at(row, col):
                v = matrix[row][col]
                return values[abs(v)] == (v > 0)
            self.assertTrue(at(0,4) and at(1,4))
            self.assertTrue(at(9,0) and at(10,0))
        self.assertEqual(searches[1] - searches[0], len(trace))

    def test_chord_and_coupled_cycle_cannot_use_two_branch_certificate(self):
        _, clean = instance(4, 'shortage')
        proof = rule.decide(clean, packed.Meter())[1].evidence
        for kind in ('chord-repair','chord-shortage','two-repair','two-shortage'):
            _, source = instance(4, kind)
            meter = packed.Meter()
            _, answer = rule.decide(source, meter)
            self.assertEqual(answer.verdict, 'sat' if 'repair' in kind else 'unsat')
            self.assertEqual(meter.counts['cycle_branch'], 0)
            with self.assertRaises(ValueError):
                rule.check(source, proof, packed.Meter())

    def test_replay_needs_both_hall_shortages_and_full_cycle_coverage(self):
        _, source = instance(8, 'shortage')
        mode, answer = rule.decide(source, packed.Meter())
        self.assertEqual(mode, 'cycle-shortage')
        proof = answer.evidence
        with patch.object(rule, 'residual_cycle', side_effect=AssertionError), patch.object(rule, 'solve_cycle', side_effect=AssertionError):
            self.assertEqual(rule.check([r+r[:1] for r in source]+[[7,-7]], proof, packed.Meter()), 'unsat')
            for kind in ('repair-even','repair-odd','chord-repair'):
                with self.assertRaises(ValueError):
                    rule.check(instance(8,kind)[1], proof, packed.Meter())
            for key, value in (('halls', proof['halls'][:1]), ('halls', [[0,0],proof['halls'][1]]),
                               ('cycle', proof['cycle'][:-1]+proof['cycle'][:1]), ('trace', proof['trace'][:-1])):
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof,key:value}, packed.Meter())
            for row, other in [(proof['trace'][0][0], proof['cycle'][0]), (proof['cycle'][0], proof['cycle'][2])]:
                with self.assertRaises(ValueError):
                    rule.check(delete_edges(source, proof['matrix'], [(0,row,other)]), proof, packed.Meter())
            bad = deepcopy(proof)
            bad['trace'][0][0] = bad['cycle'][0]
            with self.assertRaises(ValueError):
                rule.check(source, bad, packed.Meter())
