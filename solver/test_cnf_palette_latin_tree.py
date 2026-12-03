from itertools import product
from random import Random
import unittest

from experiments import measure_cnf_palette_latin_tree as cases


class LatinTreeTests(unittest.TestCase):
    def test_shuffled_nested_and_nonassociative_laws(self):
        for b, kind in [(4,'twisted pair'), (4,'Steiner tree'), (5,'mixed chain'),
                        (6,'mixed balanced'), (5,'S3 balanced')]:
            m,rows,_ = cases.fixture_rows(b,kind,74169)
            for seed in range(4):
                _, report = cases.decode_check(rows,b,m,seed)
                self.assertEqual(report['outcome'],'recognized')
                self.assertEqual(report['gates'],b-2)

    def test_exhaustive_complete_colorings_with_hidden_names(self):
        rows = [tuple(i*2+x for i,x in enumerate((*inputs,sum(inputs)%2)))
                for inputs in product(range(2),repeat=3)]
        hidden,report = cases.decode_check(rows,4,2,771)
        names, law = cases.trees.recover(hidden,4,cases.prior.meter())
        self.assertEqual(report['tables'],1)
        for colors in product(range(3),repeat=8):
            self.assertEqual(law.point([colors[v] for v in names],cases.prior.meter()),
                             cases.prior.permits(colors,hidden))

    def test_failed_composition_and_ambiguity(self):
        for kind,b in [('middle weight',5),('one changed',4),('one missing',4)]:
            m,rows,_ = cases.fixture_rows(b,kind,672)
            for seed in range(3):
                self.assertEqual(cases.decode_check(rows,b,m,seed)[1]['outcome'],'declined')
        for kind,count in [('Klein',15),('S3',5)]:
            rows = cases.groups.scope_rows(5,kind,Random(87))
            self.assertEqual(cases.topology_count(rows,5,len(cases.groups.operation(kind))),count)
        self.assertEqual(cases.continuation_widths(8)['best_tree_peak_symbols'],10)

    def test_checked_signed_witness_and_negative_under_same_rules(self):
        raw,names = cases.signed_fixture(4,'twisted pair',87263)
        setup = cases.prior.meter()
        profile = cases.previous.signed.compile_signed_nae(raw,setup,scheme='latin-tree')
        self.assertIsInstance(profile.table.factors[0][2],cases.trees.LatinTree)
        oracle = cases.previous.signed.compile_signed_nae(raw,cases.prior.meter(),scheme='explicit')
        for units in cases.previous.signed_queries(4,names,762):
            ok,model = profile.answer(units,cases.prior.meter(profile.words),witness=True)
            self.assertEqual(ok,oracle.answer(units,cases.prior.meter(oracle.words))[0])
            if ok:
                self.assertTrue(set(units)<=model and all(set(row) & model for row in raw))
            else:
                self.assertIsNone(model)

    def test_marked_core_tree_scheme(self):
        b, m = 4, 6
        scopes = cases.groups.scope_rows(b,'twisted pair',Random(18))
        size, edges = cases.prior.prior.hypergraph(b,m,scopes)
        roots = [(u,v,None,273) for u,v in edges]
        roots += [(v,size+v,v,0) for v in range(b*m)]
        core = cases.prior.boundary.compile_boundary_core(size+b*m,roots,'latin-tree',cases.prior.meter())
        self.assertIsInstance(core.table.factors[0][2],cases.trees.LatinTree)
        for colors in cases.prior.make_queries(b,m,Random(718)):
            masks = [511 ^ (1 << (3*color)) for color in colors]
            self.assertEqual(core.decide(masks,cases.prior.meter()),cases.prior.permits(colors,scopes))
