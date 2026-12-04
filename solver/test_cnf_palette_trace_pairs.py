"""Independent truth-set, coefficient and corruption tests for the two-product recognizer."""
from itertools import combinations, product
from random import Random
from unittest import TestCase

from experiments import cnf_palette_binary_trace as binary
from experiments import cnf_palette_trace_pairs as pairs
from experiments.measure_cnf_palette_trace_factors import chart_for
from experiments.measure_cnf_palette_trace_pairs import bit_at, census
from experiments.cnf_palette_cubic_profiles import orbit_partition


def truth_to_trace(chart, bits):
    anf = list(bits)
    for i in range(chart.s):
        for x in range(len(anf)):
            if x & (1 << i):
                anf[x] ^= anf[x ^ (1 << i)]
    return chart.convert([m for m, bit in enumerate(anf) if bit])[:2]


class TracePairTests(TestCase):
    def test_six_direction_census(self):
        result = census()
        self.assertEqual(result['single'], 1395)
        self.assertEqual(result['zero_or_one_or_two'], 413200)
        self.assertEqual(result['unordered_distinct_pairs_by_multiplicity'],
                         {0:635377, 1:357120, 10:54684, 49:1395})

    def test_independent_four_bit_full_function_membership(self):
        chart = chart_for(4)
        # Affine flats in four dimensions are exactly cosets of linear spaces.
        # Construct them as point sets by translating all spans of up to four vectors.
        points = range(16)
        spaces = {frozenset({0})}
        for v in points:
            spaces.update([h | {x ^ v for x in h} for h in spaces])
        flats = {0} | {sum(1 << (x ^ t) for x in h) for h in spaces if len(h) >= 2 for t in points}
        allowed = {a ^ b for a in flats for b in flats}
        self.assertEqual(len(allowed), 13840)
        # All degree-at-most-three four-bit functions have even truth-table parity.
        # Gray-order ANFs let us check every one against the independent point sets.
        monomials = range(15)
        tables = [sum(1 << x for x in points if x & m == m) for m in monomials]
        table = 0
        for seq in range(1 << 15):
            if seq:
                table ^= tables[(seq & -seq).bit_length() - 1]
            gray = seq ^ (seq >> 1)
            fit = pairs.factor_binary_pair(4, (m for m in monomials if gray & (1 << m)))
            self.assertEqual(fit is not None, table in allowed)
        rng = Random(60657)
        accepted = rejected = 0
        for word in rng.sample([w for w in range(1 << 16) if w.bit_count() % 2 == 0], 350):
            bits = [(word >> x) & 1 for x in points]
            trace, constant = truth_to_trace(chart, bits)
            fit = chart.factor_pair(trace, constant)
            self.assertEqual(fit is not None, word in allowed)
            if fit is None:
                rejected += 1
            else:
                accepted += 1
                self.assertEqual([bit_at(fit.products, x) for x in points], bits)
                self.assertEqual(fit.completion()[0], sum(bits))
        self.assertGreater(min(accepted, rejected), 0)

    def test_ordinary_anf_without_field_or_chart(self):
        for s in range(4):
            for word in range(1 << (1 << s)):
                bits = [(word >> x) & 1 for x in range(1 << s)]
                anf = bits.copy()
                for i in range(s):
                    for x in range(1 << s):
                        if x & (1 << i):
                            anf[x] ^= anf[x ^ (1 << i)]
                terms = [m for m, b in enumerate(anf) if b]
                fit = pairs.factor_binary_pair(s, [*terms, 0, 0])
                # In three dimensions up to two flats do not realize every table.
                if fit is not None:
                    self.assertEqual([bit_at(fit.products, x) for x in range(1 << s)], bits)
                else:
                    flats = pairs._affine_flats(s)
                    self.assertFalse(any(word ^ v in flats for v in flats))
        rng = Random(60659)
        for s in (4, 6, 9):
            chart = chart_for(s)
            monomials = [sum(1 << j for j in t) for d in range(4) for t in combinations(range(s), d)]
            for _ in range(60):
                terms = rng.sample(monomials, rng.randrange(min(len(monomials), 25)))
                trace, c, _ = chart.convert(terms)
                a, b = chart.factor_pair(trace, c), pairs.factor_binary_pair(s, terms)
                self.assertEqual(a is None, b is None)
                if b is not None:
                    self.assertEqual(a.cubic_support, b.cubic_support)
                    self.assertEqual(len(a.masks), len(b.masks))
                    self.assertEqual(a.completion()[0], b.completion()[0])
                    for x in range(1 << s):
                        self.assertEqual(bit_at(b.products, x), sum((x & m) == m for m in terms) % 2)
        for terms in ([-1], [1 << 8], [15]):
            with self.assertRaises(ValueError):
                pairs.factor_binary_pair(8, terms)

    def test_partial_assignments_and_equivalent_short_words(self):
        s = 6
        chart = chart_for(s)
        fixtures = [(), (((), 0),), (((3, 5, 8), 3), ((3, 5, 16), 6)),
                    (((1, 2, 4), 7), ((1, 8, 16), 2)), (((1, 2, 4), 3), ((8, 16, 32), 6))]
        for recipe in fixtures:
            bits = [bit_at(recipe, x) for x in range(1 << s)]
            trace, c = truth_to_trace(chart, bits)
            trace[0, 2, 4] = trace.get((0, 2, 4), 0) ^ 1 ^ 4
            trace[0, 3] = trace.get((0, 3), 0) ^ 1 ^ 8
            fit = chart.factor_pair(trace, c)
            self.assertIsNotNone(fit)
            proposal = pairs.propose_products(chart, lambda key: trace.get(key, 0))
            self.assertEqual(len(proposal[0]), fit.cubic_support)
            for digits in product(range(3), repeat=s):
                fixed = sum(1 << i for i, d in enumerate(digits) if d)
                values = sum(1 << i for i, d in enumerate(digits) if d == 2)
                witnesses = [x for x, b in enumerate(bits) if b and x & fixed == values]
                count, label = fit.completion(fixed, values)
                self.assertEqual(count, len(witnesses))
                self.assertTrue(label in witnesses if count else label is None)
        with self.assertRaises(ValueError):
            fit.completion(1, 2)
        with self.assertRaises(ValueError):
            chart.factor_pair({}, 2)

    def test_rank_six_does_not_imply_two_products(self):
        chart = chart_for(7)
        # Six-direction tangent trivector, and a disjoint pair with an extra independent linear term.
        for terms in ([1|2|8, 1|4|16, 2|4|32], [7, 56, 64]):
            trace, c, _ = chart.convert(terms)
            self.assertIsNone(chart.factor_pair(trace, c))
        # Three disjoint triples need nine directions.
        chart = chart_for(9)
        trace, c, _ = chart.convert([7, 56, 448])
        self.assertIsNone(chart.factor_pair(trace, c))

    def test_two_disjoint_windows_and_changed_coefficients(self):
        s = 59
        chart = chart_for(s)
        trace, c, _ = chart.convert([7, 56])
        windows = []
        proposals = []
        for step in (1, 8):
            calls = []
            def read(key):
                self.assertNotIn(key, calls)
                calls.append(key)
                self.assertLessEqual(len(calls), 15)
                return trace.get(key, 0)
            proposals.append(pairs.propose_products(chart, read, step=step))
            windows.append(set(calls))
        self.assertEqual(proposals[0], proposals[1])
        self.assertEqual(proposals[0][0], tuple(1 << i for i in range(6)))
        self.assertEqual(proposals[0][2], 15)
        self.assertTrue(windows[0].isdisjoint(windows[1]))
        late = next((0, a, b) for a, b, _, _ in orbit_partition(s, ())
                    if all((0, a, b) not in w for w in windows))
        for key in (late, *[min(w) for w in windows]):
            bad = dict(trace)
            bad[key] = bad.get(key, 0) ^ 1
            self.assertIsNone(chart.factor_pair(bad, c))
        # Corrupt only the tail, leaving the true top unchanged.
        bad = dict(trace)
        extra = chart.product_trace((1 << 6, 1 << 7))
        self.assertIsNone(chart.factor_pair(binary.combine([*bad.items(), *extra.items()]), c))
