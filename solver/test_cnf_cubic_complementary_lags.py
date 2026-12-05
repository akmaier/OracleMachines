from itertools import product
from math import gcd
from unittest import TestCase

from experiments.cnf_cubic_complementary_lags import (
    lag_chart, quadratic_pair, recover_sparse_density, recover_sparse_lag_quartics, recover_sparse_quartics, rounded_coefficients,
)
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import MARK, child, child_blocks, fine_matrix, trace_rows
from experiments.cnf_cubic_pair_mark_decoder import band_from_word, reverse_complement
from experiments.measure_cnf_cubic_dilated_limits import observation
from experiments.verify_cnf_cubic_complementary_lags import lag_digit, oriented_pairs, rotations

WITNESS = tuple(map(int, '1001111000011011010010'))


def fixture(word, k, sign):
    w = tuple(word[j//k-1] if j % k == 0 else 0 for j in range(1, (len(word)+1)*k))
    work = Work(None)
    band = band_from_word(w, -1, work)
    matrix = fine_matrix(w, work)
    lifted = child(matrix, child_blocks(matrix, work), sign, work)
    return w, band, [trace_rows(MARK, f, work) for f in (matrix, lifted)]


class ComplementaryLagTests(TestCase):
    def test_all_small_oriented_supports_and_both_lifts(self):
        for h in range(3, 8):
            for word in product((0, 1), repeat=h-1):
                if gcd(h, *(j for j, b in enumerate(word, 1) if b)) != 1:
                    continue
                for sign in (-1, 1):
                    _, band, (a, b) = fixture(word, 18, sign)
                    work = Work(None)
                    chart = lag_chart(band, work)
                    self.assertEqual(quadratic_pair(chart, work), (a[1], b[1]))
                    result = recover_sparse_quartics(band, a[2], b[2], work)
                    self.assertEqual((result.status, result.word, result.lift_signs), ('verified', word, (sign,)))
                    digits = rounded_coefficients(chart, a[2], b[2], h-2, work)
                    bits = sum(x << j for j, x in enumerate(word, 1))
                    rows = rotations(bits, h), rotations(bits | 1, h)
                    self.assertEqual(digits, [-9*(2*sum(word)+1)]+[lag_digit(rows, j) for j in range(1, h-1)])

    def test_witness_and_precision_controls(self):
        work = Work(None)
        digits = []
        for word in (WITNESS, reverse_complement(WITNESS)):
            w, band, (a, b) = fixture(word, 18, -1)
            chart = lag_chart(band, work)
            digits.append(rounded_coefficients(chart, a[2], b[2], 14, work))
            exact = recover_sparse_quartics(band, a[2], b[2], work)
            self.assertEqual(exact.word, word)
            bits = 36*exact.last_lag+12
            tick, _ = observation(w, 1, bits, work)
            self.assertEqual(recover_sparse_density(band, tick, bits, work).word, word)
            self.assertEqual(recover_sparse_density(band, tick//2, bits-1, work).status, 'precision below certificate')
            for bad_a, bad_b in ((a[2]+1, b[2]), (a[2], b[2]-1), (-1, b[2])):
                self.assertEqual(recover_sparse_quartics(band, bad_a, bad_b, work).status, 'incompatible')
        self.assertEqual(digits[0][:14], digits[1][:14])
        self.assertEqual(digits[1][14]-digits[0][14], 108)
        _, band, (a, b) = fixture(WITNESS, 2, 1)
        self.assertEqual(recover_sparse_lag_quartics(band, a[2], b[2], work).status, 'spacing below certificate')
        recovered = recover_sparse_quartics(band, a[2], b[2], work)
        self.assertEqual((recovered.word, recovered.lift_signs, recovered.spacing), (WITNESS, (1,), 2))
        self.assertEqual(recover_sparse_quartics(band, a[2]+1, b[2], work).status, 'incompatible')
        self.assertNotEqual(recover_sparse_quartics(band[:-1]+(band[-1]+4,), a[2], b[2], work).status, 'verified')

    def test_pair_inventory_against_all_words(self):
        for h in range(3, 11):
            groups = {}
            for word in product((0, 1), repeat=h-1):
                if gcd(h, *(j for j, b in enumerate(word, 1) if b)) != 1:
                    continue
                groups.setdefault((sum(word), band_from_word(word, 1, Work(None))), []).append(
                    sum(b << j for j, b in enumerate(word, 1)))
            expected = {(a, b) for words in groups.values() for a in words for b in words if a < b}
            found = list(oriented_pairs(h))
            self.assertEqual(set(found), expected)
            self.assertEqual(len(found), len(expected))
