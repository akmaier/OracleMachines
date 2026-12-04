"""Sharp subfield limits, weighted obstructions and witness transport in physical coordinates."""
from math import comb
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_palette_binomial_profiles as sparse
from experiments import cnf_palette_cubic_profiles as cubic
from experiments import measure_cnf_palette_binomial_profiles as panel

prior = panel.prior


class BinomialProfileTests(TestCase):
    def test_subfield_rule_attains_the_counting_obstruction(self):
        for s in range(4, 97, 2):
            powers = sparse.subfield_pairs(s)
            self.assertEqual(len(powers), 1 if s == 6 else s//4-1)
            self.assertEqual(sparse.unit_profile_rank(s, powers)['codimension'], 0)
            n = s//2-2
            removed = sparse.unit_profile_rank(s, powers[:-1])['codimension']
            if s >= 8:
                self.assertGreaterEqual(removed, s*(comb(n, 2)-n*(len(powers)-1)))
                self.assertGreater(removed, 0)
        with self.assertRaises(ValueError):
            sparse.subfield_pairs(11)

    def test_large_subfield_count_includes_short_cyclic_orbits(self):
        for s, d in ((4, 4), (5, 5), (6, 3), (8, 4), (9, 3), (10, 5), (15, 5), (18, 3), (24, 6)):
            powers = [(j,) for j in range(d, s, d)]
            self.assertEqual(sparse.unit_profile_rank(s, powers)['codimension'], sparse.subfield_codimension(s, d))
        with self.assertRaises(ValueError):
            sparse.subfield_codimension(10, 3)

    def test_unknown_dense_basis_and_clean_perturbations(self):
        for s in (12, 16):
            row = panel.hidden(s)
            self.assertEqual(row['recovered'], s//4-1)
            self.assertNotEqual(row['physical_unit'], 1)
        _, mul = prior.first_field(12)
        bases = cubic.frobenius_basis(12, mul)
        row = panel.make_maps([[(2, 1), (3, 5), (4, 2)]], bases, mul)
        self.assertIsInstance(cubic.prepare_chart(row, 12, mul), cubic.CubicChart)

    def test_recovered_sparse_basis_preserves_rejection_and_duplicate_terms(self):
        s = 10
        _, mul = prior.first_field(s)
        bases = cubic.frobenius_basis(s, mul)
        rows = panel.make_maps([[(1, 3), (2, 1), (7, 155), (s-1, 9)], [(0, 7)]], bases, mul)
        chart = cubic.prepare_chart(rows, s, mul)
        self.assertIsInstance(chart, sparse.TransportedChart)
        old = cubic.CubicChart(rows, s, mul)
        bad = old.excluded_monomial()
        self.assertEqual(chart.codimension, 5)
        self.assertIsNone(chart.solve([bad]))
        self.assertNotEqual(chart.syndrome([bad]), 0)
        fit = chart.solve([bad, 0, bad])
        prior.verify(s, rows, [0], fit, range(1 << s), mul)
        with self.assertRaises(ValueError):
            chart.solve([15])

    def test_weight_changes_rank_with_identical_support(self):
        s = 10
        _, mul = prior.first_field(s)
        bases = cubic.frobenius_basis(s, mul)
        for c, deficit in ((1, 5), (155, 5), (2, 0)):
            maps = panel.make_maps([[(2, 1), (7, c)]], bases, mul)
            chart = cubic.prepare_chart(maps, s, mul)
            self.assertIsInstance(chart, sparse.BinomialChart)
            self.assertEqual(chart.codimension, deficit)
            self.assertEqual(chart.rank, prior.compact_cubic([], maps, s, mul)['rank'])
        self.assertEqual(panel.join_trial(10, 155)['independent_bits'], 5)

    def test_three_binomials_cannot_attain_the_unrestricted_width_22_minimum(self):
        census = panel.three_sparse_marks_at_22()
        self.assertEqual(census['triples'], 1125180)
        self.assertEqual(census['best_covered_shortage'], 1)
        self.assertEqual(census['example_codimension'], 44)

    def test_scaled_short_orbits_against_independent_binary_elimination(self):
        rng = Random(98600)
        for s in (6, 8, 9, 11, 12):
            _, mul = prior.first_field(s)
            bases = cubic.frobenius_basis(s, mul)
            probes = prior.monomials(s)
            for k in range(4):
                specs = [[(d, rng.randrange(1, 1 << s)) for d in rng.sample(range(s), 2)] for _ in range(k)]
                rows = panel.make_maps(specs, bases, mul)
                chart = sparse.BinomialChart.recognize(rows, s, mul)
                baseline = cubic.CubicChart(rows, s, mul)
                self.assertEqual(chart.rank, baseline.rank)
                for target in ([m for m in probes if rng.randrange(2)], [7, 7, 3], [7, 13]):
                    fit = chart.solve(target)
                    self.assertEqual(fit is None, baseline.solve(target) is None)
                    self.assertEqual(bool(chart.syndrome(target)), fit is None)
                    if fit:
                        terms = [v for v in set(target) if target.count(v) % 2]
                        prior.verify(s, rows, terms, fit, probes, mul)

    def test_even_fallback_and_previous_reciprocal_defects(self):
        s = 16
        _, mul = prior.first_field(s)
        with patch.object(cubic, 'reciprocal_profiles', return_value=[[0]*s]):
            chart, method = cubic.universal_chart(s, mul)
        self.assertEqual((method, len(chart.profiles), chart.codimension), (('subfield', 0), 3, 0))
        self.assertEqual(len(panel.prior_checks()), 3)
