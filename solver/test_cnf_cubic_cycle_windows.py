from collections import Counter
from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_marked_cycles import _fold_correction
from experiments.cnf_cubic_shore_orbits import _window_close
from experiments.measure_cnf_cubic_cross_components import geometry
from experiments.measure_cnf_cubic_cycle_windows import uniform_table
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


class CycleWindowTests(TestCase):
    def test_uniform_kernel_against_literal_selected_endpoints(self):
        for h in range(2, 7):
            distances = list(range(1, h+1, 2))
            counts, endpoint_pairs = Counter(), {d: Counter() for d in distances}
            for selection in product((0, 1), repeat=2*h):
                a, b = sum(selection[::2]), sum(selection[1::2])
                t = sum(v*selection[j-1] for j, v in enumerate(selection))
                counts[a, b, t] += 1
                for d in distances:
                    endpoint_pairs[d][a, b, t] += selection[0]*selection[d]
            tables = []
            for d in distances:
                table = uniform_table(h, d, Work(None))
                for (a, b, t), count in counts.items():
                    value = table.get((a, b, t), 0)
                    self.assertEqual(h*value, (h-2*(a+b))*count + 4*h*endpoint_pairs[d][a, b, t])
                tables.append(table)
            for total in range(h+1):
                prefixes = {tuple(sorted((key, v) for key, v in table.items() if sum(key[:2]) <= total))
                            for table in tables}
                self.assertEqual(len(prefixes), min(len(distances), 1+total//2))

    def test_four_rows_against_full_determinant_for_every_local_sign(self):
        for h in (6, 8, 12, 16, 32):
            radix = 1 << (4*h).bit_length()
            for shore, prefix, first, second, last in product((0, 1), repeat=5):
                left = [2*((i+shore) % 2) for i in range(h)]
                for i, phase in ((0, prefix), (-3, first), (-2, second), (-1, last)):
                    left[i] += phase
                full = Counter()
                _fold_correction(full, left, 3, radix, Work(None))
                clipped = _window_close({}, left, 3, radix, Work(None))
                expected = {}
                for key, v in full.items():
                    a, b = divmod(key//radix**2, radix)
                    t = key % radix
                    if 2*a > h or 2*b > h or (2*a == h and t >= b) or (2*b == h and t >= a):
                        continue
                    if v:
                        expected[key] = v
                self.assertEqual({key: v for key, v in clipped.items() if v}, expected)

    def test_distance_three_cutoff_and_conditioned_lift(self):
        edges = geometry(8, "long cycle")
        f = pair_fixture(16, edges, False, 5469, 0, 45, transpose=True)
        expected = physical_cross_walk(8, 8, edges, 5469)[0]
        fit = count_products(f.width, f.blocks, max_states=4061)
        self.assertEqual((fit.count, fit.states_visited, fit.route), (expected, 4061, "shore_orbit_weights"))
        miss = count_products(f.width, f.blocks, max_states=4060)
        self.assertEqual((miss.count, miss.states_needed, miss.states_visited), (None, 4061, 0))
        prior = count_products(f.width, f.blocks, max_states=4096, cycle_windows=False)
        self.assertEqual((prior.count, prior.states_needed), (None, 4739))
        pin = 1 << f.width
        changed = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        lifted = count_products(f.width+2, changed, pin, pin, constant=1, max_states=4061)
        self.assertEqual((lifted.count, lifted.states_visited), (2*((1 << f.width)-expected), 4061))
