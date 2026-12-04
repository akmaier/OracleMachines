from itertools import product
from random import Random
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work, component_charts
from experiments.cnf_cubic_cycle_intervals import IntervalStats, _generic_correction
from experiments.cnf_cubic_periodic_cycles import periodic_cycle_plan
from experiments.cnf_cubic_split_intervals import split_correction
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


class SplitIntervalTests(TestCase):
    def test_corner_and_full_transfer_across_signs_and_orientations(self):
        rng = Random(92351)
        for width in range(5, 11):
            h = width + width % 2 + 2
            radix = 1 << (4*h).bit_length()
            for phase, first_shore, clip in product(range(64), (0, 1), (False, True)):
                left = [2*((i+first_shore)%2)+rng.randrange(2) for i in range(h)]
                right = left.copy()
                for j in range(width):
                    if j in (0, width-1) or phase >> (j-1) & 1:
                        right[h-width+j] ^= 1
                forward, split = {}, {}
                _generic_correction(forward, left, right, width, radix, Work(None), clip, IntervalStats())
                split_correction(split, left, right, width, radix, Work(None), clip)
                self.assertEqual({k: v for k, v in forward.items() if v},
                                 {k: v for k, v in split.items() if v})

    def test_exact_budget_and_lifting_on_raw_input(self):
        edges = geometry(8, "long cycle")
        phase = 9644
        expected = physical_cross_walk(8, 8, edges, phase)[0]
        f = pair_fixture(16, edges, False, phase, 0, 83, transpose=True)
        for budget, count in ((4096, expected), (4095, None)):
            got = count_products(f.width, f.blocks, max_states=budget)
            self.assertEqual((got.count, got.states_needed), (count, 4096))
        self.assertIsNone(count_products(f.width, f.blocks, max_states=4096, split_intervals=False).count)
        pin = 1 << f.width
        changed = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        lifted = count_products(f.width+2, changed, pin, pin, constant=1, max_states=4096)
        self.assertEqual((lifted.count, lifted.states_visited), (2*((1 << f.width)-expected), 4096))

    def test_failed_split_is_recorded_and_forward_attempted(self):
        rows = chart_input(8, geometry(8, "long cycle"))[2]
        charts = component_charts(rows, 37)[:1]
        audit = []
        p = periodic_cycle_plan(rows, 37, 0, charts=charts, two_mark_cycles=True, shore_orbits=True,
                                cycle_windows=True, cycle_intervals=True, split_intervals=True,
                                compile_limit=1200, audit=audit)
        self.assertIsNone(p)
        self.assertEqual([(a['candidate'], a['status']) for a in audit],
                         [('split interval','limited'), ('forward interval','limited')])
        self.assertTrue(all(0 < a['search'] <= a['setup'] <= 1200 for a in audit))
