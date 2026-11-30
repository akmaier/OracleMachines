from collections import Counter
from copy import deepcopy
from itertools import product
import unittest

from experiments import cnf_conditioned_projection as method
from solver.test_cnf_local_order import seed_for


def models(source, names):
    return [dict(zip(names, bits)) for bits in product((False, True), repeat=len(names))
            if all(any(bits[names.index(abs(v))] == (v > 0) for v in c) for c in source)]


def audit():
    small = [[i*s for i, s in enumerate(signs, 1) if s]
             for signs in product((-1, 0, 1), repeat=2)]
    wide = [[-71, 13, 29], [71, 13, 29], [-13, 41], [29, -41, 59], [-59],
            [-59, -29], [41, 41, 13], [59, -59]]
    counts = Counter()
    for universe in (small, wide):
        for mask in range(1 << len(universe)):
            source = [clause for i, clause in enumerate(universe) if mask & (1 << i)]
            prefix = seed_for(source)['prefix']
            names = sorted({abs(v) for c in source for v in c})
            solutions = models(source, names)
            old = method.base.mixed.check(source, prefix)
            counts['formulas'] += 1
            if old['answer'] is not None:
                assert old['answer'] == bool(solutions)
                counts['decided_at_seed'] += 1
                continue
            order = prefix['order']
            # Use an actual projected prefix on alternating multi-variable inputs.
            if mask % 2 and len(order) > 2:
                proof, _ = method.local.retry(source, dict(format=method.local.stream.FORMAT,
                                            prefix=prefix, suffix=[]), window=1)
                first = dict(prefix, messages=proof['messages'][:1])
                if method.base.mixed.check(source, first)['answer'] is None:
                    prefix = first
            cut = len(prefix['messages'])
            plan = list(reversed(order[cut:]))
            for split in (False, True):
                certificate, _ = method.build(source, prefix, plan, split=split)
                for depth in range(len(certificate['steps'])+1):
                    partial = dict(certificate, steps=certificate['steps'][:depth])
                    result, branches = method.check(source, prefix, partial)
                    eliminated = set(order[:cut] + plan[:int(split)+depth])
                    boundary = sorted(set(names) - eliminated)
                    if result['answer'] is not None:
                        assert result['answer'] == bool(solutions)
                    if depth == len(certificate['steps']):
                        assert result['answer'] == bool(solutions)
                    for bit, residual in zip((False, True), branches, strict=True):
                        expected = {tuple(a[v] for v in boundary) for a in solutions
                                    if not split or a[plan[0]] == bit}
                        for bits in product((False, True), repeat=len(boundary)):
                            assignment = dict(zip(boundary, bits))
                            assert all(any(assignment[abs(v)] == (v > 0) for v in c)
                                       for c in residual) == (bits in expected)
                            counts['boundary_checks'] += 1
                    counts['prefix_checks'] += 1
    return dict(counts)


class ConditionedProjectionTests(unittest.TestCase):
    def test_exhaustive_semantics_both_branches(self):
        self.assertEqual(audit()['formulas'], 768)

    def test_branch_bits_and_missing_or_foreign_rows(self):
        src = [[1, 2, 3], [-1, 2, 4], [-2, 5]]
        prefix = seed_for(src)['prefix']
        proof, _ = method.build(src, prefix, [1, 2])
        self.assertEqual(proof['steps'][0]['adds'], [[1, 3, 5], [2, 4, 5]])
        for rows in ([[3, 3, 5], [2, 4, 5]], [[1, 3, 5]], [[1, 3, 5], [2, 4, 8]],
                     [[2, 4, 5], [1, 3, 5]], [[True, 3, 5], [2, 4, 5]]):
            bad = deepcopy(proof)
            bad['steps'][0]['adds'] = rows
            with self.assertRaises(ValueError):
                method.check(src, prefix, bad)
        with self.assertRaises(ValueError):
            method.check(src + [[-2]], prefix, proof)

    def test_duplicate_tails_shared_work_and_incompatible_parents(self):
        src = [[1, 2, 3], [-1, 2, 3], [-2, 4], [1, 2, 5], [-1, -2, 6]]
        prefix = seed_for(src)['prefix']
        proof, diag = method.build(src, prefix, [1, 2])
        self.assertEqual(diag['trace'][0]['pairs'], 3)
        self.assertEqual(diag['trace'][0]['shared_pairs'], 1)
        _, branches = method.check(src, prefix, proof)
        self.assertTrue(all((3, 4) in branch and (5, 6) not in branch for branch in branches))
        stored = diag['stored']
        capped, d = method.build(src, prefix, [1, 2], storage_limit=stored-1)
        self.assertEqual(d['stop'], 'storage')
        self.assertEqual(capped['steps'], [])
        self.assertEqual(method.build(src, prefix, [1, 2], storage_limit=stored)[0], proof)
        self.assertEqual(method.build(src, prefix, [1, 2], pair_limit=2)[1]['stop'], 'pair-or-work')
        self.assertEqual(method.build(src, prefix, [1, 2], storage_limit=0)[1]['stop'], 'setup')
