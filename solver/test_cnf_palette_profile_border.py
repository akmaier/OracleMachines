"""Cross-check shortened cyclic systems, lifted witnesses and the single residual profile."""
from math import comb
from random import Random
from unittest import TestCase

from experiments import cnf_palette_cubic_profiles as cubic
from experiments import cnf_palette_cyclic_profiles as cyclic
from experiments import measure_cnf_palette_profile_border as panel
from experiments.cnf_palette_profile_border import BorderedChart


class ProfileBorderTests(TestCase):
    def test_support_optimum_and_hidden_recognition(self):
        for hidden in (False, True):
            audit = panel.physical(22, panel.EXAMPLE, hidden)
            self.assertEqual((audit['rank'], audit['prefix_codimension'], audit['projected_rank']),
                             (1794, 352, 352))
        increments = [sum(p for a, b, p, hit in cubic.orbit_partition(22, [d]) if hit)-418
                      for d in range(2, 21)]
        self.assertEqual(max(increments), 352)
        self.assertEqual(418+396+374+352, comb(22, 3))

    def test_border_can_leave_a_proper_quotient(self):
        row = panel.physical(22, ((2, 6), (9, 14), (3, 10, 16)), hidden=True)
        self.assertEqual((row['projected_rank'], row['codimension']), (264, 88))
        self.assertGreater(row['excluded_syndrome'], 0)

    def test_short_orbits_and_weighted_boundary(self):
        rng = Random(99500)
        for s in (9, 12, 15, 16):
            _, mul = panel.prior.first_field(s)
            bases = cubic.frobenius_basis(s, mul)
            shapes = ((2, 3), (4, 5, 6))
            specs = [[(j, rng.randrange(1, 1 << s)) for j in support] for support in shapes]
            maps = panel.sparse.make_maps(specs, bases, mul)
            chart = cubic.prepare_chart(maps, s, mul)
            self.assertIsInstance(chart.core, BorderedChart)
            other = cubic.CubicChart(maps, s, mul)
            self.assertEqual(chart.rank, other.rank)
            probes = panel.prior.monomials(s)
            bad = other.excluded_monomial()
            for terms in ([7, 7, 3], [7, 13], rng.sample(probes, 8), [bad] if bad else [0]):
                result = chart.solve(terms)
                self.assertEqual(result is None, bool(chart.syndrome(terms)))
                self.assertEqual(result is None, other.solve(terms) is None)
                if result:
                    panel.prior.verify(s, maps, [t for t in set(terms) if terms.count(t)%2], result, probes, mul)

    def test_projective_recognition_with_overlapping_supports(self):
        # Eliminating the first two coordinates densifies this echelon basis.
        s = 12
        _, mul = panel.prior.first_field(s)
        supports = [(2, 5), (3, 7), (2, 3, 8, 9)]
        rows = list(panel.unit_maps(s, supports, mul))
        rows[0] = tuple(a ^ mul(13, b) for a, b in zip(rows[0], rows[2]))
        rows[1] = tuple(a ^ mul(9, b) for a, b in zip(rows[1], rows[2]))
        chart = cubic.prepare_chart(rows, s, mul)
        self.assertIsInstance(chart.core, BorderedChart)
        self.assertEqual(len(chart.core.spec), 4)
        self.assertEqual(chart.rank, cubic.CubicChart(rows, s, mul).rank)
        terms = [0, 3, 13, 13]
        fit = chart.solve(terms)
        self.assertIsNotNone(fit)
        panel.prior.verify(s, rows, [0, 3], fit, panel.prior.monomials(s), mul)

    def test_cyclic_decision_agrees_with_physical_elimination(self):
        for s in range(4, 23):
            _, mul = panel.prior.first_field(s)
            for i in range(6):
                supports = cyclic.generated_supports(s, i)
                audit = cyclic.cyclic_certificate(s, supports)
                chart = cubic.CubicChart(panel.unit_maps(s, supports, mul), s, mul)
                self.assertEqual(audit['full'], chart.codimension == 0, (s, i))
                self.assertLessEqual(audit['missing_lower_bound'], chart.codimension)
                if s % 2:
                    self.assertEqual(audit['missing_lower_bound'], chart.codimension)
        result = cyclic.cyclic_certificate(9, [(3, 4, 6, 7)])
        self.assertEqual([f['missing'] for f in result['factors']], [0, 1, 0])
        repeated = cyclic.cyclic_certificate(8, [])
        self.assertGreater(comb(8, 3)-8*5, repeated['missing_lower_bound'])

    def test_factorization_and_field_inverse(self):
        for s in range(1, 97):
            factors = cyclic.rotation_factors(s)
            product = 1
            for f in factors:
                value = 0
                for j in range(f.bit_length()):
                    if f & (1 << j):
                        value ^= product << j
                product = value
                for a in range(1, min(32, 1 << (f.bit_length()-1))):
                    b = cyclic.inverse(a, f)
                    ab = 0
                    for j in range(a.bit_length()):
                        if a & (1 << j):
                            ab ^= b << j
                    self.assertEqual(cyclic.remainder(ab, f), 1)
            self.assertEqual(product, 1 | (1 << (s//(s & -s))))

    def test_primary_right_inverses_and_nonuniversal_case(self):
        for s in (4, 8, 9, 12, 15, 16, 22, 32):
            result = panel.cyclic_witness(s)
            self.assertLessEqual(result['steps'], s & -s)
        _, raw = panel.prior.first_field(8)
        with self.assertRaises(ValueError):
            cyclic.CyclicChart(8, [], raw)
        forward, back = panel.prior.recoding(8, 99401)
        def law(a, b):
            return forward(raw(back(a), back(b)))
        chart = cyclic.CyclicChart(8, [(0, *cyclic.generated_supports(8)[0], 7)], law)
        target = [0, 7, 21, 33]
        fit = chart.solve(target)
        panel.prior.verify(8, chart.profiles, target, fit, range(256), law)

    def test_supplied_dense_binary_maps_find_the_cyclic_decoder(self):
        s = 22
        _, mul = panel.prior.first_field(s)
        shapes = cyclic.lower_bound_library(s)
        chart = cubic.prepare_chart(panel.unit_maps(s, shapes, mul), s, mul)
        self.assertIsInstance(chart, cyclic.CyclicChart)
        fit = chart.solve([0, 7, 13])
        panel.prior.verify(s, chart.profiles, [0, 7, 13], fit, panel.prior.monomials(s), mul)
        failed = cubic.prepare_chart(panel.unit_maps(s, cyclic.generated_supports(s), mul), s, mul)
        self.assertIsInstance(failed, cubic.CubicChart)
        self.assertGreater(failed.codimension, 0)

    def test_bounded_generation_can_decline_before_a_later_success(self):
        self.assertIsNone(cyclic.lower_bound_library(22, trials=10))
        self.assertEqual(cyclic.lower_bound_library(22, trials=11), cyclic.generated_supports(22, 10))
        with self.assertRaises(ValueError):
            cyclic.cyclic_certificate(8, [(2,), (3, 3)])
