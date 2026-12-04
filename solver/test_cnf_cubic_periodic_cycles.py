from itertools import product
from math import comb
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work, component_charts, cross_component_plan
from experiments.cnf_cubic_periodic_cycles import periodic_cycle_plan, repetition
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


class PeriodicCycleTests(TestCase):
    def test_shortest_repeat_agrees_with_all_templates(self):
        for n in (6, 8, 10):
            templates = [(p, bits*(n//p)) for p in range(2, n//2+1, 2) if n % p == 0
                         for bits in product(range(2), repeat=p)]
            for bits in product(range(2), repeat=n):
                word = tuple(2*(i % 2)+b for i, b in enumerate(bits))
                costs = [(p, sum(x != y for x, y in zip(bits, t))) for p, t in templates]
                want = min((pair for pair in costs if pair[1] <= 1), default=None)
                rep = repetition(word, Work(None))
                self.assertEqual((len(rep.segment), int(rep.defect is not None)) if rep else None, want)
                if rep:
                    recovered = list(rep.segment*rep.copies)
                    if rep.defect is not None:
                        recovered[rep.defect] ^= 1
                    self.assertEqual(tuple(recovered), word)

    def test_trace_identity_with_odd_and_even_powers_and_defects(self):
        for n in (8, 10, 12, 16, 18):
            h = n//2
            rows = chart_input(h, geometry(h, "long cycle"))[2]
            for p in (2, 4, 6, 8):
                if n % p or n == p:
                    continue
                q = n//p
                # Plant the period in cycle order C_i,I_(i+1), independent of the recognizer.
                for local in (0, 1, (1 << p)//3, (1 << p)-1):
                    bits = [(local >> (i % p)) & 1 for i in range(n)]
                    for defect in (None, 0, n-1):
                        altered = bits.copy()
                        if defect is not None:
                            altered[defect] ^= 1
                        phase = sum((altered[2*i] << i) | (altered[2*i+1] << (h+(i+1) % h)) for i in range(h))
                        for bg, chart in component_charts(rows, phase):
                            if chart is None:
                                continue
                            supplied = ((bg, chart),)
                            found = periodic_cycle_plan(rows, phase, 0, charts=supplied)
                            direct = cross_component_plan(rows, phase, 0, charts=supplied)
                            self.assertIsNotNone(found, (n, q, phase))
                            self.assertEqual(found.terms, direct.terms)
                            separate = periodic_cycle_plan(rows, phase, 0, charts=supplied, share_boundary=False)
                            self.assertEqual(found.terms, separate.terms)

    def test_raw_one_step_margin_with_pin_and_changed_output(self):
        h, phase = 8, 307
        edges = geometry(h, "long cycle")
        f = pair_fixture(2*h, edges, False, phase, 0, 43, transpose=True)
        expected = physical_cross_walk(h, h, edges, phase)[0]
        fit = count_products(f.width, f.blocks, max_states=4095)
        self.assertEqual((fit.route, fit.count, fit.states_visited), ("periodic_cycle_weights", expected, 4095))
        low = count_products(f.width, f.blocks, max_states=4094)
        self.assertEqual((low.count, low.states_needed, low.states_visited), (None, 4095, 0))
        self.assertIsNone(count_products(f.width, f.blocks, max_states=4096, periodic_cycles=False).count)
        pin = 1 << f.width
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        fixed = count_products(f.width+2, lifted, pin, pin, constant=1, max_states=4095)
        self.assertEqual((fixed.count, fixed.route), (2*((1 << f.width)-expected), fit.route))

    def test_nonperiodic_and_disconnected_controls(self):
        for shape, phase in (("long cycle", 37), ("long path", 21845), ("squares", 21845), ("degree three", 0)):
            rows = chart_input(8, geometry(8, shape))[2]
            self.assertIsNone(periodic_cycle_plan(rows, phase, 0))
        rows = chart_input(8, geometry(8, "long cycle"))[2]
        audit = []
        self.assertIsNone(periodic_cycle_plan(rows, 21845, 0, compile_limit=10, audit=audit))
        self.assertTrue(any(r["status"] == "limited" for r in audit))
        self.assertTrue(all(r["setup"] <= 10 for r in audit))

    def test_balanced_specialization_has_quadratically_many_profiles(self):
        for copies in range(2, 11):
            n = 4*copies
            rows = chart_input(n//2, geometry(n//2, "long cycle"))[2]
            charts = component_charts(rows, (1 << n)//3)[:1]
            plan = periodic_cycle_plan(rows, (1 << n)//3, 0, charts=charts)
            marginals = {}
            for (i, one, two), w in plan.terms.items():
                a, rem = divmod(one+2*two-2*i, n//2-1)
                self.assertEqual(rem, 0)
                marginals[a, i-a] = marginals.get((a, i-a), 0)+w
            for a in range(copies+1):
                for b in range(copies+1):
                    self.assertEqual(marginals[2*a, 2*b], (-1)**(a+b)*comb(copies, a)*comb(copies, b))

    def test_two_defects_at_same_segment_position(self):
        # Evaluate the proposed two-marker identity against full signed histograms
        # at several points. Including det=0 checks the division-free recurrence.
        for segment, copies in (((1, 0), 8), ((0, 0, 1, 1), 6), ((1, 0, 1, 1, 0, 0), 4)):
            p = len(segment)
            n = p*copies
            h = n//2
            rows = chart_input(h, geometry(h, "long cycle"))[2]
            for gap in range(1, copies//2+1):
                bits = list(segment)*copies
                bits[p-1] ^= 1
                bits[(gap+1)*p-1] ^= 1
                phase = sum((bits[2*i] << i) | (bits[2*i+1] << (h+(i+1) % h)) for i in range(h))
                chart = component_charts(rows, phase)[:1]
                walk = cross_component_plan(rows, phase, 0, charts=chart)
                for x, y, z in ((1, 1, 0), (2, -3, 2), (2, 1, 1)):
                    a, b, c, d = 1, 0, 0, 1
                    for i, negative in enumerate(segment):
                        u, s = (y if i % 2 else x), 1-2*negative
                        a, b, c, d = s*(a+b), u*(a+b*z), s*(c+d), u*(c+d*z)
                    trace, det = a+d, a*d-b*c
                    u = [1, trace]
                    for _ in range(2, copies+1):
                        u.append(trace*u[-1]-det*u[-2])
                    closed = u[copies]-det*u[copies-2]
                    predicted = closed-4*b*c*u[gap-1]*u[copies-gap-1]
                    value = 0
                    for (i, one, two), w in walk.terms.items():
                        left = (one+2*two-2*i)//(h-1)
                        value += w*x**left*y**(i-left)*z**(two-comb(left, 2))
                    self.assertEqual(value, predicted)
