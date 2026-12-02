from itertools import combinations, product
from random import Random
from unittest import TestCase

from experiments import cnf_vacancy_matching as rule
from experiments import measure_cnf_renamed_coordinates as previous


class VacancyMatchingTests(TestCase):
    def setUp(self):
        self.limits = rule.packed.Limits()
        self.matrix = [[(-1 if (r+j)%3==0 else 1)*(1+6*r+j) for j in range(6)] for r in range(7)]
        self.bank = rule.prior.prior.CoordinateBank()
        self.bank.proofs.append(dict(format=rule.prior.rule.FORMAT,matrix=self.matrix))
        for row in self.matrix:
            self.bank.rows[rule.prior.prior.row_key(row,rule.packed.Meter())] = [0]
        self.change = {abs(v):1000-3*v for row in self.matrix for v in sorted(row)[2:]}
        self.demands = previous.renamed(self.matrix,self.change)
        self.binary = [[-a,-b] for col in zip(*self.demands) for a,b in combinations(col,2)]

    def test_owner_tag_rejects_mixed_rows_even_with_distinct_column_bits(self):
        for r,s in combinations(range(7),2):
            row = self.demands[r].copy()
            surviving = sorted(self.matrix[r])[:2]
            j = row.index(surviving[0])
            k = next(i for i,v in enumerate(self.matrix[s])
                     if i!=row.index(surviving[1]) and abs(v) not in self.change)
            row[j] = self.matrix[s][k]
            demands = self.demands.copy()
            demands[r] = row
            self.assertIsNone(rule._align(self.matrix,demands,rule.packed.Meter()))

    def test_shared_column_witness_and_singleton_completion(self):
        # Both new endpoints are initially unknown; their vacancy masks intersect at bit 8.
        rows = [[15,{},(-101,-102,-103,-104)], [120,{},(-201,-202,-203,-204)]]
        pending = {v:r for r,(_,_,names) in enumerate(rows) for v in names}
        anchors = {1:(1<<20)|1,2:(1<<20)|2,3:(1<<20)|16,4:(1<<20)|32}
        source = [[-101,-201],[-102,-1],[-103,-2],[-202,-3],[-203,-4]]
        stats = {}
        self.assertTrue(rule._contract(source,anchors,pending,rows,7,rule.packed.Meter(),stats))
        self.assertEqual(stats,dict(singleton_rows=2,remaining_cells=0,shared_witnesses=1))
        self.assertEqual(rows[0][1],{8:101,1:102,2:103,4:104})
        self.assertEqual(rows[1][1],{8:201,16:202,32:203,64:204})

    def test_checked_verdict_even_with_sparse_and_misleading_witnesses(self):
        optional = self.binary[:4]+[[-self.demands[0][0],-self.demands[1][1]]]
        fixed = self.binary[4:]
        violations = []
        # All fixed clauses are same-column bans. Prune each complete assignment
        # with just the selected row pairs before evaluating its optional clauses.
        for placement in product(range(6),repeat=7):
            if len(set(placement))!=6 or placement.count(0)!=2:
                continue
            collision = [r for r,j in enumerate(placement) if not j]
            if collision[0]!=0 or collision[1]>4:
                continue
            forbidden = {-row[j] for row,j in zip(self.demands,placement)}
            violations.append(sum(1<<j for j,c in enumerate(optional) if set(c)<=forbidden))
        outcomes = set()
        for mask in range(32):
            raw = self.demands + fixed + [c for j,c in enumerate(optional) if mask & (1<<j)]
            Random(mask).shuffle(raw)
            hit,_ = rule.probe(self.bank,raw,self.limits)
            expected = 'sat' if any(not bits & mask for bits in violations) else 'unsat'
            outcomes.add(expected)
            self.assertEqual(hit.verdict,expected)
            self.assertEqual(rule.prior.decode(self.bank.proofs,hit.patch),hit.proof)
            self.assertEqual(rule.prior.rule.classify(raw,hit.proof,rule.packed.Meter())[0],expected)
            if hit.placement is not None:
                previous.parent.verify_model(raw,hit.proof['matrix'],hit.placement)
        self.assertEqual(outcomes,{'sat','unsat'})

    def test_repair_rotates_the_patch_and_lifts_the_same_selected_literal(self):
        matrix = [[1,21,3,23,24,25]]
        edits = [1,21,3,23,4,24,5,25]
        placement = [3]
        moves = [(0,(1,3,5)),(0,(3,4)),(0,(0,1))]
        applied = rule._apply_repairs(matrix,edits,placement,moves,rule.packed.Meter())
        self.assertEqual(applied,moves[:2])
        self.assertEqual(matrix,[[1,25,3,24,21,23]])
        self.assertEqual(edits,[1,25,3,24,4,21,5,23])
        self.assertEqual(matrix[0][placement[0]],23)

    def test_input_validation_and_budget_do_not_modify_the_bank(self):
        before = repr(vars(self.bank))
        for clause in ([0],[],[1000000,2000000],[True,-1],[-self.demands[0][0]]*2,None):
            self.assertIsNone(rule.probe(self.bank,self.demands+self.binary+[clause],self.limits)[0])
        for bad in (0,False,self.demands[0][0],-self.demands[0][0]):
            demands = [row.copy() for row in self.demands]
            demands[0][1] = bad
            self.assertIsNone(rule.probe(self.bank,demands+self.binary,self.limits)[0])
        stats = {}
        with self.assertRaises(rule.packed.LimitReached):
            rule.probe(self.bank,self.binary+self.demands,rule.packed.Limits(work=150),stats=stats)
        self.assertLessEqual(stats['work'],150)
        self.assertEqual(repr(vars(self.bank)),before)
