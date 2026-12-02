from dataclasses import replace
from itertools import product
from random import Random
import unittest

from experiments import cnf_degree_retrieval as rule
from experiments import measure_cnf_degree_retrieval as measure


class DegreeRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.rows, self.left, self.right = measure.collision()
        self.limits = rule.packed.Limits()

    def profile(self, source):
        return rule.profile(source, rule.packed.Meter())

    def test_degree_preserving_switch_changes_satisfiability(self):
        self.assertEqual(self.profile(self.left), self.profile(self.right))
        hits = []
        for source in (self.left, self.right):
            count = 0
            for selection in product(*self.rows):
                truth = {x if x in selection else -x for row in self.rows for x in row}
                count += all(truth.intersection(c) for c in source)
            hits.append(count)
        self.assertEqual(hits[0], 0)
        self.assertGreater(hits[1], 0)
        bank = rule.Index(0)
        bank.learn(self.left, self.limits)
        bank.learn(self.right, self.limits)
        for degrees in (True, False):
            self.assertEqual(bank.nominate(self.right, rule.packed.Meter(), degrees=degrees), (0,[0,1]))

    def test_dense_reference_invariance_and_sparse_distance(self):
        rng = Random(2602)
        original = self.right + [self.right[-1]] * 3
        variables = [x for row in self.rows for x in row]
        mapping = {x:y*rng.choice((-1,1)) for x,y in zip(variables,rng.sample(range(100,999),len(variables)))}
        raw = [[mapping[abs(x)] * (1 if x>0 else -1) for x in c] for c in original]
        rng.shuffle(raw)
        for c in raw:
            rng.shuffle(c)
        profile = self.profile(raw)
        self.assertEqual(self.profile(original), profile)
        h,w,dense = measure.dense(raw)
        self.assertEqual(profile.entries, tuple((i,x-h+1) for i,x in enumerate(dense) if x!=h-1))
        other = self.left[:-5]
        dense_other = measure.dense(other)[2]
        self.assertEqual(rule.distance(profile,self.profile(other),rule.packed.Meter()),
                         sum(abs(x-y) for x,y in zip(dense,dense_other,strict=True)))

    def test_declines_malformed_or_unsupported_degree_input(self):
        for raw in ([], [()], [[1]], [[True,2,3]], [[0,2,3]], [[1,2,-1]],
                    [[1,2,3],[4,5,6,7]], [[1,2,3],[4,5,-2]], [[1,2,3],[1,-2]],
                    [[1,2,3],[-1,-4]], [[1,2,3],[-1,False]], [[1,2,2**64]]):
            with self.subTest(raw=raw):
                self.assertIsNone(self.profile(raw))
        bank = rule.Index(0)
        bank.learn(self.left, self.limits)
        self.assertEqual(bank.nominate([[1,2,3]],rule.packed.Meter(),degrees=False), (None,[]))

    def test_work_and_storage_stops_leave_bank_intact(self):
        bank = rule.Index(50)
        bank.learn(self.left, self.limits)
        state = (list(bank.donors),bank.words)
        for limits, kind in ((replace(self.limits, work=5),'work'),
                             (replace(self.limits, storage=bank.words+520),'storage')):
            with self.assertRaises(rule.packed.LimitReached) as stop:
                bank.learn(self.right, limits)
            self.assertEqual(stop.exception.resource,kind)
            self.assertEqual((bank.donors,bank.words),state)
            result, proof = rule.probe(bank,self.right,limits,degrees=True)
            self.assertEqual((result['verdict'],result['stop'],proof), ('open',kind,None))

    def test_catalog_keeps_only_shape_and_abstains_from_degree_scoring(self):
        bank = rule.Index(0)
        meter = rule.packed.Meter(history=bank.words)
        bank.learn_size(self.left, self.rows, meter)
        self.assertEqual(bank.words, 11)
        self.assertEqual(meter.work, 9)
        self.assertEqual(bank.nominate(self.right, meter, degrees=False), (0,[0]))
        self.assertEqual(bank.nominate(self.right, meter, degrees=True), (None,[]))

    def test_width_probe_reaches_middle_record(self):
        for n in range(1,9):
            for i in range(n):
                rows = [[-1,-2]] * n
                rows[i] = [1,2,3]
                self.assertEqual(rule.first_width(rows,rule.packed.Meter()), 3)
