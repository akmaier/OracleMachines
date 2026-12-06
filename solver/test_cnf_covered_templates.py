import unittest
from collections import Counter
from itertools import combinations, product

from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import covering_supports, discover, layer_route, physical_normalize, replay
from experiments.measure_cnf_complementary_bounds import redundant_coordinate
from solver.test_cnf_complementary_bounds import four_types


class CoveredTemplateTests(unittest.TestCase):
    def test_support_criterion_exhaustive_on_three_types_and_three_bits(self):
        types = [frozenset(s*(j+1) for j, s in enumerate(signs) if s)
                 for signs in product((-1, 0, 1), repeat=3) if any(signs)]

        def clashes(a, b):
            return any(-lit in b for lit in a)

        for demands in combinations(types, 3):
            masks = [(sum(1 << (l-1) for l in d if l > 0),
                      sum(1 << (-l-1) for l in d if l < 0)) for d in demands]
            scopes = {p | n for p, n in masks}
            preserving = set()
            for scope in range(1, 8):
                projected = [frozenset(l for l in d if scope & (1 << (abs(l)-1))) for d in demands]
                if all(clashes(demands[i], demands[j]) == clashes(projected[i], projected[j])
                       for i, j in combinations(range(3), 2)):
                    preserving.add(scope)
            actual = covering_supports(masks, Counter())
            self.assertEqual(actual, preserving & scopes)
            self.assertEqual(bool(actual), any(s & original == s for s in preserving for original in scopes))

    def test_replay_rejects_lost_clash_before_accepting_exclusions(self):
        raw = redundant_coordinate([], split=True)
        work = Counter()
        cnf = physical_normalize(raw, work)
        cert = discover(cnf, work, covered=True)
        layer = replay(cnf, cert, work, covered=True)
        self.assertEqual(work['covered_omitted_coordinates'], 1)
        witnesses = list(cert['template_ports'])
        index = next(i for i, port in enumerate(witnesses) if port is not None)
        ids = set(cert['groups'][index][0])
        ports = {s: set(ts) for s, ts in layer.demands.items() if abs(ts[0]) in ids}
        for port, demands in ports.items():
            scope = {abs(l) for l in demands}
            if any(a & {-l for l in b} and not any(abs(l) in scope and -l in b for l in a)
                   for a, b in combinations(ports.values(), 2)):
                witnesses[index] = port
                break
        else:
            self.fail('Expected a partial port that hides a conflict')
        with self.assertRaisesRegex(ValueError, 'hides a source conflict'):
            replay(cnf, cert | {'template_ports': witnesses}, work, covered=True)
        with self.assertRaisesRegex(ValueError, 'mode'):
            replay(cnf, cert, work, templates=True)

    def test_lift_restores_a_required_omitted_coordinate(self):
        for sat in (True, False):
            raw = four_types(set(), True)
            for table, demands, required in (((30, 31, 32), (20, 22), True),
                                             ((33, 34, 35), (-20, -22), not sat)):
                raw.append(table if required else tuple(-s for s in table))
                raw.extend((-s, t) for s in table for t in demands)
            work = Counter()
            answer, model = layer_route(raw, work, covered=True)
            self.assertEqual(work['covered_omitted_coordinates'], 1)
            self.assertEqual(answer, sat)
            if sat:
                self.assertTrue(model[22])
                self.assertTrue(holds(raw, model))
