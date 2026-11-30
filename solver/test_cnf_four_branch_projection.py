from collections import Counter
from copy import deepcopy
from itertools import product
import unittest

from experiments import cnf_four_branch_projection as four
from solver.test_cnf_conditioned_projection import models
from solver.test_cnf_local_order import seed_for


def truth_audit():
    small = [[i*s for i,s in enumerate(signs, 1) if s]
             for signs in product((-1,0,1), repeat=2)]
    edited = [[-71,13,29], [71,13,29], [-13,41], [29,-41,59], [-59], [59],
              [-59,-29], [41,41,13], [13,-13]]
    counts = Counter()
    for universe in (small, edited):
        for mask in range(1 << len(universe)):
            source = [c for i,c in enumerate(universe) if mask & (1 << i)]
            names = sorted({abs(v) for c in source for v in c})
            truth = models(source, names)
            prefix = seed_for(source)['prefix']
            order = prefix['order']
            counts['formulas'] += 1
            answer = four.prior.base.mixed.check(source, prefix)['answer']
            if answer is not None:
                assert answer == bool(truth)
            if answer is not None or len(order) < 2:
                continue
            if mask % 2 and len(order) >= 4:
                seed = dict(format=four.prior.local.stream.FORMAT, prefix=prefix, suffix=[])
                cert, _ = four.prior.local.retry(source, seed, window=1)
                candidate = dict(prefix, messages=cert['messages'][:1])
                if four.prior.base.mixed.check(source, candidate)['answer'] is None:
                    prefix = candidate
            cut = len(prefix['messages'])
            for plan in (order[cut:], list(reversed(order[cut:]))):
                proof, _ = four.build(source, prefix, plan)
                for depth in range(len(proof['steps']) + 1):
                    result, branches = four.check(source, prefix, dict(proof, steps=proof['steps'][:depth]))
                    unseen = sorted(set(names) - set(order[:cut]) - set(plan[:2+depth]))
                    for bits, residual in zip(four.WORLDS, branches, strict=True):
                        expected = {tuple(model[v] for v in unseen) for model in truth
                                    if tuple(model[v] for v in plan[:2]) == bits}
                        assert all(abs(v) in unseen for c in residual for v in c)
                        actual = {tuple(m[v] for v in unseen) for m in models(residual, unseen)}
                        assert actual == expected
                        counts['boundary_assignments'] += 2**len(unseen)
                    if depth == len(proof['steps']) or result['answer'] is not None:
                        assert result['answer'] == bool(truth)
                    counts['prefixes'] += 1
    return dict(counts)


class FourBranchTests(unittest.TestCase):
    def test_truth_oracle_and_model_lift(self):
        self.assertEqual(truth_audit()['formulas'], 1024)

    def test_branch_bits_and_proof_tampering(self):
        source = [[1,2,3,4], [-1,-2,3,4], [-3,5]]
        prefix = seed_for(source)['prefix']
        proof, _ = four.build(source, prefix, [1,2,3])
        self.assertEqual(proof['steps'][0]['adds'], [[9,4,5]])
        for changes in ([], [[6,4,5]], [[True,4,5]], [[16,4,5]], [[9,4,5],[9,4,5]], [[9,4,8]]):
            bad = deepcopy(proof)
            bad['steps'][0]['adds'] = changes
            with self.assertRaises(ValueError):
                four.check(source, prefix, bad)
        for selectors in ([1,1], [1,8], [1,3], [True,2]):
            with self.assertRaises(ValueError):
                four.check(source, prefix, dict(proof, selectors=selectors))

    def test_caps_and_sibling_states(self):
        source = [[1,2,3,4], [-3,5], [2,-5], [-1,4]]
        prefix = seed_for(source)['prefix']
        base, _ = four.root(source, prefix, [1,2], four.Limits())
        snapshot = dict(base.bank)
        child, _, diag = four.advance(base, 3, four.Limits())
        four.advance(base, 5, four.Limits())
        self.assertEqual(snapshot, base.bank)
        self.assertEqual(child.live, four.payload(child.bank))
        self.assertEqual(diag['pairs'], 1)
        for limits, stop in ((four.Limits(storage=child.stored-1), 'storage'),
                             (four.Limits(pairs=0), 'pair-or-work'),
                             (four.Limits(work=base.work+base.live), 'group-budget')):
            proof, d = four.build(source, prefix, [1,2,3], limits)
            self.assertEqual(d['stop'], stop)
            self.assertLessEqual(d['work'], limits.work)
            self.assertEqual(proof['steps'], [])
        self.assertIsNone(four.root(source, prefix, [1,2], four.Limits(storage=0))[0])
