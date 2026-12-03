from itertools import combinations, product
from random import Random
import unittest

from experiments import measure_cnf_palette_boundary as cases

boundary, indexed = cases.boundary, cases.indexed


def meter():
    return indexed.Meter(limits=cases.LIMIT)


class ColorBoundaryTests(unittest.TestCase):
    def test_exact_orbit_number_and_dense_rank_under_permutations(self):
        for r in range(7):
            reps = list(boundary.representatives(r))
            self.assertEqual(len(reps),boundary.orbit_count(r))
            for i,w in enumerate(reps):
                for perm in boundary.RELABELINGS:
                    self.assertEqual(boundary.orbit_index(tuple(perm[c] for c in w)),i)
        with self.assertRaises(ValueError):
            boundary.orbit_index([True])

    def test_all_four_vertex_graphs_against_enumerated_colorings(self):
        edges = list(combinations(range(4),2))
        rng = Random(880647)
        for bits in range(1<<len(edges)):
            graph = [e for i,e in enumerate(edges) if bits & (1<<i)]
            named = rng.sample(range(4),bits%5)
            ext = boundary.ColorExterior(4,graph,named,meter())
            factor = ext.compile_factors(meter())
            orbit = ext.compile_orbits(meter())
            tree = ext.compile_forest(meter())
            projected = {tuple(w[v] for v in named) for w in product(range(3),repeat=4)
                         if all(w[u]!=w[v] for u,v in graph)}
            for w in product(range(3),repeat=len(named)):
                self.assertEqual(factor.point(w,meter()),w in projected)
                self.assertEqual(orbit.point(w,meter()),w in projected)
            if tree is not None:
                for _ in range(12):
                    masks = [rng.randrange(8) for _ in named]
                    ok = any(all(mask & (1<<c) for mask,c in zip(masks,w)) for w in projected)
                    self.assertEqual(tree.allows(masks,meter()),ok)

    def test_factor_overlap_palette_and_odd_cycle_recognition(self):
        # The equality diamond and an odd cycle with two taps constrain the same scope.
        edges = [(0,2),(0,3),(1,2),(1,3),(2,3)]
        n = cases.tap_cycle(edges,4,[0,1])
        factor = boundary.ColorExterior(n,edges,[0,1],meter()).compile_factors(meter())
        self.assertEqual(len(factor.factors),1)
        self.assertTrue(factor.factors[0][1])
        self.assertFalse(any(factor.point(p,meter()) for p in product(range(3),repeat=2)))
        edges = [(3+i,3+(i+1)%4) for i in range(4)]+[(i%3,3+i) for i in range(4)]
        free = boundary.ColorExterior(7,edges,[2,0,1],meter()).compile_factors(meter())
        self.assertEqual(free.factors,())
        # A tree attached to an odd cycle has an additional tap that must disappear.
        edges = [(3,4),(4,5),(5,3),(5,6),(6,7),(0,3),(0,4),(1,5),(2,6),(2,7)]
        prep = meter()
        reduced = boundary.ColorExterior(8,edges,[0,1,2],prep).compile_factors(prep)
        self.assertEqual(reduced.factors,(((0,1),True,None),))
        self.assertEqual(prep.counts['solve_pinned_exterior'],0)

    def test_unaligned_exterior_falls_back_and_queries_preserve_native_masks(self):
        rotate = sum(1<<(3*i+(i+1)%3) for i in range(3))
        roots = [(0,1,None,273),(1,2,None,273),(0,2,None,rotate),(2,3,0,0)]
        for scheme in ('orbit','forest','factors'):
            self.assertIsNone(boundary.compile_boundary_core(4,roots,scheme,meter()))
        roots = [(0,1,None,rotate),(1,2,None,rotate),(0,2,0,0),(2,3,1,0)]
        rng = Random(880387)
        for scheme in ('orbit','forest','factors'):
            comp = boundary.compile_boundary_core(4,roots,scheme,meter())
            for _ in range(60):
                masks = [rng.randrange(512) for _ in range(2)]
                ok = any(all(not (masks[j] if j is not None else m) & (1<<(3*w[u]+w[v]))
                             for u,v,j,m in roots) for w in product(range(3),repeat=4))
                self.assertEqual(comp.decide(masks,meter()),ok)

    def test_named_ports_validation_and_budget_unwind(self):
        with self.assertRaises(ValueError):
            boundary.ColorExterior(2,[(0,0)],[1],meter())
        with self.assertRaises(ValueError):
            boundary.ColorExterior(3,[],[1,1],meter())
        ext = boundary.ColorExterior(18,[],range(18),meter())
        trial = meter()
        initial = trial.live
        with self.assertRaises(indexed.frontier.packed.LimitReached):
            ext.compile_orbits(trial)
        self.assertEqual(trial.live,initial)
        forest = ext.compile_forest(trial)
        self.assertTrue(forest.allows([7]*18,trial))
        with self.assertRaises(ValueError):
            forest.allows([8]*18,trial)
