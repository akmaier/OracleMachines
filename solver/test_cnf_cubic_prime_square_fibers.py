from itertools import product
from unittest import TestCase
from unittest.mock import patch

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import word_runs
from experiments.cnf_cubic_odd_inflation import inflate
from experiments.cnf_cubic_pair_mark_decoder import (
    _lifted_cycle_orbits, _prime_square_band_mate, _prime_square_cycle_orbits, band_from_word,
    pair_letters, recover_pair_mark_band, recover_pair_mark_cycle, reverse_complement,
)
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.cnf_cubic_pair_trace_rows import band_from_cycle, quartic_bit_from_cycle, quartic_from_cycle
from experiments.measure_cnf_cubic_prime_square_fibers import (
    ambiguous_band_count, ambiguous_pairs, check_seam_residues, example_word, marked_inflation_roots,
    sparse_residual_word,
)


class PrimeSquareFiberTests(TestCase):
    def test_two_orbits_and_the_boundary_of_the_residue_test(self):
        work = Work(None)
        for word in product((0, 1), repeat=8):
            self.assertIsNone(_prime_square_band_mate(word, 3, work))
        pairs = set(ambiguous_pairs(5))
        self.assertEqual(len(pairs), ambiguous_band_count(5))
        self.assertEqual(len(pairs), 1386)
        for first, second in pairs:
            self.assertEqual(_prime_square_band_mate(first, 5, work), second)
            self.assertEqual(_prime_square_band_mate(reverse_complement(second), 5, work), first)
        for p in (5, 7, 11):
            w = example_word(p, 103)
            for word, count in ((w, 2), ((1-w[0],)+w[1:], 1)):
                expected = recover_pair_mark_band(band_from_word(word, -1, work), work)
                mate = _prime_square_band_mate(word, p, work)
                reps = {min(word, reverse_complement(word))}
                if mate is not None:
                    reps.add(mate)
                self.assertEqual(len(reps), count)
                self.assertEqual(set(expected.representatives), reps)
        self.assertIsNone(_prime_square_cycle_orbits(1, (0,)*80, work))

    def test_nested_physical_cycle_and_quartic_tie_handling(self):
        work = Work(None)
        p = 7
        root = example_word(p, 913)
        mate = _prime_square_band_mate(root, p, work)
        word = min(root, reverse_complement(root))
        for r in (1, 3, 9):
            child = inflate(word, r)
            sites = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(child)
                          for j, bit in enumerate((0, 1, 1, 0)))
            observed = recover_pair_mark_cycle(sites[3:]+sites[:3], work)
            self.assertEqual(observed.representatives, (child,))
            # Exercise the equal-measurement output even when the real example separates.
            with patch('experiments.cnf_cubic_pair_mark_decoder.quartic_at_two', return_value=19):
                result = _prime_square_cycle_orbits(-1, child, work)
                self.assertEqual(result.representatives, tuple(sorted((child, inflate(mate, r)))))
        self.assertEqual(inflate(inflate(word, 3), 3), inflate(word, 9))

    def test_inflated_quartic_polynomial_and_balanced_child_boundary(self):
        work = Work(None)
        first, second = next(ambiguous_pairs(5))
        runs = word_runs(first, work)
        self.assertEqual(marked_inflation_roots(25, runs, runs, work), (None, 0))
        ties, checked = marked_inflation_roots(25, runs, word_runs(second, work), work)
        self.assertEqual(ties, [])
        self.assertGreaterEqual(checked, 1)
        for r in (1, 3):
            word = interleave(inflate(first, r), (0, 0, 1, 0, 1, 1))
            word = min(word, reverse_complement(word))
            path = 'experiments.cnf_cubic_pair_mark_decoder.'
            with (patch(path+'_observed_cycle_word', return_value=(1, word)),
                  patch(path+'width_forces_unique_carry', return_value=False),
                  patch(path+'separator_period', side_effect=AssertionError('unexpected period fallback'))):
                self.assertEqual(_lifted_cycle_orbits((), len(word)+1, work).representatives, (word,))

    def test_equal_ended_seam_at_larger_prime_square_and_every_outer_width(self):
        work = Work(None)
        p = 7
        root = sparse_residual_word(p)
        for r in (1, 3, 5):
            check_seam_residues(root[:p-1], root[p-1::p], r, work)
            for other in (root, reverse_complement(root)):
                word = interleave(inflate(other, r), (0, 0, 1, 0, 1, 1))
                word = min(word, reverse_complement(word))
                path = 'experiments.cnf_cubic_pair_mark_decoder.'
                with (patch(path+'_observed_cycle_word', return_value=(1, word)),
                      patch(path+'width_forces_unique_carry', return_value=False),
                      patch(path+'separator_period', side_effect=AssertionError('unexpected period fallback'))):
                    self.assertEqual(_lifted_cycle_orbits((), len(word)+1, work).representatives, (word,))

    def test_physical_bit_queries_include_division_guard_bits(self):
        work = Work(None)
        for root in ((1, 0), sparse_residual_word(5)):
            sites = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(root)
                          for j, bit in enumerate((0, 1, 1, 0)))
            for cycle in (sites, tuple(v ^ 1 for v in sites)):
                sign = 1 if sum(band_from_cycle(cycle, work)) < 0 else -1
                value = quartic_from_cycle(cycle, sign, work)
                for bit in (0, 1, 2, 9, value.bit_length()-1, value.bit_length(), 10**8):
                    self.assertEqual(quartic_bit_from_cycle(cycle, sign, bit, work), (value >> bit) & 1)
                self.assertIsNone(quartic_bit_from_cycle(cycle, sign, -1, work))
