from itertools import product
from math import comb
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_moment import (
    expand_orientations, is_layered_band, layered_moment, marked_moment,
    moment_from_slice, moment_orientations,
)
from experiments.cnf_cubic_marked_decoder import zero_slice
from experiments.cnf_cubic_pair_mark_decoder import (
    pair_letters, recover_pair_mark_cycle, recover_pair_mark_moment,
    recover_pair_mark_slice, reverse_complement,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import RunTraceRows, moment_from_cycle, quartic_at_two
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.measure_cnf_cubic_pair_mark_decoder import band_from_word, layered_word
from experiments.measure_cnf_cubic_pair_trace_rows import inventory_of


class FivefoldMomentTests(TestCase):
    def test_expansion_and_orbit_inverse(self):
        for depth in range(1, 7):
            observed = set()
            for rest in product((1, -1), repeat=depth-1):
                signs = (1,) + rest
                value = layered_moment(signs, Work(None))
                self.assertEqual(value, layered_moment(tuple(-s for s in signs), Work(None)))
                self.assertEqual(moment_orientations(depth, value, Work(None)), signs)
                observed.add(value)
                if depth <= 3:
                    word = layered_word(signs)
                    self.assertEqual(expand_orientations(signs, Work(None)), word)
                    self.assertEqual(marked_moment(word, Work(None)), value)
                    for seam in (-1, 1):
                        band = band_from_word(word, seam, Work(None))
                        answer = recover_pair_mark_moment(band, value, Work(None))
                        self.assertEqual((answer.sign, answer.representatives), (seam, (word,)))
                    self.assertIsNone(is_layered_band(band[:-1]+(band[-1]+4,), len(word)+1, depth, Work(None)))
                self.assertIsNone(moment_orientations(depth, value+1, Work(None)))
            self.assertEqual(len(observed), 2**(depth-1))
        self.assertIsNone(moment_orientations(2, None, Work(None)))
        self.assertIsNone(moment_orientations(2, 1 << 1000, Work(None)))

    def test_centered_coefficient_and_fallback_for_every_small_word(self):
        for size in range(2, 9):
            groups = {}
            for word in product((0, 1), repeat=size-1):
                runs = marked_runs(word)
                order = min(2, len(runs)//2)
                chart = RunTraceRows.for_inventory(inventory_of(runs), order)
                row = chart.unpack(chart.trace(runs))[-1] if order == 2 else {}
                exact = sum(c*comb(k, 8) for k, c in row.items())
                self.assertEqual(marked_moment(word, Work(None)), exact)
                band = band_from_word(word, 1, Work(None))
                groups.setdefault((band, exact), set()).add(min(word, reverse_complement(word)))
            for (band, value), expected in groups.items():
                answer = recover_pair_mark_moment(band, value, Work(None))
                self.assertEqual(set(answer.representatives), expected)

    def test_centered_counterexample_retains_both_compatible_orbits(self):
        fine = tuple(j.bit_count() % 2 for j in range(16))
        words = [interleave(fine, coarse) for coarse in ((0, 1, 1, 0), (1, 0, 0, 1))]
        band = band_from_word(words[0], -1, Work(None))
        self.assertEqual(band, band_from_word(words[1], -1, Work(None)))
        values = [marked_moment(w, Work(None)) for w in words]
        self.assertEqual(values[0], values[1])
        answer = recover_pair_mark_moment(band, values[0], Work(None))
        self.assertEqual(set(answer.representatives), {min(w, reverse_complement(w)) for w in words})
        fourth = [quartic_at_two(marked_runs(w), Work(None)) for w in words]
        self.assertNotEqual(fourth[0], fourth[1])

    def test_cycle_recognizer_withholds_cut_names_and_falls_back_on_other_bands(self):
        for word in list(product((0, 1), repeat=4)) + [layered_word((1, -1))]:
            for seam in (-1, 1):
                work = Work(None)
                phase = int(seam < 0)
                cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(word)
                              for j, bit in enumerate((0, phase, 1, 1-phase)))
                expected = recover_pair_mark_moment(band_from_word(word, seam, work),
                                                    marked_moment(word, work), work)
                for cut in (0, 1, 4, len(cycle)-3):
                    permuted = cycle[cut:]+cycle[:cut]
                    for observed in (permuted, tuple(v ^ 3 for v in reversed(permuted))):
                        self.assertEqual(recover_pair_mark_cycle(observed, work, centered=True), expected)

    def test_physical_slice_and_rotated_cycle_for_both_seams(self):
        for word in ((1,), (1, 0, 1), layered_word((1,)), layered_word((1, -1))):
            for seam in (1, -1):
                work = Work(None)
                n = len(word)+1
                value = marked_moment(word, work)
                physical = zero_slice(pair_letters(word), seam, work)
                self.assertEqual(moment_from_slice(physical, n, seam, work), value)
                phase = int(seam < 0)
                cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(word)
                              for j, bit in enumerate((0, phase, 1, 1-phase)))
                cycle = tuple(reversed(cycle[3:]+cycle[:3]))
                self.assertEqual(moment_from_cycle(cycle, seam, work), value)
                expected = recover_pair_mark_moment(band_from_word(word, seam, work), value, work)
                self.assertEqual(recover_pair_mark_cycle(cycle, work, centered=True), expected)
                self.assertEqual(recover_pair_mark_slice(physical, work), expected)
                altered = dict(physical)
                altered[0, 0] += 1
                self.assertIsNone(recover_pair_mark_slice(altered, work))
