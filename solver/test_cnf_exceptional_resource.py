from copy import deepcopy
from itertools import combinations
from unittest import TestCase, main
from unittest.mock import patch

from experiments import cnf_exceptional_resource as rule
from experiments import measure_cnf_rectangle_matching as prior
from solver.test_cnf_signed_proof_transfer import encoded_grid
from solver.test_cnf_rectangle_matching import delete_edges


class ExceptionalResourceTests(TestCase):
    def test_all_five_demand_exception_graphs_against_truth_tables(self):
        matrix, source = encoded_grid(5, 3, 11664)
        names = sorted(abs(v) for row in matrix for v in row)
        worlds = 1 << len(names)
        full = (1 << worlds) - 1
        literal, tables = {}, {}
        for i, name in enumerate(names):
            positive = sum(1 << w for w in range(worlds) if w & (1 << i))
            literal[name], literal[-name] = positive, full ^ positive
        for row in source:
            bits = 0
            for v in row:
                bits |= literal[v]
            tables[tuple(row)] = bits
        edges = list(combinations(range(5), 2))
        contexts = [[], [(1,0,1),(2,0,1)], [(1,0,1),(2,1,2)], [(1,0,1),(2,2,3)]]
        for mask in range(1 << len(edges)):
            holes = [(0,a,b) for i,(a,b) in enumerate(edges) if mask >> i & 1]
            for ordinary in contexts:
                cnf = delete_edges(source, matrix, holes + ordinary)
                truth = full
                for row in cnf:
                    truth &= tables[tuple(row)]
                mode, answer = rule.decide(cnf, prior.packed.Meter())
                self.assertNotEqual(mode, 'search')
                self.assertEqual(answer.verdict, 'sat' if truth else 'unsat')

    def test_every_five_vertex_clique_instance(self):
        graph_edges = list(combinations(range(5), 2))
        for mask in range(1 << len(graph_edges)):
            edges = {e for i,e in enumerate(graph_edges) if mask >> i & 1}
            largest = max(len(s) for k in range(1,6) for s in combinations(range(5), k)
                          if all(e in edges for e in combinations(s, 2)))
            # Two isolated vertices ensure at least three resources even at k=5.
            for k in (2, 3, 4, 5):
                source = prior.generated(7-k+1, 7, [(0,a,b) for a,b in sorted(edges)], 5558+k)
                mode, answer = rule.decide(source, prior.packed.Meter())
                self.assertNotEqual(mode,'search')
                self.assertEqual(answer.verdict, 'sat' if largest >= k else 'unsat')

    def test_independent_cover_and_rejected_edits(self):
        matrix, source = encoded_grid(8, 6, 1884)
        star = [(0,0,i) for i in (1,2,3)]
        cnf = delete_edges(source, matrix, star+[(1,0,4)])
        mode, answer = rule.decide(cnf, prior.packed.Meter())
        self.assertEqual((mode,answer.verdict), ('conditioned-cover','unsat'))
        proof = answer.evidence
        self.assertGreater(len(proof['nodes']), 1)
        with patch.object(rule, 'layout', side_effect=AssertionError), patch.object(rule.matching, 'select_pairs', side_effect=AssertionError):
            self.assertEqual(rule.check(cnf+[[999999]],proof,prior.packed.Meter()),'unsat')
            for nodes in (proof['nodes'][:-1], proof['nodes']+[0], [-1], [True], [-100]):
                with self.assertRaises(ValueError):
                    rule.check(cnf, {**proof,'nodes':nodes},prior.packed.Meter())
            for b in ([[99]], [[True]], [[1,1]]):
                with self.assertRaises(ValueError):
                    rule.check(cnf, {**proof,'barriers':b},prior.packed.Meter())
            bad = deepcopy(proof)
            bad['matrix'][0] = bad['matrix'][1]
            with self.assertRaises(ValueError):
                rule.check(cnf, bad, prior.packed.Meter())
            relaxed = delete_edges(source, matrix, star+[(1,0,4),(2,5,6)])
            with self.assertRaises(ValueError):
                rule.check(relaxed, proof, prior.packed.Meter())
        _, fresh = rule.decide(relaxed, prior.packed.Meter())
        self.assertEqual(fresh.verdict,'sat')

    def test_disconnected_column_cache_and_boundary(self):
        for h,w in ((8,6),(11,9)):
            matrix, source = encoded_grid(h,w,99+h)
            cross = [(0,a,b) for a,b in combinations(range(h),2) if a//2 != b//2]
            cnf = delete_edges(source, matrix, cross)
            self.assertEqual(rule.decide(cnf,prior.packed.Meter())[1].verdict,'sat')
            missing = [(0,0,1),(0,2,3)]
            cnf = delete_edges(source,matrix,missing)
            m = prior.packed.Meter()
            self.assertEqual(rule.decide(cnf,m)[0], 'exception-capacity')
            previous = None
            for reuse in (True, False):
                m = prior.packed.Meter()
                _, proof = rule.propose(cnf,m,reuse=reuse,try_capacity=False)
                self.assertEqual(rule.check(cnf,proof,m), 'unsat')
                if reuse:
                    self.assertGreater(m.counts['residual_hit'],0)
                    previous = proof
                else:
                    self.assertEqual(proof,previous)
            two = delete_edges(source,matrix, missing + [(1,0,1),(1,2,3)])
            self.assertIsNone(rule.layout(two,prior.packed.Meter()))
        with self.assertRaises(prior.packed.LimitReached):
            rule.decide(cnf,prior.packed.Meter(limits=prior.packed.Limits(work=500)))


if __name__ == '__main__':
    main()
