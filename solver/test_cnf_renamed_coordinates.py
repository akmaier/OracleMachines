from itertools import combinations, product
from random import Random
from unittest import TestCase

from experiments import cnf_renamed_coordinates as rule
from experiments import measure_cnf_renamed_coordinates as measure


class RenamedCoordinateTests(TestCase):
    def setUp(self):
        self.matrix = [[(-1 if (r+j)%3==0 else 1)*(1+4*r+j) for j in range(4)] for r in range(5)]
        self.limits = rule.packed.Limits()
        self.bank = rule.prior.CoordinateBank()
        self.bank.proofs.append(dict(format=rule.rule.FORMAT,matrix=self.matrix))
        for row in self.matrix:
            self.bank.rows[rule.prior.row_key(row,rule.packed.Meter())] = [0]

    def test_signed_renaming_and_raw_clause_order(self):
        for seed in range(12):
            rng = Random(seed)
            raw = [row.copy() for row in self.matrix]
            for col in zip(*self.matrix):
                raw.extend([-a,-b] for a,b in combinations(col,2) if seed%3==0 or rng.randrange(8))
            raw.extend([[-self.matrix[0][0],-self.matrix[1][1]],self.matrix[0]*2,[1,-1,2],[9,-9]])
            rng.shuffle(raw)
            profile = ('unchanged','single','two-per-row','whole-row','polarity','four-per-row')[seed%6]
            changes = measure.rename_map(self.matrix,profile,seed)
            matrix = measure.renamed(self.matrix,changes)
            target = measure.renamed(raw,changes)
            possible = False
            for placement in product(range(4),repeat=5):
                try:
                    measure.parent.verify_model(target,matrix,placement)
                except ValueError:
                    continue
                possible = True
                break
            hit,_ = rule.probe(self.bank,target,self.limits)
            if profile=='four-per-row':
                self.assertIsNone(hit)
                continue
            if hit is None:  # Four lookup positions can miss a partially renamed small row.
                self.assertIn(profile,('two-per-row','whole-row'))
                continue
            self.assertEqual(hit.verdict,'sat' if possible else 'unsat')
            self.assertEqual(rule.decode(self.bank.proofs,hit.patch),hit.proof)
            self.assertEqual(rule.rule.classify(target,hit.proof,rule.packed.Meter())[0],hit.verdict)
            if possible:
                measure.parent.verify_model(target,hit.proof['matrix'],hit.placement)

    def test_changed_marker_and_limits_leave_bank_intact(self):
        raw = self.matrix + [[-a,-b] for col in zip(*self.matrix) for a,b in combinations(col,2)]
        target = measure.renamed(raw,measure.rename_map(self.matrix,'one-per-row',42))
        before = repr(vars(self.bank))
        self.assertIsNone(self.bank.probe(target,self.limits)[0])
        hit,_ = rule.probe(self.bank,target,self.limits)
        self.assertEqual(hit.verdict,'unsat')
        with self.assertRaises(rule.packed.LimitReached):
            rule.probe(self.bank,target,rule.packed.Limits(work=10))
        self.assertEqual(repr(vars(self.bank)),before)

    def test_contiguous_demands_still_check_an_unseen_tail(self):
        binaries = [[-a,-b] for col in zip(*self.matrix) for a,b in combinations(col,2)]
        known = [row.copy() for row in self.matrix]
        details = {}
        hit,_ = rule.probe(self.bank,known+binaries,self.limits,stats=details)
        self.assertEqual((hit.verdict,details['binding']),('unsat','full'))
        for extra in ([[700,800,900]], [[True,3]], [[0]], [[]]):
            # A final binary keeps the input scan in forward order.
            self.assertIsNone(rule.probe(self.bank,known+extra+binaries,self.limits)[0])

    def test_every_polarity_can_change_independently(self):
        binary = [[-a,-b] for col in zip(*self.matrix) for a,b in combinations(col,2)]
        raw = binary + self.matrix
        rng = Random(31)
        change = {abs(v):-abs(v) for row in self.matrix for v in row if rng.getrandbits(1)}
        hit,_ = rule.probe(self.bank,measure.renamed(raw,change),self.limits)
        self.assertEqual(hit.verdict,'unsat')
        self.assertEqual(hit.proof['matrix'],measure.renamed(self.matrix,change))

    def test_indexed_relations_match_independent_binder(self):
        for h in (5,64,65):
            matrix = [[1+3*r+j for j in range(3)] for r in range(h)]
            binary = [[-a,-b] for col in zip(*matrix) for a,b in combinations(col,2) if (a+b)%11]
            binary += [[-1,-5],[-5,-1],[-1,-2],[4000,-4000]]
            raw = binary + matrix + [matrix[0]*2]
            Random(h).shuffle(raw)
            expected = rule.runs.slots.linked.relations(raw,matrix,rule.packed.Meter())
            for reverse in (True,False):
                order = raw[::-1] if reverse else raw
                offsets = [i for i,c in enumerate(order) if len(c)!=2]
                bound = rule.runs.relations(raw,reverse,offsets,matrix,rule.packed.Meter())
                self.assertEqual(bound,expected)

    def test_malformed_sources_never_produce_a_verdict(self):
        for clause in ([0],[],[-10000,-1],[True,-1],(0,0),[1,-1,False],['a',2],[-2,-2],None):
            with self.subTest(clause=clause):
                self.assertIsNone(rule.probe(self.bank,self.matrix+[clause],self.limits)[0])
        fresh = measure.renamed(self.matrix,measure.rename_map(self.matrix,'all-fresh',7))
        self.assertIsNone(rule.probe(self.bank,fresh,self.limits)[0])

    def test_delta_and_dense_archives_and_corruption(self):
        for profile in ('single','polarity','all-fresh'):
            matrix = measure.renamed(self.matrix,measure.rename_map(self.matrix,profile,1))
            payload = rule.encode(self.matrix,matrix,0,rule.packed.Meter())
            self.assertEqual(rule.decode(self.bank.proofs,payload)['matrix'],matrix)
            if profile=='polarity':
                self.assertEqual(payload,dict(template=0,direction=-1,edits=[]))
            if profile=='all-fresh':
                self.assertIn('matrix',payload)
        for edits in ([0,0],[1,8,1,7],[20,-1],[-1,4],[1],[True,5]):
            with self.assertRaises(ValueError):
                rule.decode(self.bank.proofs,dict(template=0,direction=1,edits=edits))
