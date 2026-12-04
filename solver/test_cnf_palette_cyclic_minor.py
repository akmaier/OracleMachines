"""Regression cases for rank-one losses, sparse minor certificates and physical lifts."""
from math import comb
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase

from experiments import cnf_palette_cubic_profiles as cubic
from experiments import cnf_palette_cyclic_minor as minor
from experiments import cnf_palette_cyclic_profiles as cyclic
from experiments import cnf_palette_trace_profile as trace
from experiments import measure_cnf_palette_cyclic_minor as panel


class TraceDirectionTests(TestCase):
    def test_exact_gain_in_the_physical_coordinates(self):
        for s in range(4, 25):
            _, raw = panel.prior.first_field(s)
            rng = Random(48000+s)
            a, b = [rng.randrange(1,1 << s) for _ in range(2)]
            bases = cubic.frobenius_basis(s,raw)
            coefficients = [(d,raw(a, panel.prior.linear(row,b))) for d,row in enumerate(bases)]
            maps = panel.sparse.make_maps([coefficients],bases,raw)
            chart = cubic.CubicChart(maps,s,raw)
            self.assertEqual(comb(s,3)-chart.codimension-s*(s-3),trace.gain(s),s)
            kernel = trace.physical_parameters(s,maps,raw)
            if s>=5:
                self.assertEqual(kernel,[b])
            else:
                self.assertEqual(len(kernel),s)

    def test_gcd_recognition_agrees_with_general_weighted_recognition(self):
        for s in (7,8,11,16,22):
            _, law = panel.prior.first_field(s)
            bases = cubic.frobenius_basis(s,law)
            for edits in range(4):
                parts,_ = minor.partition_edits(s,edits)
                data = trace.unit_obstruction(s,parts)
                maps = panel.sparse.make_maps([[(d,1) for d in row] for row in parts],bases,law)
                kernel = trace.physical_parameters(s,maps,law)
                self.assertEqual(len(kernel),data['trace_parameter_bits'])

    def test_every_rank_two_mark_wastes_capacity_at_tight_widths(self):
        for s in (9,11,16,22):
            row = panel.rank_two_check(s)
            self.assertEqual(row['loss_at_tightness'],2*s-4)
            self.assertEqual(trace.low_rank_gain_bound(s,1), trace.gain(s))

    def test_nonunit_mixed_trace_directions(self):
        s = 11
        _, law = panel.prior.first_field(s)
        bases = cubic.frobenius_basis(s,law)
        parameters = (3,17)
        coeffs = [[(d,panel.prior.linear(row,b)) for d,row in enumerate(bases)] for b in parameters]
        a,b = panel.sparse.make_maps(coeffs,bases,law)
        rows = [tuple(x ^ law(13,y) for x,y in zip(a,b)), tuple(law(19,y) for y in b)]
        kernel = trace.physical_parameters(s,rows,law)
        self.assertEqual(len(kernel),2)
        self.assertEqual({kernel[0],kernel[1],kernel[0]^kernel[1]},{3,17,18})

    def test_branch_screen_matches_all_direct_toggles(self):
        for s in (11,22):
            screen = minor.first_block_repairs(s)
            parts,_ = minor.partition_edits(s,0)
            layout = cyclic.OrbitLayout(s)
            for axis,deficit in screen['deficits'].items():
                rows = [tuple(set(parts[0])^{axis}),*parts[1:]]
                direct = cyclic.ResidueSystem(layout,rows,3)
                self.assertEqual(deficit,direct.missing)
            self.assertGreater(trace.unit_obstruction(s,parts)['missing_lower_bound'],0)


class NativeMinorTests(TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.exe = minor.build_native(temp.name)

    def test_short_shifted_recurrence_cannot_certify_a_singular_minor(self):
        result = minor.probe(self.exe,[[(0,0)],[(0,0)]],11,0x7ff,[0,1])
        self.assertLess(result['complexity'],2)
        self.assertIsNone(result['solution'])

    def test_odd_repeated_and_reused_targets(self):
        for s,axis in ((11,2),(22,9),(82,5)):
            parts,_ = minor.partition_edits(s,0)
            rows = [tuple(sorted(set(parts[0])^{axis})),*parts[1:]]
            _,law = panel.prior.first_field(s)
            chart = minor.MinorChart(s,rows,law,self.exe)
            for target in ([0,3,7,21],[0,3,7,7]):
                fit = chart.solve(target)
                normalized = [v for v in set(target) if target.count(v)%2]
                # Check raw field products independently on every label at width eleven.
                labels = range(1 << s) if s==11 else [0,1,7,31,(1 << s)-1]
                panel.prior.verify(s,chart.profiles,normalized,fit,labels,law)
            self.assertEqual(chart.syndrome([7]),0)
            with self.assertRaises(ValueError):
                chart.syndrome([15])
        with self.assertRaises(minor.MinorMiss):
            minor.MinorChart(82,parts,law,self.exe)

    def test_hidden_basis_recovery_and_same_map_baseline(self):
        parts,_ = minor.partition_edits(22,0)
        rows = [tuple(set(parts[0])^{9}),*parts[1:]]
        row = panel.hidden_width(22,rows,self.exe)
        self.assertEqual((row['supplied'],row['recovered'],row['checked_coefficients']),(5,3,1794))
        self.assertNotEqual(row['unit'],1)

    def test_portable_field_embedding_and_primary_normal_basis(self):
        for s in (11,22,82,191):
            for f in cyclic.rotation_factors(s)[1:]:
                modulus,root = minor.residue_field(s,f)
                self.assertTrue(minor.irreducible(modulus))
                self.assertEqual(minor.power(root,s,modulus),1)
                powers = [minor.power(root,i,modulus) for i in range(f.bit_length())]
                self.assertEqual(minor.evaluate(f,powers),0)
