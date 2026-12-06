import unittest
from collections import Counter
from itertools import product
from random import Random

from experiments.cnf_residual_dag import holds
from experiments.cnf_selector_projection import (
    binary_twins, lift_model, physical_normalize, project_kernel, replay_step, selector_blocks, selector_route)
from experiments.measure_cnf_binary_block_join import presentation


class SelectorProjectionTests(unittest.TestCase):
    def check_projection(self, raw):
        source = physical_normalize(raw, Counter())
        kernel, steps = project_kernel(source, Counter())
        names = sorted({abs(l) for c in raw for l in c})
        deleted = set()
        for kind, recipe in steps:
            if kind == 'selectors':
                deleted.update(abs(s) for _, wiring in recipe for s, _ in wiring)
            else:
                deleted.update(recipe)
        remaining = sorted(set(names) - deleted)
        possible = set()
        for bits in product((False, True), repeat=len(names)):
            model = dict(zip(names, bits))
            if holds(raw, model):
                possible.add(tuple(model[v] for v in remaining))
        for bits in product((False, True), repeat=len(remaining)):
            boundary = dict(zip(remaining, bits))
            self.assertEqual(holds(kernel, boundary), bits in possible)
            if bits in possible:
                model = lift_model(raw, boundary, steps, Counter())
                self.assertTrue(holds(raw, model))
                self.assertEqual([model[v] for v in remaining], list(bits))

    def test_partial_tables_and_all_boundary_rows(self):
        scope = list(product((1, -1), (2, -2), (3, -3)))
        links = [(-1, 4), (-2, -5), (-3, 6)]
        for mask in range(256):
            raw = links + [c for i, c in enumerate(scope) if mask & (1 << i)]
            source, _ = presentation(raw, 137)
            self.check_projection(source)
        self.assertIsNotNone(selector_blocks([*links, (-1, 2, 3)], Counter()))
        self.assertIsNone(selector_blocks([*links, (1, 2, 3), (-1, 2, 3)], Counter()))

    def test_proper_containment_and_incomparable_tails(self):
        wide = [(1, 2, 3)]
        links = [(-1, 4), (-2, -4), (-1, -5), (-2, 5), (3, -5)]
        raw = wide + links
        self.assertIsNone(binary_twins(raw, Counter(), dominance=False))
        _, (_, aliases) = binary_twins(raw, Counter())
        self.assertEqual(aliases, {4: -5})
        self.assertIsNone(binary_twins(wide + [*links, (-3, -4)], Counter()))
        self.check_projection(raw)

    def test_replay_rejects_unsound_rewrites(self):
        cnf = [(1, 2, 3), (-1, 2, 3), (-1, 4), (-2, 5), (-3, 6)]
        wiring = [(1, 4), (2, 5), (3, 6)]
        for step in (('twins', {4: 5}), ('columns', {1: True}),
                     ('selectors', [(True, wiring)]), ('selectors', [(False, wiring)])):
            with self.subTest(step=step), self.assertRaises(ValueError):
                replay_step(cnf, step, Counter())

    def test_equal_degrees_admit_neither_signed_identification(self):
        # 7 and 8 share two tails and have the same counts at each polarity.
        raw = [(1, 2, 3), (4, 5, 6), (-5, 7), (-5, 8), (-6, -7), (-6, -8),
               (-1, 7), (-2, 8), (-3, -7), (-4, -8)]
        self.assertIsNone(binary_twins(raw, Counter()))
        for true_boundary, forced in (({1, 4}, (True, False)), ({1, 5}, (True, True))):
            boundary = {v: v in true_boundary for v in range(1, 7)}
            rows = [bits for bits in product((False, True), repeat=2)
                    if holds(raw, boundary | dict(zip((7, 8), bits)))]
            self.assertEqual(rows, [forced])
        self.check_projection(raw)

    def test_shared_or_conflicting_target_recovers_labels(self):
        raw = [(1, 2, 3), (-1, 12), (-2, -12), (-3, 15), (99, -99)]
        answer, model = selector_route((iter(c) for c in raw), Counter())
        self.assertTrue(answer and holds(raw, model))
        self.assertEqual(set(model), {1, 2, 3, 12, 15, 99})
        self.check_projection(raw)
        self.assertEqual(selector_route([()], Counter()), (False, None))
        self.assertEqual(selector_route([], Counter()), (True, {}))

    def test_arbitrary_formulas_and_paired_columns(self):
        rng = Random(606121)
        for _ in range(600):
            raw = [tuple(v if rng.randrange(2) else -v for v in rng.sample(range(1, 7), rng.randint(1, 4)))
                   for _ in range(rng.randint(1, 10))]
            self.check_projection(raw)
        # Aligned occurrences of 4 and -8 can be satisfied by opposite values.
        self.check_projection([(4, -8, 1), (-4, 8, 2), (-1,), (-2,)])
