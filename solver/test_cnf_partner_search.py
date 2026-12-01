from copy import deepcopy
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_partner_search as rule
from experiments.measure_cnf_partner_search import cycle_ring, packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class PartnerSearchTests(TestCase):
    def test_partial_matchings_hall_sets_and_rollback_on_512_support_graphs(self):
        active = [(0,1), (2,3), (4,5)]
        for masks in product(range(8), repeat=3):
            domains = {pair:list(rule.indices(mask)) for pair,mask in zip(active,masks)}
            owner, changes, meter = [-1]*3, [], packed.Meter()
            snapshots = []
            for root in range(3):
                snapshots.append((len(changes), owner.copy(), meter.live))
                hall = rule.augment(active, root, domains, owner, changes, meter)
                possible = any(len(set(js)) == len(js) for js in product(*(domains[p] for p in active[:root+1])))
                self.assertEqual(hall is None, possible)
                if hall is not None:
                    self.assertLess(len(set().union(*(domains[active[i]] for i in hall))), len(hall))
                    break
                self.assertEqual({i for i in owner if i >= 0}, set(range(root+1)))
                self.assertTrue(all(i == -1 or j in domains[active[i]] for j,i in enumerate(owner)))
            for mark, saved, live in reversed(snapshots):
                rule.rollback(owner, changes, mark, meter)
                self.assertEqual(owner, saved)
                self.assertEqual(meter.live, live)

    def test_4096_signed_resource_edits_against_raw_assignments(self):
        matrix, raw = encoded_grid(6,3,118623)
        edges = [(a,b) for a in range(3) for b in range(3,6)]
        base = {(i%2,a,b) for i,(a,b) in enumerate(edges)}
        edits = [(2,a,b) for a,b in edges] + [(1-i%2,*edges[i]) for i in range(3)]
        viable = []
        for choices in product(range(3), repeat=6):
            occupied = {(choices[a],a,b) for a,b in combinations(range(6),2) if choices[a] == choices[b]}
            if occupied <= base | set(edits):
                viable.append(occupied)
        modes = set()
        for mask in range(1 << len(edits)):
            holes = base | {p for i,p in enumerate(edits) if mask & (1 << i)}
            expected = 'sat' if any(r <= holes for r in viable) else 'unsat'
            source = delete_edges(raw, matrix, holes)
            columns = [[(a,b) for j,a,b in holes if j==c] for c in range(3)]
            mode, proof = rule.saturated_evidence(matrix, columns, source, packed.Meter())
            self.assertEqual(rule.check(source, proof, packed.Meter()), expected)
            modes.add(mode)
            if mask % 103 == 0:
                self.assertEqual(rule.decide(source, packed.Meter())[1].verdict, expected)
        self.assertEqual(modes, {'partner-tree-model','partner-tree-deficit'})

    def test_branch_choices_must_cover_the_source_including_stranded_leaves(self):
        matrix, raw = encoded_grid(6,3,7416)
        holes = [(j,base+a,base+b) for base in (0,3) for j,(a,b) in enumerate(((0,1),(0,2),(1,2)))]
        source = delete_edges(raw,matrix,holes)
        columns = [[(a,b) for col,a,b in holes if col==j] for j in range(3)]
        mode, proof = rule.saturated_evidence(matrix, columns, source, packed.Meter(), factor=False)
        self.assertEqual(mode, 'partner-tree-deficit')
        self.assertEqual(len(proof['tape'][0][1]), 2)
        self.assertTrue(any(items == [] for _,items in proof['tape']))
        with patch.object(rule, 'augment', side_effect=AssertionError), patch.object(rule, 'search', side_effect=AssertionError):
            self.assertEqual(rule.check([r+r[:1] for r in source]+[[7,-7]], proof, packed.Meter()), 'unsat')
            row, opts = proof['tape'][0]
            for tape in ([[row,opts[:1]]] + proof['tape'][1:], [[row,opts*2]]+proof['tape'][1:],
                         proof['tape'][:-1], proof['tape']+[False], [[row,[row]]]):
                with self.assertRaises(ValueError):
                    rule.check(source, {**proof,'tape':tape}, packed.Meter())
            # Authorize a missing cross-branch partner or a three-demand clique.
            for new in ([(0,0,3)], [(0,0,2),(0,1,2)]):
                with self.assertRaises(ValueError):
                    rule.check(delete_edges(source,matrix,new), proof, packed.Meter())

    def test_resource_repair_invalidates_deficit_and_rebuild_agrees(self):
        width,height,holes = cycle_ring(4,4,True,False)
        matrix,raw = encoded_grid(height,width,88124)
        source = delete_edges(raw,matrix,holes)
        mode, answer = rule.decide(source,packed.Meter())
        self.assertEqual((mode,answer.verdict), ('partner-tree-deficit','unsat'))
        _, rebuilt = rule.decide(source,packed.Meter(),reuse=False)
        self.assertEqual(rebuilt.evidence, answer.evidence)
        proof = deepcopy(answer.evidence)
        hall = next(event for event in proof['tape'] if event[0]=='hall')
        hall[1] = [hall[1][0]]
        with self.assertRaises(ValueError):
            rule.check(source,proof,packed.Meter())
        fixed = delete_edges(raw,matrix,cycle_ring(4,4,True,True)[2])
        self.assertEqual(rule.decide(fixed,packed.Meter())[1].verdict,'sat')
        with self.assertRaises(ValueError):
            rule.check(fixed,answer.evidence,packed.Meter())

    def test_independent_cycles_and_guarded_rectangles(self):
        for repaired,expected in ((False,'unsat'),(True,'sat')):
            width,height,holes = cycle_ring(4,3,False,repaired)
            matrix,raw = encoded_grid(height,width,128994)
            source = delete_edges(raw,matrix,holes)
            for factor in (True,False):
                meter = packed.Meter()
                _, answer = rule.decide(source,meter,factor=factor)
                self.assertEqual(answer.verdict,expected)
                self.assertEqual(meter.counts['partner_split'] > 0, not factor)
        self.assertIsNone(rule.saturated_evidence(matrix[:-1], [[]]*width, source, packed.Meter()))
        triangle = [[(0,1),(0,2),(1,2)]] + [[] for _ in range(width-1)]
        self.assertIsNone(rule.saturated_evidence(matrix, triangle, source, packed.Meter()))
