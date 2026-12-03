"""Regression cases for orbit counting, split minimizers, and the rank-three tree proof."""
import json
from pathlib import Path
from unittest import TestCase

from experiments import measure_cnf_palette_cubic_eight as study


class EightBitCubicTests(TestCase):
    def test_burnside_checks_lower_dimensions_and_eight(self):
        for n,wanted in ((3,2),(5,3),(6,6),(7,12),(8,32),(9,349)):
            result = study.census.count_orbits(n)
            self.assertEqual(result['orbits'],wanted)
            self.assertEqual(sum(result['fixed_dimension_masses'].values()),result['group_order'])

    def test_shared_slices_equal_flat_search_on_small_cores(self):
        for name in ('one triple','two-pair hinge','56 seeds','f6'):
            law = study.prior.find.law_for(study.prior.find.FAMILIES[name])
            split,_ = study.paired.nearest(law,study.meter())
            flat = study.paired.minima.nearest(law,study.meter())
            self.assertEqual((split.distance,set(split.seeds)),(flat.distance,set(flat.seeds)))

    def test_recover_every_seed_on_alternate_eight_bit_slice(self):
        law = study.prior.find.law_for(study.FAMILIES[25])
        run = study.meter()
        nearest,report = study.paired.nearest(law,run)
        check = study.audit_local(law,nearest,report['normal'])
        self.assertEqual((nearest.distance,nearest.count,check['all_seeds_checked']),(88,28672,112))
        self.assertNotEqual(report['normal'],check['selector'])
        self.assertLess(run.work,24000000)

    def test_tensor_transport_in_both_bases(self):
        a = study.prior.find.law_for(study.FAMILIES[25])
        b = study.prior.find.law_for((7,25,97,42,146,194,140,164,152))
        run = study.meter()
        matrix = study.transport.tensor_map(a,b,run)
        self.assertIsNotNone(matrix)
        points = study.paired.symmetry.point_images(matrix,8,run)
        study.paired.symmetry.quadratic_delta(a,points,study.paired.minima.truth_axes(8,run),run,other=b)
        # 18 and 29 have identical contraction-rank histograms.
        a,b = (study.prior.find.law_for(study.FAMILIES[i]) for i in (18,29))
        self.assertIsNone(study.transport.tensor_map(a,b,study.meter()))

    def test_tree_width_and_invalid_descriptions(self):
        checks = study.interface_checks()
        self.assertEqual(checks['odd_odd_numerator'],20)
        self.assertEqual({row['depth'] for row in checks['trees'] if row['copies']==32},{5,31})
        for row in checks['trees']:
            self.assertEqual(row['certified'],row['ports']==3)
        for neighbors,blocks,tree in (([2,0],[1,2],(0,1)),([2,1],[1,2],(1,1)),
                                      ([2,1],[1,2],0),([2,1],[3,1],(0,1))):
            with self.assertRaises(ValueError):
                study.cuts.inspect_tree(neighbors,blocks,tree,study.meter())

    def test_quartet_requires_combining_cuts(self):
        path = Path(study.__file__).parent/'results/cnf-palette-cubic-eight/build.json'
        rows = {int(i):row for i,row in json.loads(path.read_text())['donors'].items()}
        four,five = study.block_frontiers(rows)
        self.assertEqual(four['single_cut_unresolved'],[(24,24,24,24)])
        self.assertEqual(four['balanced_candidate_ranks'],[4])
        self.assertEqual(four['plane_patterns_excluded'],{4:3,5:96,6:256})
        self.assertEqual(four['certified_after_all_cuts'],8855)
        self.assertEqual((five['certified'],len(five['unresolved'])),(42280,224))

    def test_one_shared_budget_from_physical_table(self):
        result = study.withheld_table()
        self.assertEqual((result['distance'],result['count']),(88,28672))
        self.assertLess(result['combined']['work'],24000000)
        self.assertEqual(result['single_entry_control']['status'],'declined')
