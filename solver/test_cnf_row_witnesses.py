from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import cnf_row_witnesses as rule
from experiments import measure_cnf_anonymous_rows as archive


class TrainingRowWitnessTests(TestCase):
    def setUp(self):
        self.matrix = [[(6*r+j+1)*(-1 if (r+j)%3==0 else 1) for j in range(6)] for r in range(7)]
        self.source = self.matrix + [[-a,-b] for col in zip(*self.matrix) for a,b in combinations(col,2)]
        base = rule.parent.prior.prior.CoordinateBank()
        base.proofs.append(dict(format=rule.options.FORMAT, matrix=self.matrix))
        for row in self.matrix:
            base.rows[rule.parent.prior.prior.row_key(row,rule.packed.Meter())] = [0]
        self.bank = rule.WitnessBank(base)
        self.limits = rule.packed.Limits()
        self.left = [-self.matrix[0][1],-self.matrix[4][3]]
        self.right = [-self.matrix[1][1],-self.matrix[4][3]]

    def test_training_witness_retain_erase_reverse_and_duplicate(self):
        self.bank.acquire(0,self.source+[self.left],self.limits)
        self.assertEqual(len(self.bank.tables[0]),1)
        removed = {-self.matrix[5][4], -self.matrix[6][4]}
        for verdict in ('sat','unsat'):
            source = [c for c in self.source if verdict=='unsat' or set(c)!=removed]
            for added, truth in (([self.left],True), ([self.left,self.left],True),
                                 ([],None), ([self.right],False)):
                raw, changes = archive.recode(source+added,self.matrix,[0,1],Random(273))
                for cap in (1,2,4,8):
                    stats = {}
                    hit, _ = rule.probe(self.bank,raw,self.limits,cap=cap,stats=stats)
                    self.assertEqual(hit.verdict,verdict)
                    self.assertEqual(hit.proof,rule.parent.prior.decode(self.bank.base.proofs,hit.patch))
                    if verdict=='sat':
                        archive.old.parent.verify_model(raw,hit.proof['matrix'],hit.placement)
                    self.assertEqual(sum(stats['votes'])==0,truth is None)
                    if truth is not None:
                        self.assertEqual(hit.proof['matrix']==archive.old.renamed(self.matrix,changes),truth)

    def test_only_multiplicity_differs_and_two_rows_remain_tied(self):
        donor = self.source + [self.left,self.left,self.right]
        self.bank.acquire(0,donor,self.limits)
        raw, _ = archive.recode(donor,self.matrix,[0,1],Random(273))
        stats={}
        self.assertEqual(rule.probe(self.bank,raw,self.limits,stats=stats)[0].verdict,'unsat')
        self.assertEqual(stats['votes'],[])

    def test_failed_acquisition_and_queries_leave_bank_intact(self):
        before=self.bank.words
        with self.assertRaises(rule.packed.LimitReached):
            self.bank.acquire(0,self.source,rule.packed.Limits(work=120))
        with self.assertRaises(ValueError):
            self.bank.acquire(0,self.source+[[-999,1]],self.limits)
        self.assertEqual(self.bank.tables,{})
        self.assertEqual(self.bank.words,before)
        self.bank.acquire(0,self.source+[self.left],self.limits)
        snapshot = self.bank.tables[0].tobytes(), self.bank.words
        raw, _ = archive.recode(self.source,self.matrix,[0,1],Random(273))
        for cap in (rule.packed.Limits(work=120),rule.packed.Limits(storage=650)):
            with self.assertRaises(rule.packed.LimitReached):
                rule.probe(self.bank,raw,cap)
        self.assertIsNone(rule.probe(self.bank,raw+[[1,-999]],self.limits)[0])
        self.assertEqual((self.bank.tables[0].tobytes(),self.bank.words),snapshot)
        self.bank.base.words += 20
        self.assertEqual(self.bank.words,snapshot[1]+20)

    def test_score_translates_repaired_surviving_cell(self):
        self.bank.acquire(0,self.source+[self.left],self.limits)
        lower = [[0]*7 for _ in range(6)]
        # The retained cell in column 3 has moved twice, ending in column 5.
        moves = [(4,(3,4)),(4,(4,5))]
        links = [((1,0),(5,4))]
        votes = rule.score(self.bank.tables[0],self.matrix,(0,1),lower,links,moves,8,rule.packed.Meter())
        self.assertEqual(votes,[1])
