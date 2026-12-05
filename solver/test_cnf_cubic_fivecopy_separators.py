from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import LOWER, MARK, UPPER, fine_matrix, trace_rows
from experiments.cnf_cubic_marked_decoder import zero_slice
from experiments.cnf_cubic_pair_mark_decoder import (
    _checked_band_counts, _five_copy_chart, band_from_word, recover_pair_mark_band, recover_pair_mark_quartic,
    pair_letters, recover_pair_mark_repetition_band, recover_pair_mark_slice, reverse_complement,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import quartic_at_two
from experiments.cnf_cubic_quartic_inverse import CARRY_COFACTORS, band_parameters, symmetric_offset
from experiments.measure_cnf_cubic_pair_interleavings import interleave


class FiveCopySeparatorTests(TestCase):
    def test_exact_carry_formula_and_nonunit_moduli(self):
        for m in range(2, 8):
            D = 4**m
            phi = (D**5-1)//(D-1)
            for parent in product((0, 1), repeat=m-1):
                work = Work(None)
                F = fine_matrix(parent, work)
                f, g = F[1]
                band = band_from_word(parent, 1, work)
                _, skew, crossings = _checked_band_counts(band, work)
                t, s = band_parameters(skew, crossings, work)
                hidden = sum(k*trace_rows(prefix, F, work)[2] for prefix, k in ((MARK, 1), (UPPER, 2), (LOWER, 2)))
                h, y0 = divmod(f*g, D-1)
                for sep, cofactor in CARRY_COFACTORS.items():
                    word = interleave(parent, sep)
                    scalar = quartic_at_two(marked_runs(word), work)
                    grouped = sep[0] == sep[1]
                    a = 3 if grouped else -1
                    step = 9*(D+1)*(2*D*D+a*D+2)*(D-1)+(1-2*sep[0])*3*D*(D*D+2*D*grouped+1)
                    self.assertEqual(step*sum(v*D**i for i, v in enumerate(cofactor)) % phi, 186)
                    offset = symmetric_offset(D, t, s, y0, sep)
                    self.assertEqual(2*scalar, offset+2*step*h+2*phi*hidden)
                    full = band_from_word(word, -1, work)
                    self.assertEqual(recover_pair_mark_quartic(full, scalar, work).representatives,
                                     (min(word, reverse_complement(word)),))

    def test_complete_fibers_including_all_nontemplate_competitors(self):
        work = Work(None)
        for m in (1, 2, 3):
            observed = {}
            for parent in product((0, 1), repeat=m-1):
                for sep in product((0, 1), repeat=4):
                    w = interleave(parent, sep)
                    observed.setdefault(band_from_word(w, 1, work), set()).add(min(w, reverse_complement(w)))
            exhaustive = {band: set() for band in observed}
            for w in product((0, 1), repeat=5*m-1):
                band = band_from_word(w, 1, work)
                if band in exhaustive:
                    exhaustive[band].add(min(w, reverse_complement(w)))
            self.assertEqual(exhaustive, observed)
            for band, words in exhaustive.items():
                self.assertEqual(set(recover_pair_mark_band(band, work).representatives), words)
                for w in words:
                    scalar = quartic_at_two(marked_runs(w), work)
                    self.assertEqual(recover_pair_mark_quartic(band, scalar, work).representatives, (w,))

    def test_corrupted_scalar_recheck_and_nontemplate_fallback(self):
        work = Work(None)
        parent = tuple(map(int, '01001110000'))
        phi = (4**60-1)//(4**12-1)
        for sep in ((0, 1, 0, 1), (1, 1, 0, 0), (0, 0, 0, 1), (1, 1, 1, 1)):
            w = interleave(parent, sep)
            band = band_from_word(w, -1, work)
            value = quartic_at_two(marked_runs(w), work)
            self.assertIsNone(recover_pair_mark_quartic(band, value+phi, work))
            self.assertIsNone(recover_pair_mark_quartic(band, True, work))
        w = (0, 0, 1, 0, 0, 0, 0, 1, 1)
        band = band_from_word(w, 1, work)
        self.assertIsNone(_five_copy_chart(*_checked_band_counts(band, work), work))
        self.assertIn(min(w, reverse_complement(w)),
                      recover_pair_mark_quartic(band, quartic_at_two(marked_runs(w), work), work).representatives)


    def test_hidden_copy_count_and_full_slice_verification(self):
        work = Work(None)
        parent = tuple(map(int, '01111011100'))
        for q in (2, 3, 5, 6, 9, 16, 31):
            left = tuple(j % 2 for j in range((q-1)//2))
            sep = list(left+((0,) if q % 2 == 0 else ())+reverse_complement(left))
            if q % 2:
                sep[-1] = sep[0]
            for pattern in (sep, reverse_complement(sep)):
                w = interleave(parent, tuple(pattern))
                result = recover_pair_mark_repetition_band(band_from_word(w, 1, work), work)
                self.assertEqual(result.representatives, (min(w, reverse_complement(w)),))
        for pattern in ((1, 0, 0, 0), (1, 1, 0, 0)):
            w = interleave((0, 1), pattern)
            table = zero_slice(pair_letters(w), -1, work)
            answer = recover_pair_mark_slice(table, work)
            self.assertEqual(answer.representatives, (min(w, reverse_complement(w)),))
            table[0, 0] += 1
            self.assertIsNone(recover_pair_mark_slice(table, work))
