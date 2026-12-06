import unittest
from collections import Counter
from itertools import product
from random import Random
from unittest.mock import patch

from experiments.cnf_conflict_centers import center_sides, discover_centers
from experiments.cnf_residual_dag import holds
from experiments.cnf_selector_projection import lift_model, physical_normalize, replay_step, selector_route
from experiments.measure_cnf_conflict_centers import CUBE, damaged_copy, example, missing_pair_copy


class ConflictCenterTests(unittest.TestCase):
    def test_exact_projection_on_signed_partial_requirements(self):
        rng = Random(6060436)
        accept = decline = 0
        for _ in range(160):
            ports = [v if rng.randrange(2) else -v for v in range(1, 5)]
            # Two common requirements keep the private incidence group connected.
            links = [(s, v) for s in ports for v in (6, 7)]
            for s in ports:
                for v in (8, 9):
                    val = rng.choice((-v, 0, v))
                    if val:
                        links.append((s, val))
            raw = [(*ports, 5), *((-s, t) for s, t in links)]
            cnf = physical_normalize(raw, Counter())
            candidate = discover_centers(cnf, Counter())
            if candidate is None:
                decline += 1
                continue
            accept += 1
            child, step = candidate
            self.assertEqual(replay_step(cnf, step, Counter()), child)
            for values in product((False, True), repeat=5):
                boundary = dict(enumerate(values, 1))
                feasible = any(holds(raw, boundary | dict(zip(range(6, 10), bits)))
                               for bits in product((False, True), repeat=4))
                models = [boundary | {6: b} for b in (False, True) if holds(child, boundary | {6: b})]
                self.assertEqual(feasible, bool(models))
                for model in models:
                    lifted = lift_model(raw, model, [step], Counter())
                    self.assertTrue(holds(raw, lifted))
                    self.assertEqual(boundary, {v: lifted[v] for v in boundary})
        self.assertGreater(min(accept, decline), 0)

    def test_certificate_rejects_missing_edge_and_private_uses(self):
        # p1 and p2 conflict with q2, but only p1 conflicts with q1.
        links = [(1, 6), (2, 7), (3, -6), (4, -6), (4, -7)]
        raw = [(1, 2, 3, 4, 5), *((-s, t) for s, t in links)]
        self.assertIsNone(discover_centers(raw, Counter()))
        forged = ('centers', [([6, 7], [1, 2], [3, 4], links)])
        with self.assertRaises(ValueError):
            replay_step(raw, forged, Counter())
        witness = {1: False, 2: True, 3: True, 4: False, 5: False, 6: False, 7: True}
        self.assertTrue(holds(raw, witness))
        self.assertFalse(any(holds([(-2, 10), (-3, -10)], witness | {10: b}) for b in (False, True)))

        raw.append((-2, 6))
        child, step = discover_centers(raw, Counter())
        self.assertEqual(child, replay_step(raw, step, Counter()))
        for extra in ((6,), (6, 7), (6, 9, 10)):
            with self.assertRaises(ValueError):
                replay_step(raw + [extra], step, Counter())
        with self.assertRaises(ValueError):
            replay_step(raw[:-1], step, Counter())

    def test_opposite_activations_and_impossible_singleton(self):
        self.assertIsNone(center_sides([(1, 6), (-1, 7)], Counter()))
        self.assertIsNone(center_sides([(1, 6), (1, -6)], Counter()))
        self.assertEqual(center_sides([(-2, 6), (3, -7)], Counter()), ((), ()))

    def test_normal_entry_points_and_source_models(self):
        for sat in (True, False):
            raw = example(sat)
            answer, model = selector_route((iter(c) for c in raw), Counter(), conflicts=True)
            self.assertEqual(answer, sat)
            if sat:
                self.assertTrue(holds(raw, model))
                self.assertEqual(set(model), {abs(l) for c in raw for l in c})
        self.assertIsNone(discover_centers(missing_pair_copy(CUBE), Counter()))
        self.assertIsNotNone(discover_centers(damaged_copy(CUBE), Counter()))
        self.assertEqual(selector_route([], Counter(), conflicts=True), (True, {}))
        self.assertEqual(selector_route([()], Counter(), conflicts=True), (False, None))

    def test_inconclusive_changed_kernel_retries_previous_route(self):
        source = tuple(map(tuple, example(True)))
        _, witness = selector_route(source, Counter(), conflicts=True)
        seen = []

        def terminal(raw, work):
            seen.append(tuple(map(tuple, raw)))
            return (True, witness) if seen[-1] == source else (None, None)

        with patch('experiments.cnf_selector_projection.elimination_route', terminal):
            self.assertEqual(selector_route(source, Counter(), conflicts=True), (True, witness))
        self.assertNotEqual(seen[0], source)
        self.assertEqual(seen[-1], source)
