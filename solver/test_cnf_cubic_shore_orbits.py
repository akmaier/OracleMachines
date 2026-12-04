from math import comb
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import component_charts, cross_component_plan
from experiments.cnf_cubic_point_classes import pair_powers, pair_term
from experiments.cnf_cubic_shore_orbits import _jump_factors
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture
from experiments.measure_cnf_cubic_shore_orbits import candidate


class ShoreOrbitTests(TestCase):
    def test_reflections_fixed_points_and_projection(self):
        h = 4
        rows = chart_input(h, geometry(h, "long cycle"))[2]
        characters = set()
        for phase in range(1 << (2*h)):
            charts = component_charts(rows, phase)[:1]
            plan = candidate(charts[0][1])
            if plan is None:
                continue
            chars = plan.left_sign, plan.right_sign
            characters.add(chars)
            for a, b, t in plan.representatives:
                self.assertFalse(2*a == h and t == b and chars[0] < 0)
                self.assertFalse(2*b == h and t == a and chars[1] < 0)
            expanded = list(plan.profiles_and_weights())
            expected = cross_component_plan(rows, phase, 0, charts=charts)
            self.assertEqual(len(expanded), len(expected.terms))
            self.assertEqual(dict(expanded), expected.terms)
            self.assertEqual(plan.bias(), expected.bias())
        self.assertEqual(characters, {(-1, -1), (1, 1)})

    def test_ratios_in_both_directions_for_each_background(self):
        h, n, phase = 8, 16, 5463
        rows = chart_input(h, geometry(h, "long cycle"))[2]
        plan = candidate(component_charts(rows, phase)[0][1])
        exceptions = comb(h, 2)+n
        for bg in (1, -1):
            regular, flipped = pair_powers(n, bg)
            by_size = {}
            for (i, one, two), _ in plan.profiles_and_weights():
                if i < 3:
                    continue
                a = (one+2*two-2*i)//(h-1)
                value = pair_term(n, i, exceptions, one, two, 1, regular, flipped)
                by_size.setdefault(i, []).append((a, two, value))
            for i, terms in by_size.items():
                for (a, t, v), (b, u, w) in zip(terms, terms[1:]):
                    delta = b-a, u-t
                    back = a-b, t-u
                    ratios = _jump_factors(i, h, regular, flipped, (delta, back))
                    num, den = ratios[delta]
                    self.assertEqual(divmod(v*num, den), (w, 0))
                    num, den = ratios[back]
                    self.assertEqual(divmod(w*num, den), (v, 0))

    def test_budget_boundary_after_hidden_basis_and_pin(self):
        edges = geometry(8, "long cycle")
        f = pair_fixture(16, edges, False, 5463, 0, 45, transpose=True)
        expected = physical_cross_walk(8, 8, edges, 5463)[0]
        fit = count_products(f.width, f.blocks, max_states=3897, cycle_windows=False)
        self.assertEqual((fit.count, fit.states_visited, fit.route),
                         (expected, 3897, "shore_orbit_weights"))
        miss = count_products(f.width, f.blocks, max_states=3896, cycle_windows=False)
        self.assertEqual((miss.count, miss.states_needed, miss.states_visited), (None, 3897, 0))
        old = count_products(f.width, f.blocks, max_states=4096, shore_orbits=False)
        self.assertIsNone(old.count)
        pin = 1 << f.width
        changed = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        lifted = count_products(f.width+2, changed, pin, pin, constant=1, max_states=3897, cycle_windows=False)
        self.assertEqual((lifted.count, lifted.route, lifted.states_visited),
                         (2*((1 << f.width)-expected), fit.route, 3897))
