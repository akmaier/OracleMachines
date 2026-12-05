from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_moment import expand_orientations
from experiments.cnf_cubic_fivefold_quartic import LOWER, MARK, UPPER, child, child_blocks, fine_matrix, trace_rows
from experiments.cnf_cubic_pair_mark_decoder import (
    _checked_band_counts, band_from_word, recover_pair_mark_first_lift, recover_pair_mark_quartic, reverse_complement,
)
from experiments.cnf_cubic_quartic_inverse import band_parameters, lift_offset, upper_code


class QuarticInverseTests(TestCase):
    def test_exact_identity_for_every_small_positive_and_negative_lift(self):
        for m in range(2, 9):
            D = 4**m
            phi = sum(D**i for i in range(5))
            for word in product((0, 1), repeat=m-1):
                work = Work(None)
                F = fine_matrix(word, work)
                f, g = F[1]
                band = band_from_word(word, (-1)**sum(word), work)
                _, skew, crossings = _checked_band_counts(band, work)
                quadratic, s = band_parameters(skew, crossings, work)
                _, m1, m2 = trace_rows(MARK, F, work)
                self.assertEqual((quadratic, s), (m1, f+g))
                clean = sum(trace_rows(prefix, F, work)[2] for prefix in (UPPER, LOWER))
                offset = lift_offset(D, quadratic, s)
                A = -9*(D+1)*(2*D*D+D+2)
                K = 6*(D//4)*(2*(D+1)*s+D*D-3*D+5)
                for sign, code in ((1, f), (-1, g)):
                    lifted = child(F, child_blocks(F, work), sign, work)
                    value = trace_rows(MARK, lifted, work)[2]
                    self.assertEqual(value, phi*(m2+2*clean)+offset-A*f*g+K*code)
                    self.assertEqual(upper_code(m, m1, s, value, work), code)
                    child_word = expand_orientations((sign,), work, root=word)
                    expected = min(child_word, reverse_complement(child_word))
                    self.assertEqual(recover_pair_mark_first_lift(band, value, work).representatives, (expected,))

    def test_only_outer_observations_and_exact_validation(self):
        work = Work(None)
        parent = tuple(map(int, '1001111000011011010010'))
        current = expand_orientations((1, -1), work, root=parent)
        band = list(band_from_word(current, -1, work))
        _, _, value = trace_rows(MARK, fine_matrix(current, work), work)
        expected = min(current, reverse_complement(current))
        self.assertEqual(recover_pair_mark_quartic(band, value, work).representatives, (expected,))
        D = 4**((len(current)+1)//5)
        for mistake in (1, (D**5-1)//(D-1)):
            self.assertIsNone(recover_pair_mark_quartic(band, value+mistake, work))
        self.assertIsNone(recover_pair_mark_quartic(band[:-1]+[band[-1]-4], value, work))
        for bad in (None, True, -1, 1 << (20*len(current))):
            self.assertIsNone(recover_pair_mark_quartic(band, bad, work))
