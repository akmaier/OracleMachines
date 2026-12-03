"""Regression tests for the coupling certificate and the hidden tensor decomposition."""
from itertools import product
import json
import unittest

from experiments import measure_cnf_palette_cubic_sums as study

sums = study.sums
previous = study.previous


class CubicSumTests(unittest.TestCase):
    def test_exact_walsh_proof_and_corrupt_controls(self):
        baseline,_ = study.donor('rank-seven extension')
        nearest,report = study.load_proved_donor(baseline.law)
        self.assertCountEqual(nearest.seeds,baseline.seeds)
        self.assertEqual(nearest.distance,40)
        self.assertEqual(report['quadratic_classes'],16384)
        data = json.loads(study.PROOF.read_bytes())
        data['representatives'][0]['atoms'][0][1] = '1'
        with self.assertRaises(ValueError):
            study.phase.compile_donor(baseline.law,data,study.meter())
        data = json.loads(study.PROOF.read_bytes())
        data['representatives'].pop()
        with self.assertRaises(ValueError):
            study.phase.compile_donor(baseline.law,data,study.meter())

    def test_exact_seven_bit_certificate(self):
        nearest,report = study.donor('rank-seven extension')
        self.assertEqual(report['ranks'],{0:1,2:1,4:30,6:96})
        self.assertEqual(report['certified_through'],4)
        self.assertEqual(report['steps'][-1]['unresolved_ranks'],[3])
        self.assertEqual(report['flat_energy_bounds'],[2688,3328,4608,5120,6144,8192,12288,16384])
        self.assertEqual(sum(study.rank_matrix_count(7,h) for h in range(8)),1<<49)
        with self.assertRaises(ValueError):
            sums.coupling_certificate(nearest,0,study.meter())

    def test_every_physical_lift_for_two_mixed_triples(self):
        donor,_ = study.donor('one triple')
        for seed in range(3):
            polynomial,affine,groups,noise = study.fixture(6,(7,),3,2,seed,'linear')
            law = study.core.factor(polynomial,study.meter())
            blocks = sums.recover(law,donor,study.meter())
            self.assertIsNotNone(blocks)
            found = set()
            axes = previous.axes(6)
            truth = study.physical_truth(6,(7,),groups,noise)
            for x,y in product(range(8),repeat=2):
                q = blocks.lift([(0,x),(0,y)],study.meter())
                found.add(previous.packed_edges(q.edges.neighbors,q.slope^affine,q.constant,axes,(1<<64)-1))
            self.assertEqual(found,previous.reference_nearest(truth,6,axes))
            with self.assertRaises(ValueError):
                blocks.lift([(0,8)],study.meter())

    def test_mixed_and_missing_two_block_law(self):
        nearest,report = study.donor('rank-seven extension')
        for perturb in (False,True):
            row = study.test_instance('rank-seven extension',2,14,'linear',90318,
                                      nearest,report['certified_through'],perturb=perturb)
            self.assertEqual(row['status'],'declined' if perturb else 'recovered')
            if not perturb:
                self.assertEqual(row['separable_distance'],7040)
                self.assertEqual(row['separable_backgrounds'],11264**2)
