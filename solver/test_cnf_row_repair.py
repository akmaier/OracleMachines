from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_row_repair as rule
from experiments import measure_cnf_row_repair as measure

Meter = rule.packed.Meter


def validates(raw,matrix,placement):
    values = {v if placement[r]==j else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
    return all(any(v in values for v in clause) for clause in raw)


class RowRepairTests(TestCase):
    def test_composed_cycles_match_fresh_signed_rebuild(self):
        for h in (6,64,65):
            rng=Random(h)
            w=5
            matrix=[[(-1 if rng.randrange(2) else 1)*(1+r*w+j) for j in range(w)] for r in range(h)]
            binary=[[-a,-b] for col in zip(*matrix) for a,b in combinations(col,2) if rng.randrange(5)]
            for _ in range(3*h):
                a,b=rng.sample(range(h),2)
                j,k=rng.sample(range(w),2)
                binary.append([-matrix[a][j],-matrix[b][k]])
            raw=matrix+binary+[binary[-1][::-1],[-matrix[0][1],-matrix[0][2]],[12123,-12123]]
            lower,links=rule.slots.relations(raw,matrix,Meter())
            for move in ((0,(4,2,3)),(h-1,(0,3)),(0,(2,4,0,1)),(2,(1,0))):
                links=rule.relocate(lower,links,*move,Meter())
                matrix=measure.permuted(matrix,[move])
                self.assertEqual((lower,links),rule.slots.linked.relations(raw,matrix,Meter()))

    def test_two_damaged_rows_repair_without_source_access(self):
        h,w=12,5
        matrix=[[1+r*w+j for j in range(w)] for r in range(h)]
        raw=matrix+[[-a,-b] for col in zip(*matrix) for a,b in combinations(col,2)]
        proposed=measure.permuted(matrix,[(0,(3,1,2)),(7,(0,4))])
        lower,links=rule.slots.relations(raw,proposed,Meter())
        repaired,moves=rule.repair(lower,links,Meter())
        self.assertEqual(len(moves),2)
        self.assertEqual(measure.permuted(proposed,moves),matrix)
        self.assertEqual((lower,repaired),rule.slots.linked.relations(raw,matrix,Meter()))

    def test_small_signed_instances_against_all_placements(self):
        rng=Random(261202)
        h,w=6,3
        matrix=[[(-1 if rng.randrange(2) else 1)*(1+r*w+j) for j in range(w)] for r in range(h)]
        for trial in range(24):
            holes={(j,2*i,2*i+1) for i in range(3) for j in range(w) if rng.randrange(3)}
            if trial%4==0:
                holes.add((1,1,2))  # Overlapping row pairs exercise the general packing path.
            raw=matrix+[[-col[a],-col[b]] for j,col in enumerate(zip(*matrix))
                        for a,b in combinations(range(h),2) if (j,a,b) not in holes]
            for _ in range(6):
                a,b=rng.sample(range(h),2)
                j,k=rng.sample(range(w),2)
                raw.append([-matrix[a][j],-matrix[b][k]])
            proposed=measure.permuted(matrix,[(4,(0,1,2))])
            proof=dict(format=rule.FORMAT,matrix=proposed)
            verdict,placement=rule.classify(raw,proof,Meter())
            exists=any(validates(raw,matrix,p) for p in product(range(w),repeat=h))
            self.assertEqual(verdict,'sat' if exists else 'unsat')
            if exists:
                self.assertTrue(validates(raw,proposed,placement))

    def test_three_pairs_compete_for_one_column(self):
        lower=[[0,1,0,4,0,16],[0]*6,[0]*6]
        stats={}
        self.assertEqual(rule.sharing_optimum(lower,[],Meter(),stats),('unsat',None))
        self.assertEqual(stats,dict(minimum=2,slack=0,column_conflicts=3))

    def test_archived_swap_and_signed_model_in_original_coordinates(self):
        rec=dict(family='two-four',topology='blocks',height=64,seed=26123040,order='shuffled',edit='repair')
        raw=measure.parent.control_source(rec)
        row,proof=measure.trial(raw,'sat',rule.packed.Limits())
        self.assertEqual(row['verdict'],'sat')
        stats={}
        with patch.object(rule.slots,'propose',side_effect=AssertionError):
            verdict,placement=rule.classify(raw,proof,Meter(),stats=stats)
        self.assertEqual(verdict,'sat')
        self.assertEqual((stats['original_links'],stats['links']),(235,109))
        self.assertEqual([len(c) for _,c in stats['moves']],[2])
        self.assertTrue(validates(raw,proof['matrix'],placement))

    def test_one_exclusion_restores_physical_column_capacity(self):
        base=dict(family='staggered',topology='ring',height=64,seed=26127640,order='column-major')
        for edit,expected,minimum in (('short','unsat',4),('neutral','unsat',4),('repair','sat',3)):
            rec=dict(base,edit=edit)
            raw=measure.control_source(rec)
            truth=measure.positions.control_matrix(64,57,rec['seed'])
            ref=measure.reference(raw,truth)
            self.assertEqual((ref['minimum'],ref['without_column_capacity'],ref['slack']),(minimum,3,3))
            row,_=measure.trial(raw,expected,rule.packed.Limits())
            self.assertEqual(row['verdict'],expected)
