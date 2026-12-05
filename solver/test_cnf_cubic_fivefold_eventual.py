from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_limits import certify_limiting_order, limiting_extrema
from experiments.cnf_cubic_fivefold_order import RootInterval, eventual_order, seven_block_order
from experiments.cnf_cubic_pair_mark_decoder import (
    _band_counts, _sparse_subgroup_orbits, band_from_word, recover_pair_mark_band, reverse_complement,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import quartic_at_two
from experiments.measure_cnf_cubic_fivefold_eventual import (
    check_identity, endpoint_trial, roots, sibling_limits, small_scales, sparse_word, uniform_cutoff_certificate,
)
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.verify_cnf_cubic_fivefold_eventual import certify_pair, range_order


class EventualOrderTests(TestCase):
    def test_affine_order_including_exact_slope_and_touching_endpoint(self):
        # Choose an error equal to a whole multiple of the determinant.
        left = RootInterval(5, 0, 0, 4)
        error = 40*left.inverse_radius**4*left.denominator//4**4
        for offset, rate, expected in ((0, 2*error, (0, None)),
                                       (error+1, 2*error, (1, 1)),
                                       (error-2, 2*error+1, (1, 2))):
            right = RootInterval(5, offset, rate, 4)
            self.assertEqual(eventual_order(left, right), expected)
        with self.assertRaises(ValueError):
            eventual_order(left, RootInterval(6, 0, 0, 4))

    def test_sparse_subgroup_fibers_against_full_words(self):
        work = Work(None)
        for n in (6, 10, 12):
            groups = {}
            for word in product((0, 1), repeat=n-1):
                if word <= reverse_complement(word):
                    band = band_from_word(word, -1, work)
                    groups.setdefault(band, []).append(word)
            for band, words in groups.items():
                sign, skew, counts = _band_counts(band, n, work)
                actual = _sparse_subgroup_orbits(sign, skew, counts, work)
                if actual is not None:
                    self.assertEqual(actual, tuple(words))
        for inner, stride in ((3, 5), (5, 7), (7, 4), (8, 3)):
            grouped = {}
            for fine in product((0, 1), repeat=inner-1):
                support = tuple(i for i, bit in enumerate(fine, 1) if bit)
                word = sparse_word(inner, support, stride)
                grouped.setdefault(band_from_word(word, 1, work), set()).add(min(word, reverse_complement(word)))
            for band, candidates in grouped.items():
                self.assertEqual(set(recover_pair_mark_band(band, work).representatives), candidates)

    def test_unknown_band_validation(self):
        work = Work(None)
        a, b = roots(8)
        band = band_from_word(b, -1, work)
        self.assertEqual(set(recover_pair_mark_band(band, Work(5000)).representatives), {a, b})
        self.assertIsNone(recover_pair_mark_band(band[:-1]+(band[-1]+4,), work))
        _, skew, counts = _band_counts(band, 56, work)
        counts[1] += 1
        self.assertIsNone(_sparse_subgroup_orbits(-1, skew, counts, work))

    def test_symbolic_law_and_cutoffs(self):
        self.assertEqual(check_identity()['polynomial_degree_bound'], 14)
        self.assertEqual(uniform_cutoff_certificate()['degree_bound'], 20)
        self.assertEqual([r['first_reversed_depth'] for r in small_scales()], [3, 5, 6, 8])
        for k in (2, 3, 4, 5, 6, 12, 144, 2048):
            threshold = (4*16**k+10*4**k+7)//24
            power, depth = 1, 0
            while 5*power <= threshold:
                power *= 5
                depth += 1
            self.assertEqual(seven_block_order(k, depth), -1)
            self.assertEqual(seven_block_order(k, depth+1), 1)
        self.assertEqual(seven_block_order(12, 2**1000), 1)
        for k, d in ((1, 1), (2, 0), (False, 1)):
            with self.assertRaises(ValueError):
                seven_block_order(k, d)

    def test_independent_lifted_quartics_across_first_reversal(self):
        work = Work(None)
        for depth in (1, 2, 3):
            ranges = []
            for root in roots(2):
                words = [root]
                for _ in range(depth):
                    words = [interleave(w, sep) for w in words for sep in ((0, 1, 1, 0), (1, 0, 0, 1))]
                values = [quartic_at_two(marked_runs(word), work) for word in words]
                ranges.append((min(values), max(values)))
            self.assertEqual(range_order(*ranges), seven_block_order(2, depth))
        pair = tuple(tuple(map(int, s)) for s in ('000101000', '010000010'))
        proof = certify_pair(pair, work)
        self.assertTrue(proof['refined_tail'])
        self.assertEqual((proof['early'], proof['tail']), ([-1], 1))

    def test_limit_endpoints_match_all_prefixes(self):
        self.assertEqual({r['limiting_order'] for r in sibling_limits()}, {-1, 1})
        for word in ((0, 1), (0, 0), (0,)*15, (0, 1)*8, roots(3)[0]):
            self.assertTrue(endpoint_trial(word, 3)['same_enclosures'])
        w = Work(None)
        a, b = roots(2)
        relation, depth = certify_limiting_order(a, b, 2, w)
        self.assertEqual(relation, 'right_above')
        self.assertGreaterEqual(depth, 3)
        self.assertEqual(certify_limiting_order(b, a, 2, w), ('left_above', depth))
        # Two copies of the same asymmetric root have the same nontrivial range.
        self.assertEqual(certify_limiting_order(a, a, 2, w)[0], 'interleaved')
        with self.assertRaises(ValueError):
            limiting_extrema((0,), 0, w)
