from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work, _LimitReached
from experiments.cnf_cubic_marked_decoder import (
    MarkedDecoder, marked_letters, recover_marked_slice, zero_slice,
)
from experiments.cnf_cubic_tile_algebra import trace_polynomial


class MarkedDecoderTests(TestCase):
    def test_recover_from_signed_slices_and_independent_formal_probes(self):
        for size in range(5):
            for suffix in product((0, 1), repeat=size):
                letters = marked_letters(suffix)
                polynomial, _ = trace_polynomial(letters, Work(None))
                decoder = MarkedDecoder(size, Work(None))
                for sign in (-1, 1):
                    coefficients = zero_slice(letters, sign, Work(None))
                    for probe in decoder.probes:
                        self.assertEqual(
                            probe.slice(coefficients, len(letters), sign, decoder.modulus, Work(None)),
                            probe.formal(polynomial, len(letters), decoder.modulus, Work(None)),
                        )
                    decoded = recover_marked_slice(coefficients, Work(None))
                    self.assertEqual((decoded.sign, decoded.suffix), (sign, suffix))

    def test_nested_roots_and_exact_verification(self):
        suffix = (1, 1, 0)
        coefficients = zero_slice(marked_letters(suffix), 1, Work(None))
        result = recover_marked_slice(coefficients, Work(None))
        self.assertEqual(result.roots, ((0, 1, 1, 0), (0, 1), (0,)))
        decoder = MarkedDecoder(len(suffix), Work(None))
        changed = dict(coefficients)
        changed[2, 2] += decoder.modulus
        for probe in decoder.probes:
            self.assertEqual(
                probe.slice(coefficients, 16, 1, decoder.modulus, Work(None)),
                probe.slice(changed, 16, 1, decoder.modulus, Work(None)),
            )
        self.assertIsNone(recover_marked_slice(changed, Work(None)))

    def test_exact_slice_budget_includes_verification(self):
        suffix = (0, 0, 1, 0, 1, 1, 1)
        coefficients = zero_slice(marked_letters(suffix), -1, Work(None))
        work = Work(None)
        self.assertEqual(recover_marked_slice(coefficients, work).suffix, suffix)
        self.assertEqual(recover_marked_slice(coefficients, Work(work.steps)).suffix, suffix)
        with self.assertRaises(_LimitReached):
            recover_marked_slice(coefficients, Work(work.steps-1))

    def test_unmarked_collision_and_out_of_family_boundaries(self):
        left, right = (tuple(map(int, word)) for word in ('000100011011', '000100111001'))
        for sign in (-1, 1):
            a = zero_slice(left, sign, Work(None))
            self.assertEqual(a, zero_slice(right, sign, Work(None)))
            self.assertIsNone(recover_marked_slice(a, Work(None)))
        self.assertIsNone(recover_marked_slice({}, Work(None)))
        self.assertIsNone(recover_marked_slice({(10**12, 0): 1}, Work(None)))
        self.assertIsNone(recover_marked_slice({(2, 1, 0): 1}, Work(None)))
        self.assertIsNone(recover_marked_slice({('x', 0): 1}, Work(None)))
