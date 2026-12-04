from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work, component_charts
from experiments.cnf_cubic_cycle_intervals import (
    Interval, IntervalStats, _generic_correction, _response, _short_correction, interval_template,
)
from experiments.cnf_cubic_marked_cycles import FoldStats
from experiments.cnf_cubic_periodic_cycles import periodic_cycle_plan
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture
from solver.test_cnf_cubic_marked_cycles import subset_polynomial


class CycleIntervalTests(TestCase):
    def test_short_rows_equal_generated_kernels_for_every_local_sign(self):
        for h in (4, 6, 8, 12):
            radix = 1 << (4*h).bit_length()
            for flips in ((0, 1, 2), (0, 1, 3), (0, 2, 3), (0, 1, 2, 3)):
                w = 1+max(flips)
                span = Interval(0, w, len(flips))
                for bits in product((0, 1), repeat=w+2):
                    first_shore, prefix_bit = bits[:2]
                    left = [2*((i+first_shore) % 2) for i in range(h)]
                    if h > w:
                        left[0] |= prefix_bit
                    for j, phase in enumerate(bits[2:]):
                        left[h-w+j] |= phase
                    right = left.copy()
                    for i in flips:
                        right[h-w+i] ^= 1
                    signs = tuple((-1)**sum((left[h-w+i] >> 1) == side for i in flips) for side in (1, 0))
                    for clip in (False, True):
                        short, generic = {}, {}
                        _short_correction(short, left, right, span, radix, Work(None), clip, signs)
                        _generic_correction(generic, left, right, w, radix, Work(None), clip, IntervalStats())
                        self.assertEqual({k: v for k, v in short.items() if v},
                                         {k: v for k, v in generic.items() if v})

    def test_complete_table_and_wrapped_intervals_against_literal_selections(self):
        for h, phases in ((4, range(256)), (6, (0b010111, 0b111111, 0b110001, 0b101010))):
            radix = 1 << (4*h).bit_length()
            for phase in phases:
                word = tuple(2*(i % 2)+((phase >> i) & 1) for i in range(2*h))
                span = interval_template(word, Work(None))
                if span is None:
                    continue
                left, right = word[:h], word[h:]
                marks = [i for i in range(h) if left[i] != right[i]]
                minimum = min(1+max((i-j) % h for i in marks) for j in range(h))
                self.assertEqual(span.width, minimum)
                actual = _response(word, span, radix, Work(None), FoldStats(), IntervalStats(), True, True, False, 1)
                self.assertEqual(actual, subset_polynomial(word, radix))

    def test_interval_search_cutoff_and_pinned_raw_count(self):
        edges = geometry(8, "long cycle")
        rows = chart_input(8, edges)[2]
        chart = component_charts(rows, 22441)[:1]
        opts = dict(charts=chart, two_mark_cycles=True, shore_orbits=True, cycle_windows=True, cycle_intervals=True)
        p = periodic_cycle_plan(rows, 22441, 0, **opts)
        self.assertEqual((p.interval.width, p.interval.changes), (3, 3))
        audit = []
        self.assertIsNone(periodic_cycle_plan(rows, 22441, 0, compile_limit=p.search-1, audit=audit, **opts))
        self.assertEqual(audit[0]["status"], "limited")
        self.assertEqual(audit[0]["setup"], audit[0]["search"])
        f = pair_fixture(16, edges, False, 22441, 0, 71, transpose=True)
        expected = physical_cross_walk(8, 8, edges, 22441)[0]
        fit = count_products(f.width, f.blocks, max_states=2815)
        self.assertEqual((fit.count, fit.states_visited, fit.route), (expected, 2815, "cycle_interval_weights"))
        miss = count_products(f.width, f.blocks, max_states=2814)
        self.assertEqual((miss.count, miss.states_needed, miss.states_visited), (None, 2815, 0))
        prior = count_products(f.width, f.blocks, max_states=4096, cycle_intervals=False)
        self.assertIsNone(prior.count)
        pin = 1 << f.width
        changed = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        lifted = count_products(f.width+2, changed, pin, pin, constant=1, max_states=2815)
        self.assertEqual((lifted.count, lifted.route, lifted.states_visited),
                         (2*((1 << f.width)-expected), fit.route, 2815))
