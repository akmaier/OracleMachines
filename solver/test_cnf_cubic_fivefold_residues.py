from itertools import product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments.measure_cnf_cubic_fivefold_residues import _previous_cycle_orbits
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import MARK, trace_rows
from experiments.cnf_cubic_fivefold_residues import (
    evaluate_polynomial, modular_children, modular_root, quartic_polynomials,
)
from experiments.cnf_cubic_pair_mark_decoder import (
    _four_switch_root_is_separated, pair_letters, recover_pair_mark_cycle, reverse_complement,
    six_multiple_words,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import quartic_at_two
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.measure_cnf_cubic_pair_mark_decoder import band_from_word
from experiments.verify_cnf_cubic_fivefold_residues import compatible_power, intersect, small_fibers


class FivefoldResidueTests(TestCase):
    def test_interpolated_observation_on_withheld_paths_and_roots(self):
        rng = Random(23752)
        work = Work(None)
        for prime, pairs in ((11, 12), (31, 7), (41, 18), (601, 30), (251, 15), (181, 18)):
            for _ in range(3):
                word = tuple(rng.randrange(2) for _ in range(pairs-1))
                polynomials = quartic_polynomials(word, prime, work)
                start = modular_root(word, prime, work)
                for first, matrix in enumerate(modular_children(start, prime, work)):
                    for depth in range(1, 84):
                        actual = trace_rows(MARK, matrix, work)[2] % prime
                        x = pow(5, depth-1, prime)
                        self.assertEqual(evaluate_polynomial(polynomials[first], x, prime, work), actual)
                        matrix = modular_children(matrix, prime, work)[rng.randrange(2)]
        self.assertIsNone(quartic_polynomials((0,)*4, 31, work))

    def test_four_switch_root_branches_and_budgeted_cycle(self):
        work = Work(None)
        for m in (2, 3, 4, 5):
            for root in six_multiple_words(m):
                self.assertTrue(_four_switch_root_is_separated(root, 1, work))
                critical = 1 << (10*m-3)
                self.assertTrue(_four_switch_root_is_separated(root, critical, work))
                self.assertTrue(_four_switch_root_is_separated(root[::-1], critical, work))
                for fine in (root, root[::-1]):
                    word = interleave(fine, (1, 0, 0, 1))
                    cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(word)
                                  for j, bit in enumerate((0, 1, 1, 0)))
                    actual = recover_pair_mark_cycle(cycle[3:]+cycle[:3], Work(50000))
                    self.assertEqual((actual.sign, actual.representatives),
                                     (-1, (min(word, reverse_complement(word)),)))

    def test_fixed_precision_merges_different_roots(self):
        work = Work(None)
        for m in (2, 6, 11, 21):
            a, b = six_multiple_words(m)
            words = (interleave(a, (0, 1, 1, 0)), interleave(b, (1, 0, 0, 1)))
            x, y = [quartic_at_two(marked_runs(word), work) for word in words]
            self.assertEqual((abs(x-y) & -abs(x-y)).bit_length()-1, 2*m+1)
            if m % 5 == 1:
                self.assertEqual(x % 31, y % 31)

    def test_composite_root_exact_fallback_agrees_with_literal_measurements(self):
        work = Work(None)
        roots = [tuple(map(int, s)) for s in ('00001011000', '01101111110')]
        possibilities = []
        for root, (a, b) in product(roots, product((0, 1), repeat=2)):
            fine = interleave(root, (a, 1-a, 1-a, a))
            word = interleave(fine, (b, 1-b, 1-b, b))
            possibilities.append((quartic_at_two(marked_runs(word), work), min(word, reverse_complement(word))))
        # Disable only the cheap root-residue rejection so the exact branch runs on every case.
        with (patch('experiments.cnf_cubic_pair_mark_decoder._lifted_cycle_orbits', _previous_cycle_orbits),
              patch('experiments.measure_cnf_cubic_fivefold_residues.residue', return_value=0)):
            for value, word in possibilities:
                cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(word)
                              for j, bit in enumerate((0, 1, 1, 0)))
                answer = recover_pair_mark_cycle(cycle[7:]+cycle[:7], work)
                self.assertEqual(answer.representatives, tuple(sorted(w for v, w in possibilities if v == value)))

    def test_large_field_filter_against_explicit_depth_residues(self):
        work = Work(None)
        for prime, order in ((11, 5), (31, 3), (41, 20)):
            for polynomial in ((0,), (1,), (-1, 0, 0, 0, 1), (2, 3, 7, 9, 10)):
                for d, t in product(range(8), range(1, 11)):
                    expected = any(evaluate_polynomial(polynomial, pow(5, (d-1+t*k) % order, prime),
                                                       prime, work) == 0 for k in range(order))
                    self.assertEqual(compatible_power(polynomial, prime, order, d, t, work), expected)

    def test_complete_skew_census_and_depth_intersection(self):
        work = Work(None)
        for pairs in (6, 10, 12):
            counts, fibers = small_fibers(pairs)
            bands = {}
            for word in product((0, 1), repeat=pairs-1):
                if word <= reverse_complement(word):
                    bands.setdefault(band_from_word(word, 1, work), []).append(word)
            self.assertEqual(counts['bands'], len(bands))
            self.assertEqual(fibers, sorted(tuple(words) for words in bands.values() if len(words) > 1))
        for p, q in ((2, 3), (6, 8), (12, 4)):
            found, period = intersect({0, 1}, p, {1, 2}, q)
            self.assertEqual(found, {d for d in range(period) if d % p in (0, 1) and d % q in (1, 2)})
