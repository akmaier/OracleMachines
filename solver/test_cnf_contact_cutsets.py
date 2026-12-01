from copy import deepcopy
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_contact_cutsets as rule
from experiments import measure_cnf_contact_cutsets as measure

Meter = measure.packed.Meter


class ContactCutsetTests(TestCase):
    def test_find_cut_and_independent_bounds_on_every_five_vertex_graph(self):
        edges = list(combinations(range(5),2))
        for code in range(1 << len(edges)):
            graph = [0]*5
            neighbors = [set() for _ in graph]
            for i,(u,v) in enumerate(edges):
                if code & (1 << i):
                    graph[u] |= 1 << v
                    graph[v] |= 1 << u
                    neighbors[u].add(v)
                    neighbors[v].add(u)
            optimum = 0
            min_cut = 5
            for mask in range(32):
                verts = list(rule.base.indices(mask))
                degree = max(((graph[v] & mask).bit_count() for v in verts), default=0)
                if degree == 0:
                    optimum = max(optimum,len(verts))
                if degree <= 2:
                    min_cut = min(min_cut,5-len(verts))
            for budget in (0,1,2,3):
                cut = rule.find_cut(graph,31,budget,Meter())
                self.assertEqual(cut is None,min_cut > budget)
                if cut is not None:
                    packed = rule.best_packing(graph,31,cut,Meter())
                    self.assertLessEqual(len(cut),budget)
                    self.assertEqual(len(packed),optimum)
                    self.assertTrue(all(v not in neighbors[u] for u,v in combinations(packed,2)))
                    self.assertEqual(rule.component_bound(neighbors,cut,Meter()),optimum)

    def test_checked_deficit_single_clause_repair_and_malformed_proofs(self):
        n = 11
        def source(variant):
            w,h,holes = measure.old.shape('triple-blocked',n,variant)
            raw = measure.rectangles.generated(w,h,holes,1987)
            return [r+r[:1] for r in raw]+[[1000005,-1000005]]
        short, repaired = source('short'),source('repair')
        mode, proof = rule.propose(short,Meter())
        self.assertEqual(mode,'contact-cut-deficit')
        with patch.object(rule.base,'layout',side_effect=AssertionError), patch.object(rule,'best_packing',side_effect=AssertionError):
            self.assertEqual(rule.check(short,proof,Meter()),'unsat')
            with self.assertRaises(ValueError):
                rule.check(repaired,proof,Meter())
            group = proof['groups'][0]
            block = max(proof['blocks'],key=lambda b:len(b['vertices']))
            # Each kind of implicit clique edge must occur in the raw clauses.
            for a,b in [(group[0],group[1]),(block['outside'][0],block['vertices'][0]),
                        (block['outside'][0],block['outside'][1])]:
                stripped = [raw for raw in short if set(raw) != {-a,-b}]
                self.assertEqual(len(stripped)+1,len(short))
                with self.assertRaises(ValueError):
                    rule.check(stripped,proof,Meter())
            for key, value in [('cut',[]),('cut',[False]),('edges',[[0,0]]),('vertices',[])]:
                bad = deepcopy(proof)
                block = max(bad['blocks'],key=lambda b:len(b['vertices']))
                block[key] = value
                with self.assertRaises(ValueError):
                    rule.check(short,bad,Meter())
        self.assertEqual(rule.decide(repaired,Meter())[1].verdict,'sat')
