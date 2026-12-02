from itertools import combinations, product
from random import Random
from unittest import TestCase

from experiments import cnf_paired_renaming as rule
from experiments import measure_cnf_renamed_coordinates as previous


class PairedRenamingTests(TestCase):
    def setUp(self):
        self.matrix = [[(-1 if (r+j)%3==0 else 1)*(1+4*r+j) for j in range(4)] for r in range(5)]
        self.limits = rule.packed.Limits()
        self.bank = rule.prior.prior.CoordinateBank()
        self.bank.proofs.append(dict(format=rule.prior.rule.FORMAT, matrix=self.matrix))
        for row in self.matrix:
            self.bank.rows[rule.prior.prior.row_key(row,rule.packed.Meter())] = [0]
        self.mapping = previous.rename_map(self.matrix, 'two-per-row', 12)
        self.demands = previous.renamed(self.matrix, self.mapping)
        self.binary = [[-a,-b] for col in zip(*self.demands) for a,b in combinations(col,2)]

    def test_illegal_rows_and_exclusions_never_issue_a_proof(self):
        self.assertEqual(rule.probe(self.bank,self.demands+self.binary,self.limits)[0].verdict,'unsat')
        start = self.demands[0]
        changed = [j for j,v in enumerate(self.matrix[0]) if abs(v) in self.mapping]
        i,j = changed
        known = next(k for k in range(4) if k not in changed)
        foreign = next(v for v in self.demands[1] if v in self.matrix[1])
        for pos,bad in ((i,0),(j,start[i]),(j,-start[i]),(j,self.demands[1][changed[0]]),
                        (known,foreign),(known,False),(i,-self.matrix[0][i])):
            with self.subTest(bad=bad):
                row = start.copy()
                row[pos] = bad
                self.assertIsNone(rule.probe(self.bank,[row]+self.demands[1:]+self.binary,self.limits)[0])
        for extra in ([[0]], [self.demands[0]], [[-self.matrix[0][i],-self.demands[1][0]]],
                      [[True,-1]], [None], [[100001,100002]], [[-start[0],-start[0]]]):
            self.assertIsNone(rule.probe(self.bank,self.demands+self.binary+extra,self.limits)[0])

    def test_exhaustive_verdict_despite_sparse_or_misleading_votes(self):
        optional = self.binary[:5]+[[-self.demands[0][0],-self.demands[1][1]]]
        fixed = self.binary[5:]
        violations = []
        for columns in product(range(4), repeat=5):
            forbidden = {-row[j] for row,j in zip(self.demands, columns)}
            if any(set(c)<=forbidden for c in fixed):
                continue
            violations.append(sum(1<<j for j,c in enumerate(optional) if set(c)<=forbidden))
        results = set()
        for mask in range(64):
            raw = self.demands + fixed + [c for i,c in enumerate(optional) if mask & (1<<i)]
            Random(mask).shuffle(raw)
            hit,_ = rule.probe(self.bank,raw,self.limits)
            expected = 'sat' if any(not bits & mask for bits in violations) else 'unsat'
            results.add(expected)
            self.assertEqual(hit.verdict,expected)
            self.assertEqual(rule.prior.decode(self.bank.proofs,hit.patch),hit.proof)
            self.assertEqual(rule.prior.rule.classify(raw,hit.proof,rule.packed.Meter())[0],expected)
            if hit.placement is not None:
                previous.parent.verify_model(raw,hit.proof['matrix'],hit.placement)
        self.assertEqual(results,{'sat','unsat'})

    def test_archived_shuffled_repair_recovers_the_generating_correspondence(self):
        spec = previous.io.load(previous.PARENT.parent/'cnf-renamed-coordinates'/'protocol.json')
        rec = next(r for r in spec['controls'] if r['order']=='shuffled' and r['family']=='two-three'
                   and r['kind']=='row' and r['topology']=='blocks' and r['edit']=='repair')
        target = next(previous.targets(dict(spec,controls=[rec],profiles=['two-per-row'])))
        _, _, _, _, raw, _, mapping, expected = target
        bank, _ = previous.learn(self.limits)
        hit, meter = rule.probe(bank,raw,self.limits)
        self.assertEqual(hit.verdict,expected)
        self.assertEqual(hit.proof['matrix'],previous.renamed(bank.proofs[hit.template]['matrix'],mapping))
        self.assertLessEqual(meter.work,self.limits.work)
        self.assertLessEqual(meter.peak,self.limits.storage)

    def test_budget_and_abstention_preserve_the_bank(self):
        original = repr(vars(self.bank))
        for limits in (rule.packed.Limits(work=150),rule.packed.Limits(storage=650)):
            with self.assertRaises(rule.packed.LimitReached):
                rule.probe(self.bank,self.binary+self.demands,limits)
        for profile in ('single','all-fresh'):
            raw = previous.renamed(self.matrix,previous.rename_map(self.matrix,profile,2))
            self.assertIsNone(rule.probe(self.bank,raw,self.limits)[0])
        self.assertEqual(repr(vars(self.bank)),original)
