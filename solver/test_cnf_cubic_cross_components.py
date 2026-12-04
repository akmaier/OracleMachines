from collections import Counter
from itertools import combinations, product
from math import comb
from random import Random
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import _rotation, cross_component_plan, cross_components
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


class CrossComponentTests(TestCase):
    def test_signed_cycle_canonicalization(self):
        for size in range(1, 8):
            for word in product((0, 1, 2), repeat=size):
                self.assertEqual(_rotation(word), min(word[i:]+word[:i] for i in range(size)))

    def test_recovered_shores_and_signed_profiles(self):
        # Exhaust the 4-by-3 cross adjacency matrices. Check the histogram by
        # enumerating original vertex assignments on a deterministic subsample.
        k = 7
        clique = (1 << 4)-1
        inside = list(combinations(range(4), 2))
        cross = [(a, b) for a in range(4) for b in range(4, k)]
        for mask in range(1 << len(cross)):
            selected = [edge for j, edge in enumerate(cross) if mask >> j & 1]
            degrees = Counter(v for edge in selected for v in edge)
            rows = [0]*k
            for a, b in inside+selected:
                rows[a] |= 1 << b
                rows[b] |= 1 << a
            chart = cross_components(rows, 49, 1)
            # If a degree-three outside vertex joins the degree-based candidate
            # clique, a different valid decomposition must also be accepted.
            possible = []
            for side in range(1, 1 << k):
                if side.bit_count() < 4 or side == (1 << k)-1:
                    continue
                left = [v for v in range(k) if side & (1 << v)]
                right = [v for v in range(k) if not side & (1 << v)]
                if any((rows[v] & side) != (side ^ (1 << v)) for v in left):
                    continue
                if any(rows[v] & ~side for v in right):
                    continue
                cross_degrees = [(rows[v] & ~side).bit_count() for v in left]
                cross_degrees.extend((rows[v] & side).bit_count() for v in right)
                if max(cross_degrees) == 2:
                    possible.append(side)
            self.assertEqual([chart[0]] if chart else [], possible)
            if max(degrees.values(), default=0) == 2:
                self.assertEqual(chart[0], clique)
            if not chart or mask % 17:
                continue
            plan = cross_component_plan(rows, 49, 0)
            edges = [(a, b) for a, b in combinations(range(k), 2)
                     if bool(rows[a] & (1 << b)) == (plan.background == 1)]
            expected = Counter()
            for zeros in range(1 << k):
                hits = Counter(((zeros >> a) & 1)+((zeros >> b) & 1) for a, b in edges)
                expected[zeros.bit_count(), hits[1], hits[2]] += (-1)**((49 & ~zeros).bit_count())
            self.assertEqual(plan.terms, {key: w for key, w in expected.items() if w})

    def test_raw_budget_and_pins(self):
        h = 6
        edges = geometry(h, "squares")
        phase = 0
        f = pair_fixture(2*h, edges, False, phase, 1, 23, transpose=True)
        answer = physical_cross_walk(h, h, edges, phase)[0]
        fit = count_products(f.width, f.blocks, max_states=4096)
        self.assertEqual((fit.count, fit.states_needed, fit.route), (answer, 4013, "cross_component_weights"))
        self.assertIsNone(count_products(f.width, f.blocks, max_states=4096, cross_components=False).count)
        low = count_products(f.width, f.blocks, max_states=4012)
        self.assertEqual((low.count, low.states_needed, low.states_visited), (None, 4013, 0))
        pin = 1 << f.width
        lifted = [((a ^ pin, b, c), t ^ 1) for (a, b, c), t in f.blocks]
        fixed = count_products(f.width+2, lifted, pin, pin, constant=1, max_states=4013)
        self.assertEqual((fixed.count, fixed.route), (2*((1 << f.width)-answer), fit.route))

    def test_incomplete_and_mixed_repeated_components(self):
        h = 8
        edges = geometry(h, "squares") - {(0, h), (2, h+2), (5, h+5), (5, h+4)}
        for p in (0, 5431, (1 << (2*h))-1):
            rows = chart_input(h, edges)[2]
            expected = physical_cross_walk(h, h, edges, p)[0]
            plan = cross_component_plan(rows, p, 0)
            width = (3*(2*h-2)-1)*comb(2*h, 2)-2*h-1
            self.assertEqual(((1 << width)-plan.bias())//2, expected)
            self.assertEqual(cross_component_plan(rows, p, 0, reuse=False).terms, plan.terms)
            self.assertIsNone(cross_component_plan(rows, p, 0, compile_limit=0))
            names = Random(313).sample(range(2*h), 2*h)
            permuted = {tuple(sorted((names[a], names[b]))) for a, b in edges}
            phase = sum(((p >> i) & 1) << j for i, j in enumerate(names))
            renamed = cross_component_plan(chart_input(h, permuted)[2], phase, 0)
            self.assertEqual((renamed.states, renamed.words, renamed.terms), (plan.states, plan.words, plan.terms))
