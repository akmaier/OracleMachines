from itertools import combinations, product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_quartic import recover_orientations
from experiments.cnf_cubic_marked_decoder import zero_slice
from experiments.cnf_cubic_pair_mark_decoder import (
    pair_letters, recover_pair_mark_band, recover_pair_mark_cycle, recover_pair_mark_quartic,
    recover_pair_mark_slice, reverse_complement,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import quartic_at_two
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.measure_cnf_cubic_pair_mark_decoder import band_from_word


def extend(word, signs):
    for sign in signs:
        bit = int(sign < 0)
        word = interleave(word, (bit, 1-bit, 1-bit, bit))
    return word


class FivefoldQuarticTests(TestCase):
    def test_leading_difference_bit_survives_all_later_choices(self):
        for size in range(5):
            for root in product((0, 1), repeat=size):
                readings = {}
                for signs in product((1, -1), repeat=3):
                    if signs[0] == -1 and root == reverse_complement(root):
                        continue
                    word = extend(root, signs)
                    value = quartic_at_two(marked_runs(word), Work(None))
                    self.assertEqual(recover_orientations(root, 3, value, Work(None)), signs)
                    readings[signs] = value
                    self.assertIsNone(recover_orientations(root, 3, value+1, Work(None)))
                for a, b in combinations(readings, 2):
                    j = next(i for i in range(3) if a[i] != b[i])
                    fine = extend(root, a[:j])
                    t = next(i for i, bit in enumerate(fine) if bit == fine[-1-i])
                    delta = abs(readings[a]-readings[b])
                    self.assertEqual((delta & -delta).bit_length()-1, 2*len(fine)+1+2*t)

    def test_no_root_or_path_supplied(self):
        for root, depth in (((0, 1), 2), ((0, 0), 2), ((0, 1, 1, 0), 2),
                            (tuple(map(int, '01001110000')), 1), ((1, 0, 0, 1, 0), 0)):
            word = extend(root, (-1,)*depth)
            for sign in (1, -1):
                band = band_from_word(word, sign, Work(None))
                explicit = recover_pair_mark_band(band, Work(None))
                targets = {}
                for candidate in explicit.representatives:
                    value = quartic_at_two(marked_runs(candidate), Work(None))
                    targets.setdefault(value, []).append(candidate)
                for value, expected in targets.items():
                    answer = recover_pair_mark_quartic(band, value, Work(None))
                    self.assertEqual((answer.sign, answer.representatives), (sign, tuple(expected)))
                self.assertIsNone(recover_pair_mark_quartic(band, max(targets)+1, Work(None)))
                self.assertIsNone(recover_pair_mark_quartic(band[:-1]+(None,), value, Work(None)))
        word = extend((0, 0), (-1,))
        table = zero_slice(pair_letters(word), -1, Work(None))
        answer = recover_pair_mark_slice(table, Work(None))
        self.assertEqual(answer.representatives, (min(word, reverse_complement(word)),))


    def test_signed_cycle_layout_and_ambiguous_root_fallback(self):
        for root, signs in (((0, 0), (1, -1)), ((0, 1, 0, 0, 1, 1), (-1, 1)),
                            (tuple(map(int, '01001110000')), (1,)), ((0, 1, 0, 1), ())):
            word = extend(root, signs)
            for seam in (1, -1):
                phase = int(seam < 0)
                cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(word)
                              for j, bit in enumerate((0, phase, 1, 1-phase)))
                measured = recover_pair_mark_quartic(band_from_word(word, seam, Work(None)),
                                                     quartic_at_two(marked_runs(word), Work(None)), Work(None))
                for cut in (1, 4, len(cycle)//2):
                    observed = tuple(v ^ 3 for v in reversed(cycle[cut:]+cycle[:cut]))
                    self.assertEqual(recover_pair_mark_cycle(observed, Work(None)), measured)

    def test_depth_congruence_keeps_exactly_the_compatible_depths(self):
        from experiments.verify_cnf_cubic_fivefold_quartic import possible_depths
        for width in range(1, 8):
            modulus = 1 << width
            for a in range(min(25, modulus)):
                for b in range(min(25, modulus)):
                    condition = possible_depths((a, b, 7), (0, 0, 7), width)
                    for d in range(modulus):
                        h = (pow(5, d, 2*modulus)-1)//2
                        self.assertEqual((a+b*h) % modulus == 0,
                                         condition is not None and d % (1 << condition[0]) == condition[1])
