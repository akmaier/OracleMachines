from collections import Counter
from itertools import combinations, product
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work, component_charts, cross_component_plan
from experiments.cnf_cubic_marked_cycles import FoldStats, _differences, _fold, _gap_response
from experiments.cnf_cubic_periodic_cycles import periodic_cycle_plan
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_marked_cycles import changed_phase, planted_templates
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


def subset_polynomial(word, radix):
    n = len(word)
    result = Counter()
    for selected in product((0, 1), repeat=n):
        a = sum(v for t, v in zip(word, selected) if t & 2)
        b = sum(selected)-a
        edges = sum(u*selected[i-1] for i, u in enumerate(selected))
        parity = sum(t & 1 for t, v in zip(word, selected) if not v) % 2
        key = a*radix**3+b*radix**2+2*(a+b)*radix+edges
        result[key] += 1-2*parity
    return {k: v for k, v in result.items() if v}


class TwoMarkTests(TestCase):
    def test_closed_half_identity_against_every_subset(self):
        for h, bits in ((2, (0, 1)), (4, (1, 0, 1, 1)), (6, (1, 1, 0, 0, 1, 0))):
            radix = 1 << (4*h).bit_length()
            base = tuple(2*(i % 2)+t for i, t in enumerate(bits))
            for changes in ((), (0,), *combinations(range(h), 2)):
                word = base+tuple(t ^ int(i in changes) for i, t in enumerate(base))
                # Include the reversed word so both choices of the shorter cyclic arc occur.
                for ordered in (word, tuple(reversed(word))):
                    work = Work(None)
                    marks = _differences(ordered, work)
                    self.assertEqual(_fold(ordered, marks, radix, work, FoldStats(), True),
                                     subset_polynomial(ordered, radix))

    def test_odd_copy_recurrence_with_marks_at_all_distances(self):
        for bits, q in (((0, 1), 5), ((0, 1), 7), ((1, 1, 0, 1), 3),
                        ((0, 1, 1, 0), 5), ((1, 0, 1, 1, 0, 0), 5)):
            p, n = len(bits), len(bits)*q
            base = tuple(2*int(i % 2 == 0)+t for i, t in enumerate(bits))
            radix = 1 << (2*n).bit_length()
            rows = chart_input(n//2, geometry(n//2, "long cycle"))[2]
            for a in range(p):
                for distance in range(1, n//2+1):
                    defects = tuple(sorted((a, (a+distance) % n)))
                    phase = changed_phase(bits, q, defects)
                    chart = component_charts(rows, phase)[:1]
                    plan = periodic_cycle_plan(rows, phase, 0, charts=chart, two_mark_cycles=True)
                    seq = cross_component_plan(rows, phase, 0, charts=chart)
                    self.assertEqual(plan.terms, seq.terms)
                    if n <= 10:
                        word = list(base*q)
                        for i in defects:
                            word[i] ^= 1
                        result, _ = _gap_response(n, base, defects, radix, Work(None), FoldStats(), True)
                        self.assertEqual(result, subset_polynomial(word, radix))

    def test_recognizer_matches_nearest_template_including_misses(self):
        for h in (4, 5):
            n = 2*h
            templates = planted_templates(n)
            rows = chart_input(h, geometry(h, "long cycle"))[2]
            for phase in range(1 << n):
                distance = min((phase ^ t).bit_count() for t in templates)
                chart = component_charts(rows, phase)[:1]
                before = periodic_cycle_plan(rows, phase, 0, charts=chart)
                current = periodic_cycle_plan(rows, phase, 0, charts=chart, two_mark_cycles=True)
                self.assertEqual(before is not None, distance <= 1)
                self.assertEqual(current is not None, distance <= 2)

    def test_third_independent_disagreement_and_noncycle_controls(self):
        for n in (16, 32, 64):
            phase = changed_phase((0, 0, 1, 1), n//4, (0, 1, 2))
            rows = chart_input(n//2, geometry(n//2, "long cycle"))[2]
            self.assertIsNone(periodic_cycle_plan(rows, phase, 0, two_mark_cycles=True))
        for shape in ("squares", "long path", "degree three"):
            rows = chart_input(8, geometry(8, shape))[2]
            self.assertIsNone(periodic_cycle_plan(rows, 5973, 0, two_mark_cycles=True))

    def test_raw_budget_edge_and_conditioned_lift(self):
        edges = geometry(8, "long cycle")
        phase = 24405
        f = pair_fixture(16, edges, False, phase, 0, 41, transpose=True)
        expected = physical_cross_walk(8, 8, edges, phase)[0]
        fit = count_products(f.width, f.blocks, max_states=4095, shore_orbits=False)
        self.assertEqual((fit.count, fit.states_visited, fit.route), (expected, 4095, "marked_cycle_weights"))
        miss = count_products(f.width, f.blocks, max_states=4094, shore_orbits=False)
        self.assertEqual((miss.count, miss.states_needed, miss.states_visited), (None, 4095, 0))
        self.assertIsNone(count_products(f.width, f.blocks, max_states=4096, two_mark_cycles=False).count)
        pin = 1 << f.width
        changed = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        lifted = count_products(f.width+2, changed, pin, pin, constant=1, max_states=4095, shore_orbits=False)
        self.assertEqual((lifted.count, lifted.route, lifted.states_visited),
                         (2*((1 << f.width)-expected), fit.route, 4095))

    def test_limit_during_second_recognition_scan_prices_all_comparisons(self):
        rows = chart_input(8, geometry(8, "long cycle"))[2]
        chart = component_charts(rows, 5973)[:1]
        result = periodic_cycle_plan(rows, 5973, 0, charts=chart, two_mark_cycles=True)
        limit = result.search-1
        audit = []
        self.assertIsNone(periodic_cycle_plan(rows, 5973, 0, charts=chart, two_mark_cycles=True,
                                             compile_limit=limit, audit=audit))
        self.assertEqual(audit, [dict(background=1, status="limited", setup=limit, search=limit)])
