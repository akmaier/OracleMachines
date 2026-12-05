import unittest
from collections import Counter
from importlib.util import find_spec
from itertools import combinations, product

from experiments.cnf_affine_boundary_panel import parity
from experiments.cnf_affine_overlap_tree import analyze, clause_weight_model
from experiments.cnf_residual_dag import holds, normalize
from experiments.measure_cnf_affine_overlap import triple_blocks
from experiments.measure_cnf_affine_overlap_tree import intervals, missed_region


def all_trees(m):
    pairs = list(combinations(range(m), 2))
    for edges in combinations(pairs, max(0, m-1)):
        seen = {0} if m else set()
        for _ in range(m):
            for i, j in edges:
                if i in seen or j in seen:
                    seen.update((i, j))
        if len(seen) == m:
            yield edges


class AffineOverlapTreeTests(unittest.TestCase):
    def test_best_tree_and_exact_domain_against_assignment_and_tree_enumeration(self):
        pool = [(1, 4), (2, 5), (3, 4), (1, 2, 5), (-1, -3, 5)]
        for rhs in (None, 0, 1):
            points = [dict(enumerate(bits, 1)) for bits in product((False, True), repeat=5)
                      if rhs is None or sum(bits[:3]) % 2 == rhs]
            equations = [] if rhs is None else parity((1, 2, 3), rhs)
            for m in range(6):
                for events in combinations(pool, m):
                    raw = [*events, *equations, *[(v, -v) for v in range(1, 6)]]
                    result = analyze(raw, compare_routes=True)
                    ordinary = analyze(raw, use_affine=False, compare_routes=True)
                    self.assertEqual(clause_weight_model(raw, Counter()), ordinary['singleton_model'])
                    failed = [{i for i, c in enumerate(events) if not holds([c], p)} for p in points]
                    true_count = sum(not ids for ids in failed)
                    best = max(sum(1-len(ids) + sum(i in ids and j in ids for i, j in tree)
                                   for ids in failed) for tree in all_trees(m))
                    self.assertEqual(result['tree_lower'], best)
                    self.assertEqual(result['exact'], best == true_count)
                    self.assertLessEqual(result['lower'], true_count)
                    if not result['exact']:
                        cnf, names = normalize(raw)
                        i, mid, j = result['obstruction']['path']
                        on = set(result['obstruction']['true_labels'])
                        assignment = {k: v in on for k, v in enumerate(names, 1)}
                        self.assertFalse(holds([cnf[i]], assignment))
                        self.assertTrue(holds([cnf[mid]], assignment))
                        self.assertFalse(holds([cnf[j]], assignment))
                        self.assertTrue(holds(equations, {v: v in on for v in range(1, 6)}))
                        tree = result['tree']
                        seen = {i}
                        for _ in range(m):
                            for a, b in tree:
                                if mid not in (a, b) and (a in seen or b in seen):
                                    seen.update((a, b))
                        self.assertNotIn(j, seen)
                    if result['sat'] is not None:
                        self.assertEqual(result['sat'], bool(true_count))
                    for field in ('model', 'singleton_model'):
                        if result[field] is not None:
                            self.assertTrue(holds(raw, result[field]))

    def test_raw_edge_cases_and_redundant_equations(self):
        for cnf, count in (([], 1), ([[], [22, -22]], 0), ([[20, 20], [20], [99, -99]], 2),
                           ([[1], [-1]], 0), (parity((1, 2, 3), 0) + [[3, -3]], 4)):
            for affine in (False, True):
                row = analyze(cnf, use_affine=affine)
                self.assertTrue(row['exact'])
                self.assertEqual(row['lower'], count)

    def test_interval_inputs_with_projection_depth(self):
        for depth in (0, 2):
            for sat in (False, True):
                row = analyze(intervals(4, sat, depth))
                self.assertTrue(row['exact'])
                self.assertEqual(row['lower'], (1 << (3+8*depth)) if sat else 0)

    def test_pairwise_feasibility_and_guarded_obstructions(self):
        self.assertFalse(analyze(triple_blocks(4))['exact'])
        for seed in ([[1, 2, 3]], parity((1, 2, 3), 0) + parity((1, 2, 3), 1)):
            raw, _, _, _ = missed_region(seed, 5)
            row = analyze(raw, compare_routes=True)
            self.assertFalse(row['exact'])
            self.assertLess(row['lower'], 0)
            self.assertIsNone(row['model'])
            self.assertIsNone(row['singleton_model'])
            self.assertIsNone(clause_weight_model(raw, Counter()))

    def test_indexed_model_on_sparse_labels_and_ties(self):
        self.assertEqual(clause_weight_model([[30, 50], [-30, -50], [9, -9]], Counter()),
                         {9: False, 30: False, 50: True})
        self.assertIsNone(clause_weight_model([[], [11, -11]], Counter()))

    @unittest.skipUnless(find_spec('z3'), 'optional independent equivalence check')
    def test_largest_interval_relations(self):
        import z3
        for m, depth in ((20, 0), (5, 5)):
            x = [z3.Bool(f'x{i}') for i in range(2*m*(1+2*depth))]
            a, b = x[:m], x[m:2*m]
            i = m//2
            expected = [*a[:i], z3.Not(a[i]), b[i], *[z3.Not(t) for t in b[i+1:]]]
            for j in range(2*m):
                parent = x[j]
                start = 2*m + j*2*depth
                for t in range(start, start+2*depth, 2):
                    expected.append(z3.Xor(parent, x[t]) == x[t+1])
                    parent = x[t+1]
            for sat in (True, False):
                raw = intervals(m, sat, depth)
                formula = z3.And([z3.Or([x[l-1] if l > 0 else z3.Not(x[-l-1]) for l in c])
                                  for c in raw])
                checker = z3.Solver()
                checker.add(formula != (z3.And(expected) if sat else False))
                self.assertEqual(checker.check(), z3.unsat)
