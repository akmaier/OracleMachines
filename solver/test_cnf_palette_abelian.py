from itertools import product
from random import Random
import unittest

from experiments import measure_cnf_palette_abelian as cases

prior = cases.prior
abelian = cases.abelian


class HiddenAbelianTests(unittest.TestCase):
    def test_invariant_factors_after_arbitrary_renamings(self):
        for factors, expected in [((2,2),(2,2)), ((2,3),(6,)), ((4,6),(12,2)),
                                  ((2,4,2),(4,2,2)), ((3,3),(3,3)), ((4,4),(4,4))]:
            m = abelian.prod(factors)
            rng = Random(23*m)
            for _ in range(3):
                perm = rng.sample(range(3*m),3*m)
                rows = [tuple(sorted(perm[v] for v in edge)) for edge in cases.group_scopes(3,factors,rng)]
                names, law = abelian.recover(rows,3,prior.meter())
                self.assertEqual(law.radices, expected)
                for w in prior.make_queries(3,m,rng):
                    self.assertEqual(law.point([w[v] for v in names],prior.meter()), prior.permits(w,rows))

    def test_latin_census_reconstructs_all_squares_and_distances(self):
        result = cases.latin_census()
        self.assertEqual((result['cyclic'],result['klein']), (432,144))
        d = result['between_types_changed_outputs']
        self.assertEqual(min(d),4)
        self.assertEqual(sum(d.values()),432*144)

    def test_multi_digit_addition_and_word_boundaries(self):
        for radices in [(2,)*8,(8,4,4),(3,4,5),(6,2),(2,)*69]:
            law = abelian.AbelianCoordinates(radices)
            rng = Random(law.order)
            def encode(digits):
                value = 0
                for d,n in reversed(list(zip(digits,radices))):
                    value = n*value+d
                return value
            for _ in range(300):
                x = [rng.randrange(n) for n in radices]
                y = [rng.randrange(n) for n in radices]
                z = [(a+b)%n for a,b,n in zip(x,y,radices)]
                self.assertEqual(law.add(encode(x),encode(y)),encode(z))

    def test_controls_preserving_pair_coverage(self):
        for kind,b in [('noncommutative',3),('Steiner loop',3),('corrupted plane',4)]:
            scopes = cases.negative_control(kind,Random(87))
            for route in [abelian.recover,abelian.recover_table]:
                self.assertIsNone(route(scopes,b,prior.meter()))
        audit = prior.meter()
        self.assertIsNone(abelian.recover_table(cases.negative_control('Steiner loop',Random(87)),3,audit))
        self.assertGreater(audit.counts['verify_group_associativity'],0)
        audit = prior.meter()
        self.assertIsNone(abelian.recover(cases.negative_control('corrupted plane',Random(87)),4,audit))
        self.assertGreater(audit.counts['verify_group_scope'],0)

    def test_signed_inputs_partial_pins_and_witnesses(self):
        raw, names = cases.signed_fixture(3,(2,2),98777)
        inputs = [list(row) for row in raw]
        profile = cases.signed.compile_signed_nae(inputs,prior.meter())
        inputs.clear()
        self.assertIsInstance(profile.table.factors[0][2],abelian.AbelianCoordinates)
        for a,b,c in product(range(4),repeat=3):
            units = (names[a][1],names[4+b][1],names[8+c][1])
            ok, model = profile.answer(units,prior.meter(),witness=True)
            self.assertEqual(ok, a^b^c != 0)
            if ok:
                self.assertTrue(set(units) <= model and all(set(row) & model for row in raw))
        for units in [(names[0][1],-names[0][1]), tuple(-x for x in names[1])]:
            self.assertEqual(profile.answer(units,prior.meter(),witness=True),(False,None))
        with self.assertRaises(ValueError):
            profile.answer([1234],prior.meter())
        duplicate = cases.signed.compile_signed_nae(raw+raw[:9],prior.meter(),scheme='abelian-table')
        self.assertIsInstance(duplicate.table.factors[0][2],abelian.AbelianTable)

    def test_unsupported_signed_encodings_decline(self):
        raw, names = cases.signed_fixture(3,(2,2),100)
        bad_scope = tuple(-x for x in (names[0][0],names[4][1],names[8][0]))
        for source in [raw+(bad_scope,),raw+((),),raw+((0,),),raw+((22,-22),),
                       tuple(cl for cl in raw if set(cl)!=set(names[0])),
                       raw+((names[0][0],-names[1][1]),)]:
            self.assertIsNone(cases.signed.compile_signed_nae(source,prior.meter()))
        # Change a complete triple of forbiddances locally, inducing inconsistent frames.
        corrupt = []
        for clause in raw:
            if len(clause)==3 and any(-x in clause for x in names[0]) and any(-x in clause for x in names[4]):
                clause = tuple(-names[8][(names[8].index(-x)+1)%3] if -x in names[8] else x for x in clause)
            corrupt.append(clause)
        self.assertIsNone(cases.signed.compile_signed_nae(corrupt,prior.meter()))

    def test_hidden_group_in_normal_marked_core(self):
        # Expose every terminal through a distinct active root. Queries supply native masks.
        b, m = 3, 4
        selected = cases.group_scopes(b,(2,2),Random(44))
        n, edges = prior.prior.hypergraph(b,m,selected)
        roots = [(u,v,None,273) for u,v in edges]
        roots += [(v,n+v,v,0) for v in range(b*m)]
        for scheme in ['abelian','abelian-table']:
            core = prior.boundary.compile_boundary_core(n+b*m,roots,scheme,prior.meter())
            self.assertIsInstance(core.table.factors[0][2], (abelian.AbelianCoordinates,abelian.AbelianTable))
            for w in prior.make_queries(b,m,Random(96)):
                # Fix both endpoints to avoid adding incidental free dummy dimensions.
                masks = [511 ^ (1 << (3*c)) for c in w]
                self.assertEqual(core.decide(masks,prior.meter()),prior.permits(w,selected))
