from collections import Counter
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_triple_occupancy as rule
from experiments import measure_cnf_triple_occupancy as measure
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid

Meter = measure.packed.Meter


def setup_control(kind):
    w,h,holes = measure.shape(4,kind)
    matrix,raw = encoded_grid(h,w,123909)
    return matrix, delete_edges(raw,matrix,holes)


class HigherOccupancyTests(TestCase):
    def test_overlapping_groups_against_all_raw_assignments(self):
        # The triangles on distinct columns overlap in row 2. Column 0 can
        # also admit every subset of four rows. Test both supported heights.
        for h in (5,6):
            matrix,raw = encoded_grid(h,3,121001+h)
            base = [(0,0,1),(0,0,2),(0,1,2)]
            edits = [(0,0,3),(0,1,3),(0,2,3),(1,2,3),(1,3,4),(1,2,4),
                     (2,1,h-1),(2,0,h-1),(2,0,1)]
            required = []
            for placement in product(range(3),repeat=h):
                mask = 0
                for a,b in combinations(range(h),2):
                    if placement[a] == placement[b]:
                        edge = (placement[a],a,b)
                        if edge in edits:
                            mask |= 1 << edits.index(edge)
                        elif edge not in base:
                            break
                else:
                    required.append(mask)
            verdicts = set()
            for mask in range(1 << len(edits)):
                holes = base+[edge for i,edge in enumerate(edits) if mask & (1 << i)]
                source = delete_edges(raw,matrix,holes)
                columns = [[(a,b) for c,a,b in holes if c==j] for j in range(3)]
                groups,support = rule.index_groups(columns,h,Meter())
                raw_groups,raw_support = rule.raw_groups(matrix,source,Meter())
                self.assertEqual([(j,sorted(m)) for j,m in groups],[(j,sorted(m)) for j,m in raw_groups])
                self.assertEqual(support,raw_support)
                expected = 'sat' if any(r & mask == r for r in required) else 'unsat'
                _,proof = rule.occupancy_evidence(matrix,columns,source,Meter(),first=bool(mask%2))
                self.assertEqual(rule.check(source,proof,Meter()),expected)
                verdicts.add(expected)
            self.assertEqual(verdicts,{'sat'} if h==5 else {'sat','unsat'})

    def test_models_distinguish_large_groups_empty_columns_and_singletons(self):
        for kind, first, expected in [('repair',False,{1:2,2:4,3:1}), ('omit',True,{1:1,2:7}),
                                      ('empty',True,{0:1,2:4,3:1}), ('empty',False,{1:1,2:5}),
                                      ('double',False,{1:3,2:4,3:2}), ('quad',False,{1:3,2:4,4:1})]:
            with self.subTest(kind=kind, first=first):
                matrix,source = setup_control(kind)
                source.append([-1000001,1000001])
                mode,answer = rule.decide(source,Meter(),first=first)
                self.assertEqual((mode,answer.verdict),('occupancy-model','sat'))
                values = dict(zip(answer.evidence['names'],answer.evidence['values']))
                used = Counter(sum(values[abs(v)] == (v>0) for v in column) for column in zip(*matrix))
                self.assertEqual(dict(used),expected)
                self.assertIn(1000001,values)

    def test_source_checked_shortages_and_one_permission_repairs(self):
        for negative,positive in [('persistent','persistent-repair'),('blocked','repair'),('quad-broken','quad')]:
            matrix,source = setup_control(negative)
            _,proof = rule.propose(source,Meter())
            with patch.object(rule,'search_case',side_effect=AssertionError), patch.object(rule.tree,'augment',side_effect=AssertionError):
                self.assertEqual(rule.check([r+r[:1] for r in source]+[[1000001,-1000001]],proof,Meter()),'unsat')
                with self.assertRaisesRegex(ValueError,'Uncovered'):
                    rule.check(setup_control(positive)[1],proof,Meter())
                with self.assertRaisesRegex(ValueError,'Missing source demand'):
                    rule.check([r for r in source if set(r)!=set(matrix[0])],proof,Meter())
                for key,val in [('cuts',[[[True],[]]]),('cuts',[[[],[-1]]]),('cuts',[[[]]]),
                                ('pools',[[1,1]]),('pools',[[len(matrix[0])]])]:
                    with self.assertRaises(ValueError):
                        rule.check(source,{**proof,key:val},Meter())

    def test_transferred_witnesses_save_augments(self):
        for kind,option,count in [('persistent',dict(pool_reuse=False),'transferred_cuts'),
                                  ('persistent-repair',dict(transfer=False),'transfers')]:
            matrix,source = setup_control(kind)
            want = measure.LABELS[kind]
            self.assertEqual(measure.reference_feasible(source,matrix,4),want=='sat')
            before,_ = measure.trial(source,want,**option)
            after,_ = measure.trial(source,want)
            self.assertEqual((before['verdict'],after['verdict']),(want,want))
            self.assertGreater(after[count],0)
            self.assertLess(after['augmentations'],before['augmentations'])
