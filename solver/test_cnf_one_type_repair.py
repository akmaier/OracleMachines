import unittest
from collections import Counter
from copy import deepcopy

from experiments.cnf_residual_dag import holds
from experiments.cnf_two_center_router import discover, physical_normalize, replay
from experiments.measure_cnf_one_type_repair import graph_source, repaired


class OneTypeRepairTests(unittest.TestCase):
    triangle = ((0, 1), (0, 2), (1, 2))

    def test_all_ports_excluded_from_required_table(self):
        for required, truth in (({0}, True), ({0, 1}, False)):
            raw = graph_source(3, self.triangle, required)
            source = physical_normalize(raw, Counter())
            cert = discover(source, Counter(), repair=True)
            layer = replay(source, cert, Counter(), repair=True)
            self.assertEqual(cert['excluded_ports'], [1, 2, 3])
            self.assertIn((), layer.strong)
            self.assertNotIn((), layer.weak)
            work = Counter()
            answer, model = repaired(raw, work)
            self.assertEqual(answer, truth)
            self.assertGreater(work['previous_fallbacks'], 0)
            if answer:
                self.assertTrue(holds(raw, model))

    def test_rejects_forged_exclusions(self):
        raw = graph_source(3, self.triangle, {0, 1, 2})
        source = physical_normalize(raw, Counter())
        cert = discover(source, Counter(), repair=True)
        with self.assertRaisesRegex(ValueError, 'mode'):
            replay(source, cert, Counter(), bounds=True)
        for excluded in ([1], [1, 2, 3, 4], [1, 2, 3, 3], [-1], [True]):
            with self.subTest(excluded=excluded), self.assertRaises(ValueError):
                replay(source, cert | {'excluded_ports': excluded}, Counter(), repair=True)
        forged = deepcopy(cert)
        forged['groups'][0][1][0][0].append(1)
        with self.assertRaisesRegex(ValueError, 'endpoints'):
            replay(source, forged, Counter(), repair=True)
        with self.assertRaisesRegex(ValueError, 'omits a conflict'):
            replay(source, cert | {'excluded_ports': []}, Counter(), repair=True)

    def test_two_disjoint_triangles_in_one_group(self):
        edges = self.triangle + ((2, 3), (3, 4), (3, 5), (4, 5))
        source = physical_normalize(graph_source(6, edges, set()), Counter())
        work = Counter()
        self.assertIsNone(discover(source, work, repair=True))
        self.assertEqual(work['repair_candidates'], 6)

    def test_simultaneous_repairs_in_two_groups(self):
        first = graph_source(3, self.triangle, {1})
        for required, truth in (({2}, True), ({1, 2}, False)):
            second = graph_source(3, self.triangle, required)
            raw = first + [tuple(l + 20 if l > 0 else l - 20 for l in c) for c in second]
            work = Counter()
            answer, model = repaired(raw, work)
            self.assertEqual(work['repaired_groups'], 2)
            self.assertEqual(work['excluded_ports'], 6)
            self.assertEqual(work['previous_fallbacks'], 0)
            self.assertEqual(answer, truth)
            if answer:
                self.assertTrue(holds(raw, model))
