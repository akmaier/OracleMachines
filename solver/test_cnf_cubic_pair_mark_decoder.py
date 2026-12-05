from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work, _LimitReached
from experiments.cnf_cubic_marked_decoder import SeedProbe, zero_slice
from experiments.cnf_cubic_pair_mark_decoder import (
    decode_pair_continuation, pair_letters, recover_ordered_pair_mark_slice, recover_pair_mark_band,
    recover_pair_mark_slice, reverse_complement, six_multiple_words,
)
from experiments.measure_cnf_cubic_pair_mark_decoder import band_from_word, layered_word, physical_band, three_traces
from experiments.measure_cnf_cubic_pair_fibers import low_frequency_orders, seed_fiber


class PairMarkDecoderTests(TestCase):
    def test_exact_four_switch_family_in_linear_budget(self):
        for m in (2, 3, 10, 64, 210):
            for flip in (0, 1):
                words = [tuple(bit ^ flip for bit in w) for w in six_multiple_words(m)]
                expected = tuple(sorted(min(w, reverse_complement(w)) for w in words))
                for sign in (-1, 1):
                    band = band_from_word(words[0], sign, Work(None))
                    self.assertEqual(band, band_from_word(words[1], sign, Work(None)))
                    result = recover_pair_mark_band(band, Work(65*(6*m)))
                    self.assertEqual((result.sign, result.representatives), (sign, expected))

    def test_seed_fiber_filters_match_an_independent_diagonal_census(self):
        self.assertEqual(low_frequency_orders(11*13, 4), [143])
        self.assertEqual(low_frequency_orders(3**5, 4), [27, 81, 243])
        for n in range(2, 9):
            groups = {}
            for word in product((0, 1), repeat=n-1):
                group = groups.setdefault(band_from_word(word, 1, Work(None)), set())
                group.add(min(word, reverse_complement(word)))
            for words in groups.values():
                seed = min(words)
                result = seed_fiber(seed)
                self.assertEqual(len(words), result['diagonal_orbits'])
                self.assertEqual(result['complete_orbits'], [''.join(map(str, seed))])
        layered = seed_fiber(layered_word((1, -1)))
        self.assertEqual((layered['diagonal_orbits'], len(layered['complete_orbits'])), (2, 1))
        six = seed_fiber(six_multiple_words(2)[0])
        self.assertEqual((six['diagonal_orbits'], len(six['complete_orbits'])), (2, 2))

    def test_continuation_recovers_order_and_rejects_nonwords(self):
        for size in range(9):
            for word in product((0, 1), repeat=size):
                plus, minus, _ = three_traces(word)
                continued = three_traces(word+(0,))[0]
                self.assertEqual(decode_pair_continuation(size, plus, minus, continued, Work(None)), word)
                self.assertIsNone(decode_pair_continuation(size, plus, minus, continued+1, Work(None)))
        for pad in ((), (3,), (False,)):
            self.assertIsNone(decode_pair_continuation(0, 14, 6, 44, Work(None), continuation=pad))
        for pad in ((1,), (1,)*7, (0, 1, 0), (1, 1, 0, 1)):
            for word in product((0, 1), repeat=5):
                plus, minus, _ = three_traces(word)
                extended = three_traces(word+pad)[0]
                self.assertEqual(decode_pair_continuation(5, plus, minus, extended, Work(None), continuation=pad), word)
        # A nonnegative matrix with determinant four that is neither one-letter generator.
        self.assertIsNone(decode_pair_continuation(1, 32, 20, 152, Work(None)))
        self.assertIsNone(decode_pair_continuation(10**12, 14, 6, 24, Work(None)))

    def test_one_extra_observation_separates_all_four_ordered_suffixes(self):
        words = [tuple(map(int, bits)) for bits in ('01001110000', '01111011100')]
        words += [reverse_complement(w) for w in words]
        for sign in (-1, 1):
            base = zero_slice(pair_letters(words[0]), sign, Work(None))
            for word in words:
                extended = zero_slice(pair_letters(word+(0,)), sign, Work(None))
                observed = SeedProbe(18, 2, 5).slice(extended, 26, sign, 5**27, Work(None))
                meter = Work(None)
                answer = recover_ordered_pair_mark_slice(base, observed, meter)
                self.assertEqual((answer.sign, answer.suffix), (sign, word))
                with self.assertRaises(_LimitReached):
                    recover_ordered_pair_mark_slice(base, observed, Work(meter.steps-1))
            damaged = dict(base)
            damaged[0, 0] += 1
            self.assertIsNone(recover_ordered_pair_mark_slice(damaged, observed, Work(None)))
            self.assertIsNone(recover_ordered_pair_mark_slice(base, observed+1, Work(None)))

    def test_exact_orbits_from_both_physical_seams(self):
        for n in (3, 5, 7):
            groups = {}
            for word in product((0, 1), repeat=n-1):
                for sign in (-1, 1):
                    table = zero_slice(pair_letters(word), sign, Work(None))
                    band = physical_band(table, n)
                    self.assertEqual(band, band_from_word(word, sign, Work(None)))
                    groups.setdefault(band, set()).add(word)
            for band, words in groups.items():
                answer = recover_pair_mark_band(band, Work(None))
                self.assertEqual(answer.representatives, (min(words),))
                self.assertEqual(words, {min(words), reverse_complement(min(words))})

    def test_partial_signs_give_real_band_collisions(self):
        words = [layered_word(s) for s in product((-1, 1), repeat=2)]
        representatives = {min(w, reverse_complement(w)) for w in words}
        self.assertEqual(len(representatives), 2)
        for word in representatives:
            table = zero_slice(pair_letters(word), -1, Work(None))
            band = recover_pair_mark_band(physical_band(table, 25), Work(None))
            self.assertEqual((band.sign, set(band.representatives)), (-1, representatives))
            self.assertEqual(recover_pair_mark_slice(table, Work(None)).representatives, (word,))

    def test_full_collision_outside_reverse_complementation(self):
        words = tuple(tuple(map(int, bits)) for bits in ('01001110000', '01111011100'))
        self.assertNotEqual(words[0], reverse_complement(words[1]))
        for sign in (-1, 1):
            a, b = (zero_slice(pair_letters(w), sign, Work(None)) for w in words)
            self.assertEqual(a, b)
            self.assertEqual(recover_pair_mark_slice(a, Work(None)).representatives, words)
            for w in words:
                clean = three_traces(w)[2]
                answer = recover_pair_mark_slice(a, Work(None), suffix_trace=clean)
                self.assertEqual(answer.representatives, (w,))
            self.assertIsNone(recover_pair_mark_slice(a, Work(None), suffix_trace=0))

    def test_untrusted_tables_and_exact_budget(self):
        word = (0, 1, 0, 1, 1, 1, 1, 1)
        table = zero_slice(pair_letters(word), 1, Work(None))
        work = Work(None)
        answer = recover_pair_mark_slice(table, work)
        self.assertEqual(answer.representatives, (min(word, reverse_complement(word)),))
        self.assertEqual(answer, recover_pair_mark_slice(table, Work(work.steps)))
        with self.assertRaises(_LimitReached):
            recover_pair_mark_slice(table, Work(work.steps-1))
        damaged = dict(table)
        damaged[0, 0] += 1
        self.assertIsNone(recover_pair_mark_slice(damaged, Work(None)))
        bad = list(physical_band(table, 9))
        bad[0] += 4
        bad[-1] -= 4
        self.assertIsNone(recover_pair_mark_band(bad, Work(None)))
        five_copies = (0,)*29
        answer = recover_pair_mark_band(band_from_word(five_copies, 1, Work(None)), Work(4096))
        self.assertEqual(answer.representatives, (five_copies,))
        with self.assertRaises(_LimitReached):
            recover_pair_mark_band(band_from_word((0,)*31, 1, Work(None)), Work(4096))
        self.assertIsNone(recover_pair_mark_slice({(10**12, 0): 1}, Work(None)))
