from itertools import permutations, product
from random import Random
import unittest

from experiments import cnf_palette_correspondence as rules
from experiments import measure_cnf_palette_correspondence as bench


class PaletteCorrespondenceTests(unittest.TestCase):
    def test_strict_transport_recognizes_exactly_identity_cycle_products(self):
        edges = ((0,1), (1,2), (2,3), (3,0))
        choices = range(3)
        for maps in product(permutations(choices), repeat=4):
            conflicts = {(u,c,v,p[c]) for (u,v),p in zip(edges,maps) for c in choices}
            domains, graph, denied = bench.projected(4, conflicts)
            meter = bench.rule.packed.Meter()
            model = rules.transport(domains, graph, denied, range(4), meter, {})
            p,q,r,s = maps
            consistent = all(s[r[q[p[c]]]] == c for c in choices)
            self.assertEqual(model is not None, consistent)
            if model is not None:
                self.assertTrue(all((model[u],model[v]) not in denied for u,v in edges))

    def test_directional_load_uses_neighbor_fixed_value(self):
        # Fixing a choice of vertex 1 blocks one choice at 0. Fixing vertex 0
        # can block every choice at 1. Only 0 can be removed first.
        domains, graph, denied = bench.projected(2, {(0,0,1,c) for c in range(3)})
        meter = bench.rule.packed.Meter()
        load = rules.edge_loads(domains, graph, denied, meter)
        self.assertEqual((load[0][1],load[1][0]), (1,3))
        removed, live = rules.peel(graph, load, meter)
        self.assertEqual((removed, live), ([0,1], []))
        info = {}
        model = rules.restore(domains, graph, denied, live, [], removed, meter, info)
        self.assertNotIn(tuple(model), denied)
        self.assertEqual(info['max_restored_neighbors'], 1)

    def test_partial_and_nonmatching_relations_against_exhaustive_search(self):
        rng = Random(966431)
        for n in range(1,7):
            for _ in range(36):
                conflicts = {(u,a,v,b) for u in range(n) for v in range(u+1,n)
                             for a,b in product(range(3), repeat=2) if rng.random()<0.31}
                expected = 'unsat' if bench.reference(n, conflicts, None) is None else 'sat'
                for scheme in ('transport','peel-transport'):
                    run = bench.run_projection(n, conflicts, bench.prior.NOMINAL, scheme)
                    self.assertEqual(run['verdict'], expected)
