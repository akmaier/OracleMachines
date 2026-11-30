from collections import Counter
from copy import deepcopy
from itertools import permutations, product
import unittest

from experiments import cnf_local_order as local


def seed_for(source, order=None):
    clauses, graph = local.base.boolean.layout(source, Counter())
    prefix = dict(format=local.base.mixed.FORMAT, empty=() in clauses,
                  order=sorted(graph) if order is None else order, messages=[])
    return dict(format=local.stream.FORMAT, prefix=prefix, suffix=[])


def truth(source):
    names = sorted({abs(v) for c in source for v in c})
    for bits in product((False, True), repeat=len(names)):
        model = dict(zip(names, bits))
        if all(any(model[abs(v)] == (v > 0) for v in c) for c in source):
            return True
    return False


def truth_audit():
    small = [[i*s for i, s in enumerate(signs, 1) if s]
             for signs in product((-1, 0, 1), repeat=2)]
    mixed = [[91, -7, 51], [-91, 51], [-51, 13, 7], [13, -17], [17], [-17],
             [17, -17], [91, 91, 7], [7, 91]]
    counts = Counter()
    for universe in (small, mixed):
        for mask in range(1 << len(universe)):
            source = [c for i, c in enumerate(universe) if mask & (1 << i)]
            expected = truth(source)
            seed = seed_for(source)
            for window in (1, 8):
                proof, diag = local.retry(source, seed, window=window)
                if proof is None:
                    assert diag['reason'] == 'seed-decided'
                    result = local.stream.check(source, seed)
                else:
                    result = local.base.mixed.check(source, proof)
                assert result['answer'] is expected
                counts['routes'] += 1
            counts['formulas'] += 1
    return dict(counts)


class LocalOrderTests(unittest.TestCase):
    def test_all_small_and_edited_formulas(self):
        self.assertEqual(truth_audit(), dict(formulas=1024, routes=2048))

    def test_scoped_constant_and_duplicate_score(self):
        counts = Counter()
        rows = [[1, 2], [-1, 3], [3]]
        factors = [local.factor({1, 2, 3}, rows, counts),
                   local.factor({1, 2, 4}, [[1, 2]], counts),
                   local.factor({1, 5}, [], counts)]
        _, scope, _, pairs, _, work = local.bucket(factors, 1, counts)
        self.assertEqual(scope, {2, 3, 4, 5})
        estimated_pairs, estimated_work = local.score(factors, 1)
        self.assertGreater(estimated_pairs, pairs)
        self.assertGreater(estimated_work, work)

    def test_limits_do_not_turn_partial_evidence_into_a_verdict(self):
        source = [[1, 2], [-1, 2], [-2, 3], [-3, -4]]
        seed = seed_for(source)
        for limits, stop in ((dict(selection_limit=0), 'selection-limit'),
                             (dict(pair_limit=0), 'pair-or-work-limit'),
                             (dict(message_limit=0), 'actual-storage-limit')):
            proof, diag = local.retry(source, seed, window=1, **limits)
            self.assertIsNone(local.base.mixed.check(source, proof)['answer'])
            self.assertEqual(diag['reason'], stop)
        full, _ = local.retry(source, seed, window=1)
        seed['prefix']['messages'] = full['messages'][:1]
        self.assertEqual(local.retry(source, seed, rewind=0, pair_limit=0)[1]['reason'],
                         'prefix-budget')
        bad = deepcopy(seed)
        bad['prefix']['messages'][0]['data'] = []
        with self.assertRaises(ValueError):
            local.retry(source, bad)
        seed['prefix']['messages'][0] = dict(kind='table', data=[[True]])
        self.assertEqual(local.retry(source, seed, rewind=0)[1]['reason'], 'retained-table')

    def test_block_paths_and_refutations_with_permutation_multiplicity(self):
        for source in ([[1], [-1], [2, 3, 4]],
                       [[1, 2], [-1, 2], [-2, 3], [-3, -4], [4, 1]]):
            for storage in (0, 2, 500):
                seed = seed_for(source)
                audit, leaves = local.block_audit(source, seed, message_limit=storage)
                totals = Counter()
                for order in permutations(seed['prefix']['order']):
                    proof, diag = local.retry(source, seed_for(source, list(order)), window=1,
                                              message_limit=storage)
                    key = 'covered_orders' if diag['answer'] is not None else diag['reason']
                    totals[key] += 1
                for key, n in totals.items():
                    self.assertEqual(audit['totals'][key], n)
                for _, proof in leaves:
                    self.assertEqual(local.base.mixed.check(source, proof)['answer'], truth(source))
