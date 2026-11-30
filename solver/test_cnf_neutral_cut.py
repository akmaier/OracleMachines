from itertools import product
import unittest

from experiments import cnf_neutral_cut as op
from experiments import measure_cnf_neutral_cut as bench


class NeutralCutTests(unittest.TestCase):
    def test_exhaustive_cell_meaning_and_scalar_closure(self):
        rows = [(), (7,), (-7, 91), (91, -101), (-91, 101), (-101, -7)]
        names = (7, 91, 101)
        for family in range(1 << len(rows)):
            bank = {c:sum(1 << w for w in range(4) if family & (1 << ((i+w)%len(rows))))
                    for i,c in enumerate(rows)}
            bank = {c:t for c,t in bank.items() if t}
            cut = [91]
            table = op.table(bank,cut,op.packed.Meter())
            self.assertEqual(table,op.table(bank,cut,op.packed.Meter(),checking=True))
            for lane in range(8):
                world = lane // 2
                branch = [c for c,t in bank.items() if t & (1 << world)]
                given = [91 if lane % 2 else -91]
                closure = bench.scalar_cell(branch,given)
                dead = bool(table['dead'] & (1 << lane))
                self.assertEqual(dead, closure is None)
                implied = {-l for l,m in table['false_literals'] if m & (1 << lane)}
                self.assertEqual(implied,closure or set())
                for values in product((False, True), repeat=3):
                    facts = {n if val else -n for n,val in zip(names,values)}
                    if given[0] in facts and all(facts.intersection(c) for c in branch):
                        self.assertFalse(dead)
                        self.assertTrue(implied <= facts)

    def test_partial_branch_membership_and_long_clause_edits(self):
        root = {(2,):1, (1,2):8, (2,3,4,5,6):15, (-2,3):15}
        # A retained delta supplies a disjoint membership for the same clause.
        steps = [dict(pivot=8,adds=[[2,2],[8,1,-6],[4,3,4,5,6,7]])]
        view = op.history.HistoryView(root,steps,range(1,8),op.packed.Meter())
        rows = op.neutral_kernel(view,1)
        self.assertEqual(rows,{(2,):3,(-2,3):15})
        record = op.table(rows,[],view.meter)
        self.assertEqual(dict(record['false_literals']),{-3:3,-2:3})
        cold = op.table({**rows,(2,):1},[],op.packed.Meter(),checking=True)
        self.assertNotEqual(cold,record)
        # Two assignments agree on the neutral conditions. Only one can satisfy the source.
        c = op.SourceCompletion([[-2,3],[1,2,3,4,5]],op.packed.Meter())
        self.assertIsNone(c.model([-1,-2,-3,-4,-5],0))
        valid = c.model([1,-2,-3,-4,-5],0)
        self.assertTrue(op.checked_model([[-2,3],[1,2,3,4,5]],valid,op.packed.Meter()))

    def test_exhaustive_source_models_and_inconclusive_depth(self):
        rows = [(), (3,), (-3,7), (7,-7), (-7,11), (-11,-3), (3,3)]
        names = (3,7,11)
        for family in range(1 << len(rows)):
            source = [c for i,c in enumerate(rows) if family & (1 << i)]
            m = op.packed.Meter()
            engine = op.SourceCompletion(source,m)
            for assumptions in ([], *([n] for n in engine.names), *([-n] for n in engine.names)):
                known = any(all(l in facts for l in assumptions) and all(facts.intersection(c) for c in source)
                            for values in product((False,True),repeat=3)
                            for facts in [{n if val else -n for n,val in zip(names,values)}])
                model = engine.model(assumptions,3)
                self.assertEqual(model is not None,known)
                if known:
                    self.assertTrue(op.checked_model(source,model,m))
        c = op.SourceCompletion([[1,2],[-1,-2]],op.packed.Meter())
        self.assertIsNone(c.model([],0))
        self.assertIsNotNone(c.model([],1))

    def test_cut_order_and_limits(self):
        measured = op.packed.Meter()
        rows = {(1,3):3, (-1,):3, (2,):3, (-2,3):3, (-3,4):4}
        self.assertEqual(op.choose_cut(rows,measured),op.choose_cut(dict(reversed(rows.items())),measured))
        for cut in ([1,1],[0],list(range(1,6))):
            with self.assertRaises(ValueError):
                op.table(rows,cut,measured)
        with self.assertRaises(op.packed.LimitReached):
            op.SourceCompletion([list(range(1,66))],measured)
        limits = op.packed.Limits(pairs=0,work=120,storage=2000)
        with self.assertRaises(op.packed.LimitReached):
            op.table(rows,[1,2,3,4],op.packed.Meter(limits=limits))

    def test_transfer_through_actual_elimination_on_every_small_source(self):
        four = bench.prior.ordinary.four
        clauses = [(1,3,5),(-1,-3,6),(2,-3,-5),(-2,3,-6),(4,5),(-4,-6),(5,6),(-5,-6)]
        assignments = [{n if bit else -n for n,bit in enumerate(values,1)}
                       for values in product((False,True),repeat=6)]
        for family in range(1 << len(clauses)):
            source = [c for i,c in enumerate(clauses) if family & (1 << i)]
            root = four.specialize(source,[1,2])
            size = four.payload(root)
            _, delta, _ = four.advance(four.State(root,0,size,size),3,op.packed.Limits())
            m = op.packed.Meter()
            view = op.history.HistoryView(root,[delta],(4,5,6),m)
            bank = op.neutral_kernel(view,4)
            table = op.table(bank,[5],m)
            live = dict(op.cells(table,[1,2],m))
            for facts in assignments:
                if all(facts.intersection(c) for c in source):
                    lane = 4*int(1 in facts) + 2*int(2 in facts) + int(5 in facts)
                    self.assertIn(lane,live)
                    self.assertTrue(set(live[lane]) <= facts)

    def test_complete_and_partial_covers_reject_missing_or_forged_conflicts(self):
        # The last two raw clauses have duplicate literals and a tautology.
        source = [[1,2], [1,-2], [-1,2], [-1,-2], [1,1,2], [8,-8]]
        m = op.packed.Meter()
        engine = op.SourceCompletion(source,m)
        trace = []
        self.assertIsNone(engine.model([],1,trace))
        self.assertEqual(op.verify_cover(source,[],{'0':trace},m),[])
        self.assertEqual(op.verify_cover(source,[8],{'1':trace},m,partial=True),[0])
        for trees in ({'0':[0]}, {'0':trace[:-1]}, {'0':trace+[0]}, {'0':[True,0,0]}, {}):
            with self.assertRaises(ValueError):
                op.verify_cover(source,[],trees,m)
        with self.assertRaises(ValueError):
            op.verify_cover(source,[8],{'2':trace},m,partial=True)
        with self.assertRaises(ValueError):
            op.verify_cover(source[:-3],[],{'0':trace},m)
        with self.assertRaises(ValueError):
            op.verify_cover(source,[8],{'0':[8,0,0],'1':trace},m)

    def test_raw_witness_binds_unused_names_and_types(self):
        source = [(1,-1,2),(17,17)]
        m = op.packed.Meter()
        witness = op.SourceCompletion(source,m).model([],0)
        self.assertTrue(op.checked_model(source,witness,m))
        for bad in (dict(witness,names=[1,17],values=[False,True]),
                    dict(witness,names=[1,2,17,19],values=[False,True,True,False]),
                    dict(witness,values=[False,False,1])):
            with self.assertRaises(ValueError):
                op.checked_model(source,bad,m)
        record = op.table({():1},[],m)
        self.assertFalse(bench.same_table(record,dict(record,dead=True)))

    def test_partial_source_trees_with_neutral_world_refutations(self):
        # A neutral contradiction excludes world 0. Every other world survives.
        m = op.packed.Meter()
        live = op.table({():1},[],m)
        src = [(-3,3),(-7,7),()]
        self.assertEqual(op.verify_cover(src,[7,3],{'2':[0]},m,table_record=live,
                         selectors=[3,7],partial=True),[1,3])
        with self.assertRaises(ValueError):
            op.verify_cover(src,[7,3],{'0':[0]},m,table_record=live,selectors=[3,7],partial=True)

    def test_all_lanes_live_or_dead_and_boundary_order(self):
        for cut in ([],[7,11,15,19]):
            m = op.packed.Meter()
            valid = op.table({},cut,m)
            cases = list(op.cells(valid,[101,103],m))
            size = 1 << len(cut)
            self.assertEqual(len(cases),4*size)
            keys = {tuple(sorted(set(a))) for _,a in cases}
            self.assertEqual(len(keys),4*size)
            self.assertIn(101,cases[2*size][1])
            self.assertIn(-103,cases[2*size][1])
            invalid = op.table({():15},cut,m)
            self.assertEqual(list(op.cells(invalid,[101,103],m)),[])


if __name__ == '__main__':
    unittest.main()
