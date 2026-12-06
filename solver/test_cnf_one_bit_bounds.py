import unittest
from collections import Counter, defaultdict
from copy import deepcopy
from itertools import product
from random import Random

from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import bounds_from_demands, discover, lift, one_bit_bounds, physical_normalize, replay
from experiments.measure_cnf_one_bit_bounds import bounded, crown, raw_example, repeated_layer


class OneBitBoundsTests(unittest.TestCase):
    def test_compressed_types_against_explicit_graph(self):
        rng = Random(43011)
        accepted = declined = 0
        for _ in range(160):
            ports = defaultdict(list)
            wants = {}
            graph = {}
            for v in range(1, 13):
                s = v if rng.getrandbits(1) else -v
                ts = {side*t for t in (15, 16, 17) if (side := rng.choice((-1, 0, 1)))}
                wants[s] = ts | {18}
                graph[s] = set()
                for t in wants[s]:
                    ports[t].append(s)
            for s, ts in wants.items():
                graph[s].update(q for q, other in wants.items() if any(-t in other for t in ts))
            expected = one_bit_bounds(graph)
            actual = bounds_from_demands([15, 16, 17, 18], ports, Counter())
            self.assertEqual(expected, actual)
            if actual is None:
                declined += 1
            else:
                accepted += 1
        self.assertGreater(min(accepted, declined), 0)

    def test_checked_implications_on_raw_assignments(self):
        rng = Random(7119)
        for _ in range(100):
            ports = [v if rng.randrange(2) else -v for v in range(1, 7)]
            # Each variable takes one orientation per side, even after signed presentation.
            signs = {v: rng.choice((-1, 1)) for v in (7, 8, 9)}
            links = []
            for s in ports:
                polarity = rng.choice((-1, 1))
                bits = rng.sample((7, 8, 9), rng.randint(1, 3))
                links.extend((-s, polarity*v*signs[v]) for v in bits)
            rows = [tuple(ports[:3]), tuple(ports[3:])]
            raw = rows + links
            work = Counter()
            cnf = physical_normalize(raw, work)
            cert = discover(cnf, work, bounds=True)
            layer = replay(cnf, cert, work, bounds=True)
            targets = sorted({abs(c[1]) for c in links})
            representatives = {ids[0] for ids, _ in cert['groups']}
            weak_models = []
            for bits in product((False, True), repeat=len(representatives)):
                vals = dict(zip(sorted(representatives), bits))
                if holds(layer.strong, vals):
                    self.assertTrue(holds(raw, lift(layer, vals, work)))
                if holds(layer.weak, vals):
                    weak_models.append(vals)
            # Fix the complete boundary. A real feasible choice must also extend
            # to some weak bit assignment respecting each enabled inner side.
            for bits in product((False, True), repeat=6):
                boundary = dict(enumerate(bits, 1))
                if not holds(rows, boundary):
                    continue
                actual = any(holds(links, boundary | dict(zip(targets, tbits)))
                             for tbits in product((False, True), repeat=len(targets)))
                if actual:
                    def allows(vals):
                        for ids, (_, (left, right)) in cert['groups']:
                            forbidden = right if vals[ids[0]] else left
                            if any(boundary[abs(s)] == (s > 0) for s in forbidden):
                                return False
                        return True
                    self.assertTrue(any(allows(vals) for vals in weak_models))

    def test_forged_boundaries_and_wrong_certificate_type(self):
        raw = physical_normalize(crown(True), Counter())
        work = Counter()
        cert = discover(raw, work, bounds=True)
        with self.assertRaises(ValueError):
            replay(raw, cert, work)
        bad = deepcopy(cert)
        del bad['groups'][0][1][0][0][0]
        with self.assertRaisesRegex(ValueError, 'omits a conflict'):
            replay(raw, bad, work, bounds=True)
        bad = deepcopy(cert)
        left, right = bad['groups'][0][1][0]
        # Ports 1 and 10 are opposite members of a missing matched edge.
        a, b = (1, 10) if 1 in left else (10, 1)
        self.assertIn(b, right)
        bad['groups'][0][1][1] = ([a], [b])
        with self.assertRaisesRegex(ValueError, 'invents a conflict'):
            replay(raw, bad, work, bounds=True)

    def test_exact_fallback_and_recursion(self):
        raw = [(1, 2, 3), (4, 5, 6), (-7, -8, -9), (-10, -11, -12)]
        for s in range(1, 13):
            raw.append((-s, (15, -15, 16, -16)[(s-1)//3]))
            raw.append((-s, 17))
        work = Counter()
        self.assertEqual(bounded(raw, work), (False, None))
        self.assertEqual(work['previous_fallbacks'], 1)
        self.assertGreater(work['two_center_groups'], 0)
        raw = repeated_layer(repeated_layer([(1,)]))
        raw.append((90211, -90211))
        work = Counter()
        a, m = bounded((iter(c) for c in raw), work)
        self.assertTrue(a)
        self.assertTrue(holds(raw, m))
        self.assertEqual(set(m), {abs(l) for c in raw for l in c})
        self.assertEqual(work['bound_strong_layers'], 2)

    def test_previous_obstructions_and_empty_input(self):
        for sat in (True, False):
            work = Counter()
            answer, model = bounded(raw_example(sat), work)
            self.assertEqual(answer, sat)
            self.assertGreater(work['bound_groups'], 0)
            self.assertFalse(work['previous_fallbacks'])
            if sat:
                self.assertTrue(holds(raw_example(sat), model))
        self.assertEqual(bounded([], Counter()), (True, {}))
        self.assertEqual(bounded([()], Counter()), (False, None))
