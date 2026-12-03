from itertools import product
from random import Random
import unittest

from experiments import measure_cnf_palette_count_layer as cases


class CountLayerTests(unittest.TestCase):
    def test_exact_membership_after_rebinding(self):
        k = 3
        rows, original = cases.fixture(k, 1, 28731)
        names, law = cases.counting.recover(rows,k+1,cases.meter())
        scopes = set(rows)
        for choices in product(range(4), repeat=k+1):
            pinned = {original[4*i+x] for i,x in enumerate(choices)}
            # Only color zero occurs on every shore.
            colors = [0 if v in pinned else 1+(v in original[-4:]) for v in names]
            self.assertEqual(law.point(colors,cases.meter()),tuple(sorted(pinned)) not in scopes)

    def test_edited_controls_change_type_with_anonymous_output(self):
        for k,r,expected in [(4,'one flip',0),(4,'two flips',2),(5,'one flip',1)]:
            found = cases.direct(k,r,32510)
            self.assertEqual(found['radius'],expected)
            if (k,r) == (4,'two flips'):
                self.assertFalse(found['planted_output'])
        self.assertFalse(cases.direct(5,'two flips',32510)['recognized'])
        self.assertFalse(cases.direct(4,'one row',32510)['recognized'])

    def test_cutoff_and_parity_only(self):
        for k in (64,65,129):
            for radius in (None,0,k//2,k):
                law = cases.counting.CountLayer(k,radius)
                for weight in (0,k//2,k):
                    values = [2]*weight + [0]*(k-weight)
                    for y in range(4):
                        colors = [0 if v==x else int(i==k)+1
                                  for i,x in enumerate([*values,y]) for v in range(4)]
                        expected = 2*(weight%2) + int(weight==radius)
                        self.assertEqual(law.point(colors,cases.meter()),y!=expected)

    def test_boundary_and_signed_entry_points(self):
        k = 3
        rows,_ = cases.fixture(k,2,5144)
        prior = cases.earlier.prior
        width = 4*(k+1)
        size,edges = prior.prior.hypergraph(k+1,4,rows)
        roots = [(u,v,None,273) for u,v in edges] + [(v,size+v,v,0) for v in range(width)]
        core = prior.boundary.compile_boundary_core(size+width,roots,'count-layer',cases.meter())
        self.assertIsInstance(core.table.factors[0][2],cases.counting.CountLayer)
        for colors in prior.make_queries(k+1,4,Random(8621)):
            masks = [511 ^ (1 << (3*color)) for color in colors]
            self.assertEqual(core.decide(masks,cases.meter()),prior.permits(colors,rows))
        raw,names = cases.signed_fixture(k+1,2,8167)
        profile = cases.base.signed.compile_signed_nae(raw,cases.meter(),scheme='count-layer')
        self.assertIsInstance(profile.table.factors[0][2],cases.counting.CountLayer)
        oracle = cases.base.signed.compile_signed_nae(raw,cases.meter(),scheme='explicit')
        for pins in cases.base.signed_queries(k+1,names,762):
            ok,model = profile.answer(pins,cases.meter(profile.words),witness=True)
            self.assertEqual(ok,oracle.answer(pins,cases.meter(oracle.words))[0])
            if ok:
                self.assertTrue(set(pins)<=model and all(set(row) & model for row in raw))
