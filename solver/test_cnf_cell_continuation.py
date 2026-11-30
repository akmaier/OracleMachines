from collections import Counter
from itertools import product
import unittest

from experiments import cnf_cell_continuation as op
from experiments import measure_cnf_cell_continuation as bench


class CellContinuationTests(unittest.TestCase):
    def test_exhaustive_conditional_truth_and_source_proofs(self):
        # Every subset of the nine distinct non-tautological clauses on two variables.
        names = (17, 109)
        clauses = [tuple(n*sign for n,sign in zip(names,pattern) if sign)
                   for pattern in product((-1,0,1),repeat=2)]
        assignments = [{a,b} for a in (-17,17) for b in (-109,109)]
        for family in range(1<<len(clauses)):
            source = [list(c) for i,c in enumerate(clauses) if family & (1<<i)]
            source.extend([[17,-17],[109,-109]])
            m = op.packed.Meter()
            engine = op.CellSolver(source,m)
            checker = op.cut.RefutationChecker(source,m)
            for assumptions in clauses:
                expected = any(set(assumptions)<=facts and all(facts.intersection(c) for c in source)
                               for facts in assignments)
                start = m.live
                answer = engine.complete(assumptions,2,Counter())
                self.assertEqual(m.live,start)
                self.assertEqual(answer.verdict,'sat' if expected else 'unsat')
                if expected:
                    bench.check_assignment(source,answer.evidence,assumptions,m)
                else:
                    checker.tree(answer.evidence,assumptions,2)

    def test_more_than_one_word_component_models_and_conflicts(self):
        clauses = []
        for i in range(40):
            a,b = 100*i+3,100*i+7
            clauses.extend(([a,b],[-a,-b]))
        # Only the conditioned restriction disconnects the pairs.
        source = [c+[88888] for c in clauses]+[[-88888,88888]]
        m = op.packed.Meter()
        solver = op.CellSolver(source,m)
        stats = Counter()
        answer = solver.complete([-88888],1,stats)
        self.assertEqual(stats['components'],40)
        bench.check_assignment(source,answer.evidence,[-88888],m)
        self.assertEqual(solver.complete([-88888],0,Counter()).verdict,'open')
        wide = [list(range(1,70)),list(range(-69,0))]
        hard = [[91,92],[-91,92],[91,-92],[-91,-92]]
        for mixed in (wide+hard,hard+wide):
            engine = op.CellSolver(mixed,m)
            answer = engine.complete([],1,Counter())
            self.assertEqual(answer.verdict,'unsat')
            op.cut.RefutationChecker(mixed,m).tree(answer.evidence,[],1)
        self.assertEqual(op.CellSolver(wide,m).complete([],9,Counter()).verdict,'open')

    def test_restriction_pure_literal_lift_and_adversarial_edit(self):
        core = [[901,19],[901,-19],[-901,19],[-901,-19]]
        source = [[7,7],[-7,8],[31,-8,19],[109,-31],[19,-19,500]]
        m = op.packed.Meter()
        for mixed in (source+core,list(reversed(source+core))):
            answer = op.CellSolver(mixed,m).complete([],3,Counter())
            self.assertEqual(answer.verdict,'unsat')
            op.cut.RefutationChecker(mixed,m).tree(answer.evidence,[],3)
            with self.assertRaises(ValueError):
                op.cut.RefutationChecker(source+core[:-1],m).tree(answer.evidence,[],3)
        edited = source+core[:-1]
        answer = op.CellSolver(edited,m).complete([],3,Counter())
        self.assertEqual(answer.verdict,'sat')
        self.assertTrue(op.cut.checked_model(edited,answer.evidence,m))

    def test_input_validation_and_budget_cleanup(self):
        m = op.packed.Meter()
        for source in ([[True]],[[0]],[[None]],[{}],{}):
            with self.assertRaises(ValueError):
                op.CellSolver(source,m)
        solver = op.CellSolver([[1,-1]],m)
        for facts in ([True],[0],[1,-1],[99]):
            with self.assertRaises(ValueError):
                solver.complete(facts,2,Counter())
        for depth in (-1,True,10):
            with self.assertRaises(ValueError):
                solver.complete([],depth,Counter())
        m = op.packed.Meter(limits=op.packed.Limits(storage=580))
        engine = op.CellSolver([[1,2],[-1,-2]],m)
        start = m.live
        with self.assertRaises(op.packed.LimitReached):
            engine.complete([],2,Counter())
        self.assertEqual(m.live,start)

    def test_column_orbits_require_full_signed_multiset_and_preserve_boundary(self):
        a, b = [13,41,907], [8,17,93]
        source = [a,b]+[[-x,-y] for x,y in zip(a,b)]
        axes = a+b
        diagonal = [9,18,36]
        others = [10,12,17,20,33,34]
        result = op.column_orbits(source,axes,diagonal+others)
        self.assertEqual(result['orbits'],[diagonal,others])
        self.assertEqual(len(result['permutations']),6)
        for orbit in result['orbits']:
            answers = set()
            for lane in orbit:
                facts = {n if lane & (1<<j) else -n for j,n in enumerate(axes)}
                answers.add(all(facts.intersection(c) for c in source))
            self.assertEqual(len(answers),1)
        # A repeated asymmetrical clause changes multiplicity. Dropping the
        # original instead also changes satisfiability in one diagonal cell.
        for edited in (source+[source[-1]],source[:-1]):
            result = op.column_orbits(edited,axes,diagonal)
            self.assertEqual(result['orbits'],[[9,18],[36]])
        self.assertEqual(op.column_orbits(source,axes,[9])['orbits'],[[9]])
        self.assertEqual(op.column_orbits(source,[13,8],[0,1])['orbits'],[[0],[1]])
        self.assertIsNone(op.column_orbits(source+[[13,41,7]],axes,[0]))
        self.assertIsNone(op.column_orbits(source+[[-777]],axes,[0]))

    def test_resume_order_and_partial_cover_recomposition(self):
        m = op.packed.Meter()
        table = op.cut.table({():1},[],m)
        source = [[71,-71],[93,-93],[1,2],[-1,2],[1,-2],[-1,-2]]
        axes,selectors = [93,71],[71,93]
        inherited = {'1':[1,0,0]}
        remaining = list(bench.cells_for_delta(table,inherited,selectors,m))
        self.assertEqual([i for i,_ in remaining],[2,3])
        solver = op.CellSolver(source,m)
        updates = {str(i):solver.complete(f,2,Counter()).evidence for i,f in remaining}
        combined = bench.merged(inherited,updates)
        self.assertEqual(op.cut.verify_cover(source,axes,combined,m,table_record=table,selectors=selectors),[])
        self.assertEqual(op.cut.verify_cover(source,axes,updates,m,table_record=table,selectors=selectors,
                                             partial=True),[1])
        with self.assertRaises(ValueError):
            bench.merged(inherited,inherited)
        for invalid in ('0','01','-1','4',True):
            with self.assertRaises(ValueError):
                bench.cells_for_delta(table,{invalid:[0]},selectors,m)
        with self.assertRaises(ValueError):
            op.cut.verify_cover(source,axes,dict(combined,**{'3':[0]}),m,table_record=table,selectors=selectors)
        self.assertEqual(op.source_axes(source,m),op.cut.source_axes(source,m))
        self.assertEqual(op.CellSolver([],m).complete([],0,Counter()).verdict,'sat')


if __name__=='__main__':
    unittest.main()
