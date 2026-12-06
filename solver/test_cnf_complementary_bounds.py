import unittest
from collections import Counter

from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import discover, layer_route, lift, physical_normalize, replay
from experiments.measure_cnf_one_type_repair import oracle, presentation


def four_types(required, repeat):
    a, b = 20, 21
    assignments = [(a, b), (-a, -b), (a, -b), (-a, b)]
    if repeat:
        assignments.append((a, b))
    raw = []
    for i, demands in enumerate(assignments):
        table = tuple(range(3*i+1, 3*i+4))
        raw.append(table if i in required else tuple(-s for s in table))
        raw.extend((-s, t) for s in table for t in demands)
    return raw


class ComplementaryBoundsTests(unittest.TestCase):
    def test_strong_models_and_weak_refutations(self):
        seen = set()
        for mask in range(32):
            required = {i for i in range(5) if mask & (1 << i)}
            for shuffle in (None, 42):
                raw, _ = presentation(four_types(required, True), shuffle)
                cnf = physical_normalize(raw, Counter())
                cert = discover(cnf, Counter(), templates=True)
                self.assertEqual(len(cert['excluded_ports']), 6)
                self.assertIsNone(discover(cnf, Counter(), repair=True))
                layer = replay(cnf, cert, Counter(), templates=True)
                truth = oracle(raw)
                strong, weak = oracle(layer.strong), oracle(layer.weak)
                self.assertLessEqual(strong, truth)
                self.assertLessEqual(truth, weak)
                seen.add((strong, weak))
                bit = cert['groups'][0][0][0]
                for value in (False, True):
                    if holds(layer.strong, {bit: value}):
                        self.assertTrue(holds(raw, lift(layer, {bit: value}, Counter())))
        self.assertEqual(seen, {(False, False), (False, True), (True, True)})

    def test_equal_frequency_declines_under_signed_renaming(self):
        for shuffle in (None, 42):
            raw, _ = presentation(four_types({0}, False), shuffle)
            work = Counter()
            self.assertIsNone(discover(physical_normalize(raw, work), work, templates=True))
            self.assertEqual(work['template_ties'], 1)

    def test_inconclusive_bounds_and_ties_preserve_previous_decisions(self):
        for required, repeat, truth in (({0}, False, True), ({2, 3}, True, False)):
            raw = four_types(required, repeat)
            self.assertEqual(layer_route(raw, Counter(), repair=True)[0], truth)
            work = Counter()
            answer, model = layer_route(raw, work, templates=True)
            self.assertEqual(answer, truth)
            if truth:
                self.assertTrue(holds(raw, model))
                self.assertEqual(work['template_ties'], 1)
            else:
                self.assertEqual(work['previous_fallbacks'], 1)

    def test_replay_checks_template_and_exclusions(self):
        raw = four_types({0}, True)
        # A partial demand provides a genuine port that cannot witness a full assignment.
        raw.remove((-3, 21))
        cnf = physical_normalize(raw, Counter())
        cert = discover(cnf, Counter(), templates=True)
        for override in ({'template_ports': []}, {'template_ports': [None]},
                         {'template_ports': [True]}, {'template_ports': [3]},
                         {'template_ports': [7]}, {'excluded_ports': cert['excluded_ports'][:-1]}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                replay(cnf, cert | override, Counter(), templates=True)
        with self.assertRaises(ValueError):
            replay(cnf, cert, Counter(), repair=True)
