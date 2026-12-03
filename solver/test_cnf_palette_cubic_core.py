"""Regression checks for recovering, restricting and lifting a cubic core."""
from itertools import product
from random import Random
import unittest

from experiments import cnf_palette_cubic_core as core
from experiments import cnf_palette_cubic_minimizers as minimizers
from experiments import measure_cnf_palette_cubic_core as study


class CubicCoreTests(unittest.TestCase):
    def test_raw_and_boundary_routes(self):
        raw,_ = study.signed_fixture(7,'56 seeds',15003)
        profile = study.base.signed.compile_signed_nae(raw,study.meter(),scheme='cubic-core')
        self.assertEqual(len(profile.table.factors[0][2].forms),6)
        shared = study.prior.prior.prior.prior.previous.single.earlier.prior
        rows,_ = study.fixture(3,'one triple',514923)
        size,edges = shared.prior.hypergraph(4,4,rows)
        roots = [(u,v,None,273) for u,v in edges]+[(v,size+v,v,0) for v in range(16)]
        boundary = shared.boundary.compile_boundary_core(size+16,roots,'cubic-core',study.meter())
        self.assertIsInstance(boundary.table.factors[0][2],core.CubicCore)
        for colors in shared.make_queries(4,4,Random(38713)):
            masks = [511 ^ (1 << (3*c)) for c in colors]
            self.assertEqual(boundary.decide(masks,study.meter()),shared.permits(colors,rows))

    def test_factor_and_fibers_in_physical_coordinates(self):
        rng = Random(541232)
        for k in range(3,8):
            for _ in range(20):
                terms = tuple(t for t in range(1<<k) if t.bit_count() in (2,3) and rng.randrange(3)==0)
                law = core.anf.Polynomial(k+1,terms)
                compact = core.factor(law,study.meter())
                expected = [law.value(x,study.meter()) for x in range(1<<k)]
                self.assertEqual(expected,[compact.value(x,study.meter()) for x in range(1<<k)])
                for _ in range(30):
                    free = rng.randrange(1<<(k+1))
                    pivot = free & -free
                    forced = rng.randrange(1<<(k+1)) & ~free
                    if not pivot and core.parity(forced):
                        continue
                    base = forced | (pivot if core.parity(forced) else 0)
                    slope,offset = rng.randrange(1<<(k+1)),rng.randrange(2)
                    exists = any(not (expected[x & ((1<<k)-1)] ^ core.parity(x & slope) ^ offset)
                                 for x in range(1<<(k+1)) if not ((x ^ base) & ~free) and not core.parity(x))
                    self.assertEqual(compact._restricted(base,pivot,free ^ pivot,slope,offset,study.meter()),exists)

    def test_hidden_coordinates_and_all_physical_minimizers(self):
        for k,family in [(4,'quadratic'),(5,'one triple'),(5,'hinge'),(6,'disjoint'),(6,'seven seeds')]:
            row = study.supplied(k,family,31426,exhaustive=True)
            self.assertEqual(row['lifts_checked'],row['nearest'])
            self.assertEqual(row['nearest'],row['seeds'] << row['rank'])

    def test_multiword_restriction_and_kernel(self):
        # Put one coordinate of each two-bit parity group across a word boundary.
        groups = [(0,67),(3,81),(64,119)]
        triples = [sum(1<<i for i in triple) for triple in product(*groups)]
        cross = (1<<69) | (1<<118)
        masks = [1]*132
        rng = Random(83352)
        for terms in (triples,triples+[cross]):
            law = core.anf.Polynomial(132,tuple(terms))
            compact = core.factor(law,study.meter(law.words))
            self.assertEqual(len(compact.forms),3)
            for _ in range(140):
                for i in (0,67,3,81,64,119,69,118,131):
                    masks[i] = rng.choice((5,10,6,9,1,2,4,8,7))
                self.assertEqual(law.has_scope(masks,study.meter()),compact.has_scope(masks,study.meter()))

    def test_degree_and_budget_controls(self):
        for family in ('quartic','perturbation'):
            table,_ = study.planted(6,family,3901)
            self.assertIsNone(next(core.descriptions(table,6,study.meter()),None))
        large = core.factor(core.anf.Polynomial(13,(7,56,448,3584)),study.meter())
        with self.assertRaises(study.LimitReached):
            minimizers.nearest(large,study.meter(large.words))
        for term in (0,1,15,32):
            with self.assertRaises(ValueError):
                core.factor(core.anf.Polynomial(6,(term,)),study.meter())
