import unittest
from collections import Counter
from copy import deepcopy
from itertools import product
from random import Random
from unittest.mock import patch

from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import discover, layer_route, lift, physical_normalize, replay, two_rectangles
from experiments.measure_cnf_two_centers import ambiguous, graph_census, repeat_layer


class TwoCenterTests(unittest.TestCase):
    def test_graph_class_and_odd_cycle(self):
        self.assertEqual(graph_census(), {'0': 1, '1': 105, '2': 1590, 'declined': 2400})
        self.assertIsNone(two_rectangles({1: {2, 3}, 2: {1, 3}, 3: {1, 2}}))

    def test_raw_relations_and_singleton_lifting(self):
        rng = Random(6218)
        checked = 0
        for _ in range(90):
            ports = [v if rng.randrange(2) else -v for v in range(1, 6)]
            links = []
            for s in ports:
                links.append((-s, 8))  # Keep the five ports in one incidence component.
                for v in (6, 7):
                    t = rng.choice((-v, 0, v))
                    if t:
                        links.append((-s, t))
            rows = [tuple(ports)] if rng.randrange(2) else [tuple(-s for s in ports)]
            raw = rows + links
            work = Counter()
            cnf = physical_normalize(raw, work)
            cert = discover(cnf, work)
            if cert is None:
                continue
            layer = replay(cnf, cert, work)
            checked += 1
            targets = sorted({abs(c[1]) for c in links})
            representatives = sorted({abs(t) for ts in layer.terms.values() for t in ts})
            bits = [dict(zip(representatives, opts)) for opts in product((False, True), repeat=len(representatives))]
            inner = [dict(zip(targets, opts)) for opts in product((False, True), repeat=len(targets))]
            for opts in product((False, True), repeat=len(ports)):
                boundary = dict(zip(range(1, 6), opts))
                before = any(holds(raw, boundary | tail) for tail in inner)
                enabled = [s for s in ports if boundary[abs(s)] == (s > 0)]
                after = holds(rows, boundary) and any(
                    all(assignment[abs(t)] == (t > 0) for s in enabled for t in layer.terms[s])
                    for assignment in bits)
                self.assertEqual(before, after)
            for assignment in bits:
                feasible = any(all(assignment[abs(t)] == (t > 0) for t in layer.terms[s]) for s in ports)
                if layer.certificate['blocks'][0][0] and not feasible:
                    with self.assertRaises(ValueError):
                        lift(layer, assignment, work)
                else:
                    self.assertTrue(holds(raw, lift(layer, assignment, work)))
        self.assertGreater(checked, 25)

    def test_forged_cover_and_table(self):
        raw = ambiguous(True)
        work = Counter()
        cnf = physical_normalize(raw, work)
        cert = discover(cnf, work)
        g = next(i for i, (_, edges) in enumerate(cert['groups']) if len(edges) == 2)
        for side in (0, 1):
            bad = deepcopy(cert)
            bad['groups'][g][1][0][side].clear()
            with self.assertRaises(ValueError):
                replay(cnf, bad, work)
        bad = deepcopy(cert)
        del bad['groups'][g][1][1]
        with self.assertRaises(ValueError):
            replay(cnf, bad, work)
        modified = physical_normalize([*raw, (-1, 2, 3)], work)
        self.assertIsNone(discover(modified, work))
        with self.assertRaises(ValueError):
            replay(modified, cert, work)
        # One enabling literal cannot require both signs of a private bit.
        self.assertIsNone(discover(physical_normalize([*raw, (-1, -10)], work), work))

    def test_inconclusive_bounds_and_fallback(self):
        for sat in (True, False):
            raw = ambiguous(sat)
            answer, model = layer_route(raw, Counter())
            self.assertEqual(answer, sat)
            if sat:
                self.assertTrue(holds(raw, model))
            with patch('experiments.cnf_two_center_router.selector_route', return_value=(None, None)):
                self.assertEqual(layer_route(raw, Counter()), (None, None))

    def test_refutation_from_the_weak_lane(self):
        raw = ambiguous(True)
        # An independent group with incompatible required ports makes both bounds
        # UNSAT, while the first group still makes the two kernels differ.
        raw.extend([(13, 14, 15), (16, 17, 18)])
        raw.extend((-s, 19 if s < 16 else -19) for s in range(13, 19))
        work = Counter()
        cnf = physical_normalize(raw, work)
        layer = replay(cnf, discover(cnf, work), work)
        self.assertNotEqual(layer.strong, layer.weak)
        self.assertFalse(any(holds(layer.weak, {10: x, 19: y})
                             for x, y in product((False, True), repeat=2)))
        # Exercise the route when the terminal only recognizes the weak kernel.
        def terminal(kernel, work, **kwargs):
            return (False, None) if kernel == layer.weak else (None, None)

        with patch('experiments.cnf_two_center_router.selector_route', terminal):
            self.assertEqual(layer_route(raw, work), (False, None))
        self.assertEqual(work['weak_layers'], 1)
        self.assertEqual(work['previous_fallbacks'], 0)

    def test_recursive_models_and_degenerate_inputs(self):
        raw = repeat_layer(repeat_layer([(1, -2, 3)]))
        raw.append((95173, -95173))
        work = Counter()
        answer, model = layer_route((iter(c) for c in raw), work)
        self.assertTrue(answer)
        self.assertTrue(holds(raw, model))
        self.assertEqual(set(model), {abs(l) for c in raw for l in c})
        self.assertEqual(work['strong_layers'], 2)
        self.assertEqual(layer_route([], Counter()), (True, {}))
        self.assertEqual(layer_route([()], Counter()), (False, None))
