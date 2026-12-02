from dataclasses import replace
from itertools import product
from random import Random
import unittest

from experiments import cnf_exclusion_stars as stars
from experiments import measure_cnf_exclusion_stars as experiment


class ExclusionStarTests(unittest.TestCase):
    def setUp(self):
        self.rows,self.left,self.right = experiment.previous.collision()
        self.limits = stars.packed.Limits()
        self.bank = stars.Catalog()
        self.bank.learn_size(self.left,self.rows,stars.packed.Meter())

    def test_exact_relations_for_arbitrary_orientations_and_column_permutations(self):
        rng = Random(839)
        for _ in range(35):
            rows = [[x*rng.choice((-1,1)) for x in row] for row in self.rows]
            for row in rows:
                rng.shuffle(row)
            flat = sum(rows,[])
            src = [r.copy() for r in rows]
            src += [[-x,-y] for x,y in (rng.sample(flat,2) for _ in range(80))]
            src += [src[-1],src[-1][::-1],[-flat[0],flat[0]],[998,-998]]
            rng.shuffle(src)
            m = stars.packed.Meter()
            groups,demands = stars.index(src,m)
            matrix,_,_ = stars.coordinates(groups,demands,4,m)
            bound = stars.relations(groups,matrix,self.bank.layouts[5],m)
            self.assertEqual(bound,stars.options.slots.relations(src,matrix,stars.packed.Meter()))

    def test_full_checker_and_complete_placement_enumeration(self):
        rng = Random(1843)
        for raw in (self.left,self.right):
            for _ in range(10):
                src = [c[::-1] if rng.randrange(2) else c.copy() for c in raw]
                rng.shuffle(src)
                run,cert = stars.probe(self.bank,src,self.limits)
                self.assertIsNotNone(cert)
                proof,placement = cert
                yes = any(all(any(x in picks if x>0 else -x not in picks for x in c)
                              for c in src) for picks in product(*self.rows))
                self.assertEqual(run['verdict'],'sat' if yes else 'unsat')
                self.assertEqual(stars.options.classify(src,proof,stars.packed.Meter())[0],run['verdict'])
                if placement is not None:
                    experiment.old.parent.verify_model(src,proof['matrix'],placement)
                self.assertEqual(experiment.decode(src,experiment.encode(src,proof['matrix'])),proof)

    def test_repair_updates_the_returned_coordinates_for_both_verdicts(self):
        for raw,expected in ((self.left,'unsat'),(self.right,'sat')):
            matrix=[r.copy() for r in self.rows]
            matrix[-1][:3]=matrix[-1][1:3]+matrix[-1][:1]
            lower,links=stars.options.slots.relations(raw,matrix,stars.packed.Meter())
            verdict,placement,moves=stars.decide_matrix(lower,links,matrix,stars.packed.Meter())
            self.assertTrue(moves)
            self.assertEqual(verdict,expected)
            self.assertEqual(matrix,self.rows)
            if placement is not None:
                experiment.old.parent.verify_model(raw,matrix,placement)

    def test_all_incoming_first_demand_and_isolated_wide_suffix(self):
        pivot = {-x for x in self.rows[0]}
        raw = [c[::-1] if len(c)==2 and c[0] in pivot else c for c in self.left]
        raw.remove(self.rows[-1])
        raw.append(self.rows[-1])
        run,cert = stars.probe(self.bank,raw,self.limits,fanout=1)
        self.assertIsNotNone(cert)
        self.assertGreater(run['pivot_row'],0)
        self.assertEqual(run['verdict'],'unsat')

    def test_unrecognized_records_remain_open(self):
        for clause in ([-1,-1],[0,0],[True,-3],[-1,False],[0,-3],[-1,-700],[-700,-3],
                       [800,801],[1],[],[-1,2**70],[1,2,3,4],None):
            with self.subTest(clause=clause):
                run,cert=stars.probe(self.bank,self.left+[clause],self.limits)
                self.assertEqual((run['verdict'],cert),('open',None))
        for row in ([1,1,2,3],[1,-1,2,3],[-5,1,2,3]):
            self.assertIsNone(stars.probe(self.bank,[row]+self.left[1:],self.limits)[1])

    def test_storage_and_work_caps_and_shared_layout(self):
        layout=self.bank.layouts[5]
        start=self.bank.words
        self.bank.learn_size(self.right,self.rows,stars.packed.Meter(history=start))
        self.assertIs(self.bank.layouts[5],layout)
        self.assertEqual(self.bank.words,start+7)
        for field in ('work','storage'):
            limit = replace(self.limits, **{field: 6 if field=='work' else self.bank.words+515})
            run,cert=stars.probe(self.bank,self.left,limit)
            self.assertEqual((run['stop'],cert),(field,None))
        tiny = stars.Catalog()
        with self.assertRaises(stars.packed.LimitReached):
            tiny.learn_size(self.left,self.rows,stars.packed.Meter(limits=replace(self.limits,work=10)))
        self.assertFalse(tiny.layouts)
        self.assertFalse(tiny.donors)
