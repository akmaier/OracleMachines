from random import Random
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_half_squares import balanced_quarter_cut
from experiments.cnf_cubic_periodic_cycles import periodic_cycle_plan
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_cycle_cuts import cut_distribution, direct_cut
from experiments.measure_cnf_cubic_half_squares import half_word
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


class CycleCutTests(TestCase):
    def test_sliding_counters_match_direct_cyclic_windows(self):
        rng = Random(501209)
        for h in (4, 8, 12, 16, 24, 32):
            masks = range(1 << h) if h <= 12 else [rng.randrange(1 << h) for _ in range(64)]
            for mask in masks:
                half = half_word(h, mask)
                word = half + tuple(t ^ 1 for t in half)
                # Change the starting shore as well as the first sign.
                if mask % 2:
                    word = word[1:] + word[:1]
                work = Work(None)
                self.assertEqual(balanced_quarter_cut(word, work), direct_cut(word))
                self.assertLessEqual(work.steps, 4 + 19*h)

    def test_largest_unavoidable_number_of_quarter_disagreements(self):
        for q in (4, 5, 6, 8, 12):
            row = cut_distribution(q)
            self.assertEqual(row['within_one'], 2*q*(q-2))
            self.assertEqual(row['worst'], (q-1)//2)

    def test_portfolio_keeps_the_canonical_cut_when_scanning_exceeds_the_cap(self):
        rows = chart_input(8, geometry(8, 'long cycle'))[2]
        audit = []
        plan = periodic_cycle_plan(rows, 3855, 0, compile_limit=4915, two_mark_cycles=True,
                                   shore_orbits=True, cycle_windows=True, cycle_intervals=True,
                                   split_intervals=True, half_squares=True, cycle_cuts=True, audit=audit)
        self.assertEqual(plan.states, 4915)
        self.assertEqual([(a['candidate'], a['price']) for a in audit if 'candidate' in a],
                         [('selected half square', 5043), ('half square', 4915)])

    def test_charged_cut_from_shuffled_inputs_and_pins(self):
        edges = geometry(8, 'long cycle')
        phase = 3915
        fixture = pair_fixture(16, edges, False, phase, 0, 153, transpose=True)
        expected = physical_cross_walk(8, 8, edges, phase)[0]
        self.assertIsNone(count_products(fixture.width, fixture.blocks, max_states=4096, cycle_cuts=False).count)
        fit = count_products(fixture.width, fixture.blocks, max_states=3903)
        self.assertEqual((fit.count, fit.states_visited), (expected, 3903))
        miss = count_products(fixture.width, fixture.blocks, max_states=3902)
        self.assertEqual((miss.count, miss.states_needed), (None, 3903))
        pin = 1 << fixture.width
        changed = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in fixture.blocks]
        lifted = count_products(fixture.width+2, changed, pin, pin, constant=1, max_states=3903)
        self.assertEqual((lifted.count, lifted.states_visited), (2*((1 << fixture.width)-expected), 3903))
