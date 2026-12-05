from itertools import product
from unittest import TestCase
from unittest.mock import patch

from experiments.cnf_cubic_balanced_repetitions import carry_candidates, carry_equation
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import LOWER, MARK, UPPER, fine_matrix, trace_rows
from experiments.cnf_cubic_marked_decoder import zero_slice
from experiments.cnf_cubic_pair_mark_decoder import (
    _balanced_repetition_chart, _checked_band_counts, band_from_word, pair_letters,
    recover_pair_mark_quartic, recover_pair_mark_slice, reverse_complement,
)
from experiments.cnf_cubic_quartic_inverse import band_parameters
from experiments.measure_cnf_cubic_balanced_repetitions import certify_width, exhaustive, separators
from experiments.measure_cnf_cubic_fivecopy_separators import scalar
from experiments.measure_cnf_cubic_pair_interleavings import interleave


class BalancedRepetitionTests(TestCase):
    def test_integer_transfer_including_unobserved_parent_quartics(self):
        work = Work(None)
        for m in range(2, 7):
            D = 4**m
            for parent in product(range(2), repeat=m-1):
                F = fine_matrix(parent, work)
                f, g = F[1]
                _, skew, crossings = _checked_band_counts(band_from_word(parent, 1, work), work)
                t1, s = band_parameters(skew, crossings, work)
                t2, p2, q2 = (trace_rows(b, F, work)[2] for b in (MARK, UPPER, LOWER))
                for copies in (3, 5, 7, 9):
                    for sep in separators(copies):
                        offset, slope, phi = carry_equation(D, t1, s, sep, work)
                        measured = scalar(interleave(parent, sep), work)
                        self.assertEqual(2*measured, offset+slope*(f*g//(D-1))+
                                         2*phi*(t2+(copies//2)*(p2+q2)))
                        self.assertEqual(slope, carry_equation(D, 1, 0, sep, work)[1])

    def test_all_seven_copy_period_certificates_and_outside_competitors(self):
        self.assertEqual(certify_width(7)['separators'], 8)
        self.assertEqual(exhaustive(7, 5, 14)['arbitrary_labeled_children'], 8192)

    def test_mixed_depth_modular_alias_and_full_slice(self):
        work = Work(None)
        root = tuple(map(int, '01001110000'))
        for copies in (7, 9, 21):
            sep = next(separators(copies))
            w = interleave(root, sep)
            band = band_from_word(w, -1, work)
            J = scalar(w, work)
            self.assertEqual(recover_pair_mark_quartic(band, J, work).representatives,
                             (min(w, reverse_complement(w)),))
            phi = (4**(12*copies)-1)//(4**12-1)
            self.assertIsNone(recover_pair_mark_quartic(band, J+phi, work))
        w = interleave(interleave(root, (1, 0)), next(separators(7)))
        band = band_from_word(w, 1, work)
        self.assertIsNotNone(_balanced_repetition_chart(_checked_band_counts(band, work), work))
        self.assertEqual(recover_pair_mark_quartic(band, scalar(w, work), work).representatives,
                         (min(w, reverse_complement(w)),))
        small = interleave((1,), next(separators(7)))
        table = zero_slice(pair_letters(small), -1, work)
        self.assertEqual(recover_pair_mark_slice(table, work).representatives,
                         (min(small, reverse_complement(small)),))
        table[0, 0] += 1
        self.assertIsNone(recover_pair_mark_slice(table, work))

    def test_exact_fallback_if_the_carry_test_leaves_too_many_candidates(self):
        work = Work(None)
        p = tuple(map(int, '01111011100'))
        w = interleave(p, next(separators(7)))
        band = band_from_word(w, -1, work)
        value = scalar(w, work)

        def all_carries(skew, crossings, lifted, sep, budget):
            _, s, y = carry_candidates(skew, crossings, lifted, sep, budget)
            return range(4**len(skew)//16), s, y

        with patch('experiments.cnf_cubic_pair_mark_decoder.carry_candidates', all_carries):
            self.assertEqual(recover_pair_mark_quartic(band, value, work).representatives,
                             (min(w, reverse_complement(w)),))
            self.assertIsNone(recover_pair_mark_quartic(band, value+1, work))
