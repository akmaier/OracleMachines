from itertools import product
from random import Random
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_fivefold_order import lifted_quadratic, permanent_order, root_interval
from experiments.cnf_cubic_fivefold_quartic import MARK, fine_matrix, run_matrix, trace_rows, word_runs
from experiments.cnf_cubic_pair_mark_decoder import (
    band_from_word, reverse_complement, screen_pair_mark_quartic_prefix, six_multiple_words,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import quartic_at_two
from experiments.measure_cnf_cubic_fivefold_quartic import generate_case


class FivefoldOrderTests(TestCase):
    def test_exact_run_powers_and_physical_quadratic(self):
        work = Work(None)
        for size in range(1, 8):
            for word in product((0, 1), repeat=size):
                matrix = fine_matrix(word, work)
                self.assertEqual(run_matrix(word_runs(word, work), work), matrix)
                for seam in (-1, 1):
                    band = band_from_word(word, seam, work)
                    n = size+1
                    actual = n*(4**n-1)//3+sum((v//4)*seam*(-2)**i for i, v in enumerate(band))
                    self.assertEqual(actual, trace_rows(MARK, matrix, work)[1])

    def test_intervals_contain_literal_quartics_for_withheld_paths(self):
        rng = Random(44451)
        work = Work(None)
        for size in (5, 6, 12, 20, 33):
            for root in (tuple(i % 2 for i in range(size-1)),
                         tuple(rng.randrange(2) for _ in range(size-1))):
                chart = root_interval(root, work)
                for signs in product((-1, 1), repeat=2):
                    word, band = generate_case(root, signs, -1)
                    constant = (1 << (2*(len(word)+1)))+1
                    q = lifted_quadratic(root, 2, work)
                    self.assertEqual(q, trace_rows(MARK, fine_matrix(word, work), work)[1])
                    v = quartic_at_two(marked_runs(word), work)
                    scale = chart.denominator << (2*(size-1))
                    numerator = (2*constant*v-q*q)*scale
                    low, high = chart.bounds(25)
                    self.assertLessEqual(low*2*constant**2, numerator)
                    self.assertLessEqual(numerator, high*2*constant**2)

    def test_interval_for_balanced_blocks_in_arbitrary_orders(self):
        rng = Random(8399)
        work = Work(None)
        for root in ((1, 0, 0, 1), tuple(i % 2 for i in range(24))):
            chart = root_interval(root, work)
            for h in (1, 3, 5):
                bits = [0]*h+[1]*h
                for _ in range(4):
                    rng.shuffle(bits)
                    word = root + tuple(v for bit in bits for v in (bit,)+root)
                    constant, quadratic, fourth = trace_rows(MARK, fine_matrix(word, work), work)
                    low, high = chart.bounds(2*h+1)
                    scale = chart.denominator << (2*len(root))
                    value = scale*(2*constant*fourth-quadratic**2)
                    self.assertLessEqual(low*2*constant**2, value)
                    self.assertLessEqual(value, high*2*constant**2)

    def test_four_switch_root_from_high_bits(self):
        work = Work(None)
        for s in (2, 3, 5):
            roots = six_multiple_words(s)
            for depth in (1, 2):
                copies = 5**depth
                omitted = 12*s*copies-2*s+copies.bit_length()-1-5
                values = [[], []]
                for i, root in enumerate(roots):
                    for signs in product((1, -1), repeat=depth):
                        word, band = generate_case(root, signs, (-1)**i)
                        value = quartic_at_two(marked_runs(word), work)
                        screen = screen_pair_mark_quartic_prefix(band, value >> omitted, omitted, work)
                        self.assertEqual((screen.sign, screen.depth, screen.possible_roots),
                                         ((-1)**i, depth, (root,)))
                        values[i].append(value)
                constant = (1 << (12*s*copies))+1
                self.assertGreater((min(values[1])-max(values[0]))*20*4**s, constant*copies)
                self.assertEqual(len(set(values[0]+values[1])), 2**(depth+1))
        charts = [root_interval(root, work) for root in six_multiple_words(1024)]
        self.assertEqual(permanent_order(*charts), 1)
        self.assertEqual(permanent_order(*reversed(charts)), -1)

    def test_overlaps_and_invalid_measurements(self):
        work = Work(None)
        a, b = six_multiple_words(2)
        # Both root words have the same complete profile before the first lift.
        band = band_from_word(a, 1, work)
        value = quartic_at_two(marked_runs(a), work)
        self.assertEqual(screen_pair_mark_quartic_prefix(band, value, 0, work).possible_roots, (a, b))
        self.assertEqual(screen_pair_mark_quartic_prefix(band, value+1, 0, work).possible_roots, ())
        for high, bits in ((-1, 1), (True, 1), (0, -1), (1, 10000000), (1 << 60, 7)):
            self.assertIsNone(screen_pair_mark_quartic_prefix(band, high, bits, work))
        self.assertIsNone(screen_pair_mark_quartic_prefix((), 0, 0, work))
        _, lifted_band = generate_case(a, (-1,), 1)
        self.assertEqual(screen_pair_mark_quartic_prefix(lifted_band, 0, 10**20, work).possible_roots, (a, b))
        short = (0, 1)
        word, band = generate_case(short, (1,), 1)
        value = quartic_at_two(marked_runs(word), work)
        self.assertIn(min(short, reverse_complement(short)),
                      screen_pair_mark_quartic_prefix(band, value, 0, work).possible_roots)

    def test_fixed_order_fails_for_another_band(self):
        work = Work(None)
        roots = [tuple(map(int, key)) for key in ('000101000', '010000010')]
        self.assertEqual(permanent_order(*(root_interval(root, work) for root in roots)), 0)
        for depth in (1, 2):
            rows = [generate_case(root, (1,)*depth, 1) for root in roots]
            self.assertEqual(rows[0][1], rows[1][1])
            a, b = [quartic_at_two(marked_runs(word), work) for word, _ in rows]
            self.assertEqual(a > b, depth == 1)
