from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_triangular_exclusions as rule
from experiments import measure_cnf_triangular_exclusions as measure

Meter = measure.packed.Meter


class TriangularExclusionTests(TestCase):
    def test_exact_triangles_on_every_four_row_single_column_edit(self):
        edges = list(combinations(range(4),2))
        for code in range(1 << len(edges)):
            holes = [(0,a,b) for i,(a,b) in enumerate(edges) if code & (1 << i)]
            raw = measure.rectangles.generated(3,4,holes,381)
            # Duplicate clauses and duplicates within a clause must be idempotent.
            raw += [list(c) for c in raw]+[c+c[:1] for c in raw]+[[9000001,-9000001]]
            source = {tuple(sorted(set(c))) for c in raw}
            bound = rule.layout(raw,Meter())
            matrix,graphs,supports,_ = bound
            for j,col in enumerate(zip(*matrix)):
                for a,b in edges:
                    excluded = tuple(sorted((-col[a],-col[b]))) in source
                    self.assertEqual(bool(graphs[j][a] & (1 << b)),excluded)
                    self.assertEqual(bool(graphs[j][b] & (1 << a)),excluded)
                self.assertEqual(supports[j],[r for r,g in enumerate(graphs[j]) if g.bit_count()<3])
            self.assertEqual(rule.layout(raw,Meter(),reuse=False),bound)

    def test_duplicate_masks_and_distinct_holes_above_bit_63(self):
        w,h = 5,69
        holes = [(col,0,68) for col in (0,1)]+[(2,0,67)]
        raw = measure.rectangles.generated(w,h,holes,105)
        meter = Meter()
        matrix,graphs,supports,_ = rule.layout(raw,meter)
        self.assertEqual((meter.counts['constructed_column_template'],meter.counts['reused_column_template']),(3,2))
        for i,j in combinations(range(w),2):
            self.assertEqual(graphs[i] is graphs[j],graphs[i]==graphs[j])
        self.assertEqual(sorted(len(rows) for rows in supports),[0,0,2,2,2])
        self.assertEqual(len(matrix),h)

    def test_cross_column_merge_and_multiple_ambiguous_columns_decline(self):
        raw = measure.rectangles.generated(3,5,[],17)
        matrix,*_ = rule.layout(raw,Meter())
        self.assertIsNone(rule.layout(raw+[[-matrix[0][0],-matrix[1][1]]],Meter()))
        holes = [(j,a,b) for j in (0,1) for a,b in combinations(range(5),2)]
        self.assertIsNone(rule.layout(measure.rectangles.generated(3,5,holes,17),Meter()))
        self.assertIsNone(rule.layout(raw+[[-matrix[0][0],-matrix[0][0]]],Meter()))

    def test_nested_matching_and_cover_against_all_three_by_three_domains(self):
        for masks in product(range(8),repeat=3):
            domains = {i:mask for i,mask in enumerate(masks)}
            comparable = all(a & ~b==0 or b & ~a==0 for a,b in combinations(masks,2))
            choices = [[None]+list(rule.base.indices(mask)) for mask in masks]
            optimum = max(len({j for j in taken if j is not None}) for taken in product(*choices))
            for needed in range(5):
                result = rule.nested_matching(domains,needed,3,Meter())
                if not comparable:
                    self.assertIsNone(result)
                elif optimum<needed:
                    pairs,cols = result[1]
                    self.assertEqual(len(pairs)+len(cols),optimum)
                    self.assertTrue(all(i in pairs or set(rule.base.indices(mask))<=cols for i,mask in domains.items()))
                else:
                    chosen,cover = result
                    self.assertIsNone(cover)
                    self.assertEqual(len(chosen),needed)
                    self.assertEqual(len(set(chosen.values())),needed)
                    self.assertTrue(all(masks[i] & (1 << j) for i,j in chosen.items()))

    def test_sparse_assignment_and_tautologies_on_unassigned_names(self):
        p = dict(format=rule.CUBE,literals=[-2,7])
        raw = [[-2],[7,1],[-300,300,9],[17,-17],[-2,1,-7]]
        self.assertEqual(rule.check(raw,p,Meter()),'sat')
        for bad in ([2,-7],[19],[],[7,False]):
            with self.assertRaises(ValueError):
                rule.check(raw+[bad],p,Meter())
        for lits in ([-2,2],[7,-2],[0],[True],['7']):
            with self.assertRaises(ValueError):
                rule.check(raw,dict(format=rule.CUBE,literals=lits),Meter())

    def test_partial_cube_against_all_completions_on_three_variables(self):
        literals = (-1,1,-2,2,-3,3)
        for state in product((False,True,None),repeat=3):
            assigned = [i if value else -i for i,value in enumerate(state,1) if value is not None]
            free = [i for i,value in enumerate(state,1) if value is None]
            completions = [set(assigned)|{i if bit else -i for i,bit in zip(free,bits)}
                           for bits in product((False,True),repeat=len(free))]
            proof = dict(format=rule.CUBE,literals=assigned)
            for size in range(4):
                for clause in combinations(literals,size):
                    if all(set(clause)&values for values in completions):
                        self.assertEqual(rule.check([clause],proof,Meter()),'sat')
                    else:
                        with self.assertRaises(ValueError):
                            rule.check([clause],proof,Meter())

    def test_reference_verdicts_on_a_single_exclusion_repair(self):
        def generate(variant):
            w,h,holes,e = measure.geometry('edge',1,variant)
            return measure.rectangles.generated(w,h,holes,273),e
        short,_ = generate('short')
        edit,_ = generate('edit')
        mode,upper = rule.propose(short,Meter())
        self.assertEqual(mode,'indexed-private-deficit')
        mode,model = rule.propose(edit,Meter())
        self.assertEqual(mode,'indexed-private-model')
        with patch.object(rule,'layout',side_effect=AssertionError), patch.object(rule,'propose',side_effect=AssertionError):
            self.assertEqual(rule.check(short,upper,Meter()),'unsat')
            self.assertEqual(rule.check(edit,model,Meter()),'sat')
            with self.assertRaises(ValueError):
                rule.check(edit,upper,Meter())
            with self.assertRaises(ValueError):
                rule.check(short,model,Meter())

    def test_nested_and_incomparable_domains_use_independent_source_checker(self):
        for kind,nested in [('nested',True),('incomparable',False)]:
            for variant in ('short','edit'):
                w,h,holes,e = measure.geometry(kind,1,variant)
                src = measure.rectangles.generated(w,h,holes,100)
                row,proof = measure.trial(src,e)
                self.assertEqual(row['verdict'],e)
                self.assertEqual(bool(row['nested_classes']),nested)
                self.assertEqual(rule.check(src,proof,Meter()),e)
