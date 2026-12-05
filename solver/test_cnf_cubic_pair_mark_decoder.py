from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work, _LimitReached
from experiments.cnf_cubic_marked_decoder import zero_slice
from experiments.cnf_cubic_pair_mark_decoder import (
    pair_letters, recover_pair_mark_band, recover_pair_mark_slice, reverse_complement,
)
from experiments.measure_cnf_cubic_pair_mark_decoder import band_from_word, layered_word, physical_band, three_traces


class PairMarkDecoderTests(TestCase):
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
        with self.assertRaises(_LimitReached):
            recover_pair_mark_band(band_from_word((0,)*29, 1, Work(None)), Work(4096))
        self.assertIsNone(recover_pair_mark_slice({(10**12, 0): 1}, Work(None)))
