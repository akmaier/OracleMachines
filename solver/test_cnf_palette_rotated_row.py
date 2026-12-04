"""Regression cases for transverse high seeds and the residual binary or field fit."""
from random import Random
from unittest import TestCase

from experiments import measure_cnf_palette_rotated_row as panel


class RotatedRowTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = panel.previous.prior.field_arithmetic()

    def test_each_of_four_orientations_can_be_forced_for_each_seed_rank(self):
        rows = panel.sharp_orientations(self.field)
        self.assertEqual([r['original_fit']['rotations'] for r in rows],[1,2,3,4]*2)

    def test_zero_seed_spare_axis_and_one_bit_quadratic_cross_term(self):
        row = panel.boundaries(self.field)
        self.assertTrue(row['sparse_zero_seed']['fit']['spare_axis_added'])
        self.assertGreater(row['missing_binary_pair']['fit']['binary_polar_tests'],0)
        self.assertEqual(row['saved_rank_three']['fit']['missed_labels'],())
        repaired = row['saved_rank_three']['rotated_bad_seed']
        self.assertEqual((repaired['rotation_vectors_tested'],repaired['rank_with_selectors']),(2,42))
        self.assertNotEqual(row['zero_d18']['fallback']['method'],'rotated_row')

    def test_default_recovers_previously_declined_rank_three_target(self):
        matrix = [[42,38,58,25],[42,10,27,50],[48,26,35,55],[56,38,58,24]]
        phase = 16041128540370865460
        values = panel.prior.prior.mixed_values(panel.SUPPORT,matrix,self.field)
        old = panel.paired.native(phase,values,2,self.field,strategy='cubic_quotient')
        self.assertEqual(old['status'],'declined')
        actual = panel.paired.native(phase,values,2,self.field)
        self.assertEqual((actual['method'],actual['attempts']),('rotated_row',1))
        self.assertEqual(len(actual['missed_labels']),panel.previous.original_distance(values,phase,2,self.field)[1])

    def test_shifted_sections_and_nonconsecutive_oriented_pairs(self):
        rng = Random(95910)
        for h in (0,1,6):
            matrix = panel.fixture(h,63,rng,self.field)
            data,_ = panel.prior.translated(panel.prior.prior.mixed_values(panel.SUPPORT,matrix,self.field),
                                            rng,self.field)
            clean = panel.prior.trace_word(31,35,self.field)^panel.prior.trace_word(23,13,self.field)
            phase = panel.prior.prior.product_signs(data,self.field)^clean^((1 << 64)-1)
            for slots in ((5,0),(1,4)):
                self.assertIn(panel.supplied_lift(phase,data,self.field,slots)['rotations'],range(1,5))

    def test_nonzero_forbidden_column_uses_existing_routes(self):
        matrix = panel.fixture(0,7,Random(95911),self.field)
        data = panel.prior.prior.mixed_values(panel.SUPPORT+(12,),[row+[1] for row in matrix],self.field)
        result = panel.paired.native(0,data,2,self.field,strategy='rotated_row')
        self.assertNotEqual(result.get('method'),'rotated_row')
        if result['status']=='checked':
            self.assertEqual(len(result['missed_labels']),panel.previous.original_distance(data,0,2,self.field)[1])

    def test_single_pair_high_factor_can_need_the_second_axis(self):
        # A nonzero high diagonal with mu=0 has B_8=0 and occupies one pair.
        data = panel.prior.prior.mixed_values((18,),[[1],[1],[1],[1]],self.field)
        clean = panel.prior.trace_word(31,1,self.field)^panel.prior.trace_word(7,27,self.field)
        result = panel.compare(panel.prior.prior.product_signs(data,self.field)^clean,data,2,self.field)
        self.assertTrue(result['spare_axis_added'])
        self.assertEqual(result['missed_labels'],())
