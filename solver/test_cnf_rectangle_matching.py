from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase, main
from unittest.mock import patch

from experiments import cnf_rectangle_matching as op
from experiments import measure_cnf_signed_proof_transfer as prior
from solver.test_cnf_signed_proof_transfer import encoded_grid


def delete_edges(source, matrix, holes):
    omitted = {frozenset((-matrix[i][col], -matrix[j][col])) for col, i, j in holes}
    return [clause for clause in source if frozenset(clause) not in omitted]


class RectangleMatchingTests(TestCase):
    def test_all_graphs_through_five_demands(self):
        for n in range(1, 6):
            edges = list(combinations(range(n), 2))
            for mask in range(1 << len(edges)):
                active = [e for i, e in enumerate(edges) if (mask >> i) & 1]
                size = max(k for k in range(n // 2 + 1) if any(
                    len({v for e in group for v in e}) == 2*k for group in combinations(active, k)))
                graph = op.demand_graph(n, active)
                for target in (size, size + 1):
                    meter = prior.packed.Meter()
                    pairs, barrier = op.select_pairs(graph, target, meter)
                    if target > size:
                        self.assertIsNone(pairs)
                        self.assertLess(op.matching_bound(graph, barrier, meter), target)
                    else:
                        self.assertIsNone(barrier)
                        self.assertEqual(len({v for pair in pairs for v in pair}), 2*size)
                        self.assertTrue(all(e in active for e in pairs))

    def test_all_1331_rectangles_against_raw_truth(self):
        matrix, source = encoded_grid(5, 3, 557)
        names = sorted(abs(lit) for row in matrix for lit in row)
        assignments = 1 << len(names)
        full = (1 << assignments) - 1
        literal = {}
        for i, name in enumerate(names):
            bits = sum(1 << k for k in range(assignments) if k & (1 << i))
            literal[name], literal[-name] = bits, full ^ bits
        clauses = {}
        for row in source:
            bits = 0
            for v in row:
                bits |= literal[v]
            clauses[tuple(row)] = bits
        pairs = list(combinations(range(5), 2))
        for edits in product([None, *pairs], repeat=3):
            holes = [(j, *e) for j, e in enumerate(edits) if e]
            cnf = delete_edges(source, matrix, holes)
            truth = full
            for row in cnf:
                truth &= clauses[tuple(row)]
            mode, answer = op.decide(cnf, prior.packed.Meter())
            self.assertNotEqual(mode, 'search')
            self.assertEqual(answer.verdict, 'sat' if truth else 'unsat')

    def test_independent_replay_and_monotone_refutation(self):
        matrix, source = encoded_grid(8, 6, 811)
        star = [(0,0,1), (1,0,2), (2,0,3)]
        cnf = delete_edges(source, matrix, star)
        mode, answer = op.decide(cnf, prior.packed.Meter())
        self.assertEqual((mode, answer.verdict), ('barrier', 'unsat'))
        proof = answer.evidence
        self.assertEqual(len(proof['barrier']), 1)
        with patch.object(op, 'layout', side_effect=AssertionError), patch.object(op, 'augment', side_effect=AssertionError):
            self.assertEqual(op.check(cnf+[[123456]], proof, prior.packed.Meter()), 'unsat')
            changes = [dict(barrier=[]), dict(barrier=[True]), dict(barrier=[1,1]), dict(barrier=[99])]
            for edit in changes:
                with self.assertRaises(ValueError):
                    op.check(cnf, {**proof, **edit}, prior.packed.Meter())
            broken = deepcopy(proof)
            broken['matrix'][0] = broken['matrix'][1]
            with self.assertRaises(ValueError):
                op.check(cnf, broken, prior.packed.Meter())
            feasible = delete_edges(source, matrix, star + [(3,4,5)])
            with self.assertRaises(ValueError):
                op.check(feasible, proof, prior.packed.Meter())

    def test_boundary_fallback_and_budget(self):
        matrix, source = encoded_grid(5, 3, 7)
        for edits, expected in (([(0,0,1),(0,2,3)],'unsat'),
                                ([(0,0,1),(0,0,2),(0,1,2)],'sat')):
            cnf = delete_edges(source, matrix, edits)
            self.assertEqual(op.structural_evidence(cnf, prior.packed.Meter()), (None,None))
            mode, answer = op.decide(cnf, prior.packed.Meter())
            self.assertEqual((mode, answer.verdict), ('search', expected))
        for h in (1, 2, 3):
            _, intact = encoded_grid(h, 4, h)
            mode, answer = op.decide(intact + [intact[0], [*intact[0], intact[0][0]]], prior.packed.Meter())
            self.assertEqual((mode, answer.verdict), ('rectangle', 'sat'))
        with self.assertRaises(prior.packed.LimitReached):
            op.decide(source, prior.packed.Meter(limits=prior.packed.Limits(work=10)))


if __name__ == '__main__':
    main()
