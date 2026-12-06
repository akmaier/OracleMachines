import unittest
from collections import Counter
from itertools import product
from random import Random

from experiments.cnf_occurrence_elimination import (
    check_batch, elimination_route, lift_batch_model, occurrence_kernel, physical_normalize)
from experiments.cnf_residual_dag import holds
from experiments.measure_cnf_occurrence_elimination import audit_batch


class OccurrenceEliminationTests(unittest.TestCase):
    def test_projection_and_lift_for_every_boundary_assignment(self):
        # Oppositely signed occurrence variables can share the same target.
        raw = [(-7, -13), (11, -13), (7, -11, 17), (7, 17), (23, -17)]
        source = physical_normalize(raw, Counter())
        choices = {7: (7, -13), 11: (-11, -13), 23: (23, None)}
        kernel = check_batch(source, choices, Counter())
        for bits in product((False, True), repeat=2):
            boundary = dict(zip((13, 17), bits))
            expected = any(holds(source, boundary | dict(zip(choices, extra)))
                           for extra in product((False, True), repeat=len(choices)))
            self.assertEqual(holds(kernel, boundary), expected)
            if expected:
                lifted = lift_batch_model(raw, boundary, [choices], Counter())
                self.assertEqual([lifted[13], lifted[17]], list(bits))
        audit_batch(source, [choices])

    def test_small_random_formulas_preserve_every_projected_assignment(self):
        rng = Random(6012)
        for _ in range(500):
            raw = [tuple(v if rng.randrange(2) else -v
                         for v in rng.sample(range(1, 6), rng.randint(1, 4)))
                   for _ in range(rng.randint(1, 9))]
            source = physical_normalize(raw, Counter())
            kernel, steps = occurrence_kernel(source, Counter())
            audit_batch(source, steps)
            names = sorted({abs(l) for c in raw for l in c})
            remaining = sorted({abs(l) for c in kernel for l in c})
            possible = set()
            for bits in product((False, True), repeat=len(names)):
                model = dict(zip(names, bits))
                if holds(raw, model):
                    possible.add(tuple(model[v] for v in remaining))
            for bits in product((False, True), repeat=len(remaining)):
                boundary = dict(zip(remaining, bits))
                self.assertEqual(holds(kernel, boundary), bits in possible)
                if bits in possible:
                    model = lift_batch_model(raw, boundary, steps, Counter())
                    self.assertTrue(holds(raw, model))

    def test_invalid_certificates_are_rejected(self):
        raw = [(-1, 2), (1, 3, 4)]
        for choices in ({1: (1, -2)}, {1: (1, None)}, {1: (1, 2), 2: (2, None)},
                        {9: (9, None)}, {True: (1, 2)}, {1: (True, 2)}):
            with self.subTest(choices=choices), self.assertRaises(ValueError):
                check_batch(raw, choices, Counter())
        with self.assertRaises(ValueError):
            check_batch([*raw, (-1, 3)], {1: (1, 2)}, Counter())

    def test_paths_reconstruct_absent_targets_and_tautology_labels(self):
        raw = [(-19, 7), (-7, -31), (19, 5, 11), (19, 5, 11), (101, -101)]
        kernel, steps = occurrence_kernel(physical_normalize(raw, Counter()), Counter())
        self.assertEqual(kernel, ())
        self.assertGreaterEqual(len(steps), 2)
        answer, model = elimination_route((iter(c) for c in raw), Counter())
        self.assertTrue(answer and holds(raw, model))
        self.assertEqual(set(model), {5, 7, 11, 19, 31, 101})

    def test_normalization_and_unsat_endpoints(self):
        self.assertEqual(elimination_route([], Counter()), (True, {}))
        self.assertEqual(elimination_route([(), (1,)], Counter()), (False, None))
        raw = [(-1, 2), (1,), (-2,)]
        self.assertEqual(elimination_route(raw, Counter()), (False, None))
