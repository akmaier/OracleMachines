from itertools import product
from random import Random
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_anf, count_products
from experiments.cnf_palette_trace_pairs import factor_binary_pair


def truth(width, blocks, constant):
    bits = []
    for label in range(1 << width):
        value = constant
        for rows, target in blocks:
            value ^= all((row & label).bit_count() % 2 == (target >> i) & 1
                         for i, row in enumerate(rows))
        bits.append(value)
    return bits


def truth_to_anf(bits, width):
    coefficients = bits.copy()
    for i in range(width):
        for mask in range(1 << width):
            if mask & (1 << i):
                coefficients[mask] ^= coefficients[mask ^ (1 << i)]
    return [mask for mask, value in enumerate(coefficients) if value]


class CubicBlockCounts(TestCase):
    def test_all_partial_assignments(self):
        rng = Random(124504)
        routes = set()
        for width in range(7):
            for block_count in (0, 1, 2, 4, 7):
                blocks = []
                for _ in range(block_count):
                    rows = tuple(rng.randrange(1 << width) for _ in range(rng.randrange(4)))
                    blocks.append((rows, rng.randrange(1 << len(rows))))
                constant = rng.randrange(2)
                bits = truth(width, blocks, constant)
                terms = truth_to_anf(bits, width)
                for digits in product(range(3), repeat=width):
                    fixed = sum(1 << i for i, d in enumerate(digits) if d)
                    values = sum(1 << i for i, d in enumerate(digits) if d == 2)
                    expected = sum(b for x, b in enumerate(bits) if x & fixed == values)
                    result = count_products(width, blocks, fixed, values, constant=constant)
                    routes.add(result.route)
                    self.assertEqual(result.count, expected)
                    self.assertEqual(count_anf(width, [*terms, 0, 0], fixed, values).count, expected)
        self.assertTrue({"characters", "image"} <= routes)

    def test_shared_noncoordinate_parity_and_affine_signs(self):
        # 3 is in each block span, including the last one through 9 ^ 10.
        blocks = [((3, 4), 1), ((3, 16), 0), ((9, 10), 3), ((32,), 1)]
        for constant in (0, 1):
            bits = truth(6, blocks, constant)
            for fixed in range(64):
                values = fixed & 27
                expected = sum(b for x, b in enumerate(bits) if x & fixed == values)
                result = count_products(6, blocks, fixed, values, constant=constant)
                self.assertEqual(result.count, expected)
                if fixed == 0:
                    self.assertEqual((result.separator, result.states_visited), (3, 2))
                    self.assertEqual(count_products(6, blocks, max_states=1).states_visited, 0)

    def test_hidden_factors_extracted_by_existing_solver(self):
        blocks = [((3, 5, 9), 2), ((24, 48, 32), 5)]
        bits = truth(6, blocks, 0)
        fit = factor_binary_pair(6, truth_to_anf(bits, 6))
        self.assertIsNotNone(fit)
        for fixed in range(64):
            values = fixed & 37
            expected, label = fit.completion(fixed, values)
            self.assertEqual(count_products(6, fit.products, fixed, values).count, expected)
            if expected:
                self.assertEqual(bits[label], 1)
                self.assertEqual(label & fixed, values)

    def test_coupling_and_state_budget(self):
        blocks = [((1, 2, 4), 7), ((9, 16, 32), 7)]
        result = count_products(6, blocks, fixed=8, max_states=1)
        self.assertIsNone(result.count)
        self.assertEqual((result.coupling_rank, result.states_needed, result.states_visited), (1, 2, 0))
        self.assertEqual(count_products(6, blocks, fixed=8, max_states=2).count, 6)
        # Pinning conflicting equations kills the second block before computing the interface.
        bad = ((8, 8), 1)
        self.assertEqual(count_products(6, [blocks[0], bad], fixed=8).count, 4)
        self.assertEqual(count_products(0, [((), 0)]).count, 1)
        self.assertEqual(count_products(0, []).count, 0)
        self.assertEqual(count_products(400, [((1, 2, 4), 7)]).count, 1 << 397)

    def test_invalid_queries(self):
        for args in ((2, [((4,), 0)]), (2, [((1,), 2)]), (2, [((1,) * 4, 1)]),
                     (2, [], 4, 0), (2, [], 0, 1), (-1, [])):
            with self.assertRaises(ValueError):
                count_products(*args)
        with self.assertRaises(ValueError):
            count_products(1, [], max_states=-1)
        for terms in ([-1], [16], [15]):
            with self.assertRaises(ValueError):
                count_anf(4, terms)
