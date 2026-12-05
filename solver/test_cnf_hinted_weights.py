import unittest
from collections import Counter
from itertools import product

from experiments.cnf_hinted_weights import component_model, first_model, quotient_model
from experiments.cnf_residual_dag import holds, restrict
from experiments.cnf_weight_hint_families import agreement, append_block
from experiments.measure_cnf_affine_overlap import signed_presentation


class HintedWeightTests(unittest.TestCase):
    def test_all_two_variable_inputs_including_empty_and_tautologies(self):
        clauses = [(), (5,), (-5,), (61,), (-61,), (5, 61), (-5, 61), (5, -61), (-5, -61)]
        for mask in range(1 << len(clauses)):
            raw = [c for i, c in enumerate(clauses) if mask & (1 << i)] + [(99, -99)]
            sat = any(holds(raw, {5: x, 61: y}) for x, y in product((False, True), repeat=2))
            for mode in ('hint', 'quotient', 'rotate'):
                model = first_model((iter(c) for c in raw), mode, Counter())
                if mode != 'rotate':
                    self.assertEqual(model is not None, sat)
                if model is not None:
                    self.assertTrue(holds(raw, model))
                    self.assertIn(99, model)

    def test_signed_lift_and_disappearing_labels(self):
        raw = agreement(7)
        raw += [(502, -502), (509, -509)]
        shuffled, mapping = signed_presentation(raw, 42)
        result = first_model(shuffled, 'quotient', Counter())
        self.assertIsNotNone(result)
        back = {v: result[abs(t)] != (t < 0) for v, t in mapping.items()}
        self.assertTrue(holds(raw, back))
        self.assertIsNone(first_model(shuffled, 'hint', Counter()))
        self.assertIsNone(quotient_model(raw, Counter()))
        self.assertIsNotNone(quotient_model(restrict(raw, {1: True}), Counter()))

    def test_one_hint_per_component(self):
        source = []
        for offset in (0, 6, 12):
            append_block(source, 6, offset)
        self.assertIsNone(first_model(source, 'quotient', Counter()))
        model = component_model((iter(c) for c in source), Counter())
        self.assertTrue(holds(source, model))
