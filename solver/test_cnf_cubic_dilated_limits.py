from fractions import Fraction
from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_dilated_limits import (
    RunDensityRanges, clean_score, recognize_run_band, run_density_ranges, run_score_gap, sparse_transfer,
)
from experiments.cnf_cubic_fivefold_order import root_interval
from experiments.cnf_cubic_fivefold_quartic import fine_matrix
from experiments.cnf_cubic_pair_mark_decoder import band_from_word, reverse_complement
from experiments.measure_cnf_cubic_dilated_limits import bound_checks, precision_trial, roots
from experiments.verify_cnf_cubic_dilated_limits import certify, density_coefficients, precision_exponent, sparse_gaps


class DilatedLimitTests(TestCase):
    def test_exact_fiber_on_smallest_primitive_case(self):
        actual = []
        work = Work(None)
        for word in product((0, 1), repeat=13):
            if word <= reverse_complement(word):
                params = recognize_run_band(band_from_word(word, -1, work), work)
                if params is not None:
                    self.assertEqual(params, (3, 2))
                    actual.append(word)
        self.assertEqual(actual, sorted(roots(3, 2)))

    def test_withheld_parameters_and_declines(self):
        work = Work(None)
        for n, k in ((3, 2), (7, 5), (12, 4), (32, 7)):
            a, b = roots(n, k)
            for sign in (-1, 1):
                band = band_from_word(b, sign, work)
                self.assertEqual(band, band_from_word(a, sign, work))
                self.assertEqual(recognize_run_band(band, work), (n, k))
                self.assertIsNone(run_density_ranges(band[:-1]+(band[-1]+4,), work))
        for word in (roots(2, 4)[0], roots(8, 1)[0], (0,)*69, (1, 0, 1)):
            self.assertIsNone(run_density_ranges(band_from_word(word, 1, work), work))

    def test_exact_center_and_radius(self):
        self.assertEqual(len(bound_checks()), 8)
        work = Work(None)
        for n, k in ((3, 2), (6, 3), (7, 2), (25, 4)):
            words = roots(n, k)
            ranges = run_density_ranges(band_from_word(words[0], -1, work), work)
            charts = [root_interval(w, work) for w in words]
            d = charts[0].denominator
            for center, chart in zip(ranges.centers, charts):
                self.assertEqual(Fraction(center, ranges.denominator), Fraction(chart.separators, 2*d))
                self.assertLess(Fraction(20*chart.inverse_radius**4, 4**(chart.pairs-1)),
                                Fraction(ranges.radius, ranges.denominator))
            q = 4**k
            self.assertEqual(charts[1].separators-charts[0].separators, run_score_gap(n, q, q**n, q**(2*n+1)+1, work))

    def test_half_open_observations(self):
        ranges = RunDensityRanges(3, 2, (-4, 4), 1, 4)
        work = Work(None)
        self.assertEqual(ranges.candidates(-3, 1, work), (0,))
        self.assertEqual(ranges.candidates(3, 2, work), (1,))
        self.assertEqual(ranges.candidates(1, 2, work), ())
        self.assertEqual(ranges.candidates(2, 2, work), ())  # excluded right endpoint touches B
        self.assertEqual(ranges.candidates(5, 2, work), (1,))  # included left endpoint touches B
        with self.assertRaises(ValueError):
            ranges.candidates(1, -1, work)

    def test_dilation_and_interpolation(self):
        work = Work(None)
        for word in product((0, 1), repeat=5):
            gaps, tail = sparse_gaps(word)
            for k in (2, 3):
                expanded = tuple(word[j//k-1] if j % k == 0 else 0 for j in range(1, 6*k))
                self.assertEqual(clean_score(sparse_transfer(4**k, gaps, tail, work), work),
                                 clean_score(fine_matrix(expanded, work), work))
        h = 5
        samples = [(4*u)**10-3*(4*u)**8 for u in range(4, 4+2*h+1)]
        self.assertEqual(density_coefficients(samples, h, 3), [Fraction(1, 4), 0, Fraction(-3, 4), 0])

    def test_binary_cut_and_inconclusive_cases(self):
        self.assertEqual(precision_exponent([1, 0, -2], [1, 0, 3], 2), 0)
        self.assertEqual(precision_exponent([1, 2, -2], [1, 2, -1], 2), 2)
        self.assertEqual(precision_exponent([1, 2, 0, -3], [1, 2, 3, 0], 2), 1)
        self.assertIsNone(precision_exponent([1, 2, 0], [1, 2, 3], 2))
        word = tuple(map(int, '10110000011001101101'))
        self.assertIsNone(certify([word, word], Work(None)))

    def test_rounding_separates_a_close_four_root_band(self):
        words = ['10000000011011110100101', '11000000001010110100111',
                 '01001010000000111110110', '00001010010001111110100']
        certificate = certify([tuple(map(int, w)) for w in reversed(words)], Work(None))
        self.assertEqual(certificate['order'], words)
        self.assertEqual(certificate['adjacent_gap_exponents'], [3, 2, 2])
        self.assertEqual(certificate['adjacent_dyadic_exponents'], [2, 2, 2])
        result = precision_trial(words[0], 32)
        self.assertEqual(result['single_bins_at_64_bits'], 1)
        self.assertEqual(result['first_precision_separating_enclosures'], 133)
        self.assertTrue(result['same_bin_root_ranks_one_bit_below'])
