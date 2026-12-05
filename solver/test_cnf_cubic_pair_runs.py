from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work, _LimitReached
from experiments.cnf_cubic_marked_decoder import zero_slice
from experiments.cnf_cubic_pair_mark_decoder import pair_letters, recover_pair_mark_band, reverse_complement, six_multiple_words
from experiments.cnf_cubic_pair_run_lengths import (
    inflate_suffix, marked_runs, primitive_suffix, separated_band_word, signed_interval_row, suffix_from_runs,
)
from experiments.cnf_cubic_pair_runs import (
    formal_from_pair_slice, interval_row_from_formal, recover_run_inventory,
    recover_run_profile, recover_signed_run_profile, run_candidates,
)
from experiments.cnf_cubic_tile_algebra import trace_polynomial
from experiments.measure_cnf_cubic_pair_mark_decoder import band_from_word


class PairRunTests(TestCase):
    def test_isolated_pair_edges_from_the_actual_diagonal(self):
        for runs in ((15, 14, 20, 17), (17, 14, 20, 15)):
            word = suffix_from_runs(runs)
            n = len(word)+1
            terms = trace_polynomial(pair_letters(word), Work(None))[0]
            self.assertEqual(interval_row_from_formal(terms, n, Work(None)), signed_interval_row(runs, Work(None)))
            for sign in (-1, 1):
                band = band_from_word(word, sign, Work(None))
                answer = separated_band_word(band, n, sign, Work(None))
                self.assertIn(answer, (word, reverse_complement(word)))
                self.assertEqual(recover_pair_mark_band(band, Work(100*n)).representatives,
                                 (min(word, reverse_complement(word)),))

    def test_inventory_and_candidate_orders_on_every_short_word(self):
        for n in range(1, 9):
            groups = {}
            for word in product((0, 1), repeat=n-1):
                terms = trace_polynomial(pair_letters(word), Work(None))[0]
                groups.setdefault(tuple(sorted(terms.items())), set()).add(min(word, reverse_complement(word)))
                inventory = recover_run_inventory(terms, n, Work(None))
                runs = marked_runs(word)
                self.assertEqual(interval_row_from_formal(terms, n, Work(None)), signed_interval_row(runs, Work(None)))
                self.assertEqual(suffix_from_runs(runs), word)
                self.assertEqual(sorted(runs), sorted(inventory.odd+inventory.even))
                self.assertEqual(len(list(run_candidates(inventory, Work(None)))), inventory.candidate_orbits)
            for terms, expected in groups.items():
                self.assertEqual(set(recover_run_profile(dict(terms), n, Work(None))), expected)

    def test_physical_inverse_and_tampered_coefficients(self):
        for word in [(1,), (0, 0, 0), (1, 1, 0, 1), *six_multiple_words(2)]:
            terms = trace_polynomial(pair_letters(word), Work(None))[0]
            for sign in (-1, 1):
                table = zero_slice(pair_letters(word), sign, Work(None))
                self.assertEqual(formal_from_pair_slice(table, Work(None)), (len(word)+1, sign, terms))
                result = recover_signed_run_profile(table, Work(None))
                self.assertIn(min(word, reverse_complement(word)), result.representatives)
                self.assertEqual(result.sign, sign)
                damaged = dict(table)
                damaged[0, 0] += 1
                self.assertIsNone(recover_signed_run_profile(damaged, Work(None)))
        self.assertIsNone(recover_run_inventory({(2, 0): 1}, 1, Work(None)))
        self.assertIsNone(recover_run_inventory({(0, 1): 2}, 2, Work(None)))
        with self.assertRaises(_LimitReached):
            recover_run_profile(terms, len(word)+1, Work(10))

    def test_maximal_odd_deflation_and_inflated_collisions(self):
        for size in range(7):
            for word in product((0, 1), repeat=size):
                old, primitive = primitive_suffix(word)
                for scale in (1, 3, 5):
                    inflated = inflate_suffix(word, scale)
                    self.assertEqual(primitive_suffix(inflated), (scale*old, primitive))
                    self.assertEqual(inflate_suffix(primitive, scale*old), inflated)
        u, v = six_multiple_words(2)
        a, b = [inflate_suffix(w, 3) for w in (u, v)]
        terms = trace_polynomial(pair_letters(a), Work(None))[0]
        self.assertEqual(set(recover_run_profile(terms, len(a)+1, Work(None))),
                         {min(w, reverse_complement(w)) for w in (a, b)})
