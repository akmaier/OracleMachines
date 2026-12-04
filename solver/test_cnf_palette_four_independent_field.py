"""Regression cases for full four-column charts and the exceptional cubic-row lift."""
from fractions import Fraction
from random import Random
from unittest import TestCase

from experiments import cnf_palette_field_fiber as fiber
from experiments import cnf_palette_low_field_characters as low
from experiments import measure_cnf_palette_four_independent_field as panel


class FourColumnTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = panel.prev.prior.field_arithmetic()

    def test_signed_cancellation_still_has_exact_witness(self):
        item = panel.signed_parity(self.field)
        self.assertEqual(sum(map(Fraction,item['normalized_contributions'][:2])),0)
        self.assertEqual(Fraction(item['normalized_mass']),Fraction(4095,262144))
        self.assertEqual((item['fit']['attempts'],item['fit']['missed_labels']),(1,()))

    def test_full_rank_and_dependent_cubic_rows_after_section_changes(self):
        for row in panel.hard_targets(self.field):
            self.assertEqual(row['syndrome_rank'],2)
            self.assertEqual([x['minimum_misses'] for x in row['tests']].count(0),4)
            self.assertTrue(all(x['fit']['method']=='cubic_row' for x in row['tests']))

    def test_classifier_requires_exact_support_and_field_independence(self):
        rng = Random(95711)
        matrix = panel.full_matrix(rng,self.field)
        support = (12,18,40,48)
        def classify(exps,rows):
            run = panel.prev.paired.meter()
            data = panel.mixed_values(exps,rows,self.field)
            tables = panel.prev.prior.six.field_tables(run)
            return low.certificate(data,(0,2),tables,run,classify_support=True)
        self.assertTrue(classify(support,matrix)['four_independent'])
        duplicate = [row[:3]+[row[0]] for row in matrix]
        self.assertFalse(classify(support,duplicate)['four_independent'])
        self.assertFalse(classify(support+(6,),[row+[1] for row in matrix])['four_independent'])
        self.assertIsNone(classify(support+(7,),[row+[1] for row in matrix]))

    def test_nonconsecutive_and_reoriented_physical_pairs(self):
        rng = Random(95712)
        _,powers,_,inverse = self.field
        tables = panel.prev.prior.six.field_tables(panel.prev.paired.meter())
        checks = [powers[t][21] | (powers[t][27] << 6) for t in inverse]
        support = (6,10,18,34)
        for slots in ((5,0),(1,4)):
            axes = [s for slot in slots for s in (slot,slot^1)]
            packed = panel.mixed_values(support,panel.full_matrix(rng,self.field),self.field)
            base = [sum(((v >> (6*i)) & 63) << (6*s) for i,s in enumerate(axes)) for v in packed]
            word = (1 << 64)-2
            selector,correction,method,count = fiber.lift(word,base,slots,tables,checks,panel.prev.paired.meter(),
                                                          free_low=True,four_columns=True,syndrome_rank=2)
            self.assertEqual((method,count),('cubic_row',1))
            delta = panel.prev.paired.codes.binary_sums(correction)
            back = [sum(((v >> (6*s)) & 63) << (6*i) for i,s in enumerate(axes)) for v in delta]
            self.assertEqual(selector^panel.product_signs(packed,self.field)^
                             panel.product_signs([x^y for x,y in zip(packed,back)],self.field),word)
            self.assertTrue(all(v & ~sum(63 << (6*s) for s in axes)==0 for v in correction))

    def test_public_default_checks_previous_fifth_trial_case(self):
        matrix = ((18,15,24,19),(26,18,47,40),(56,31,33,31),(56,4,41,53))
        values = panel.mixed_values((6,10,18,34),matrix,self.field)
        fit = panel.prev.paired.native(7254802511925988787,values,2,self.field)
        self.assertEqual((fit['method'],fit['attempts'],fit['missed_labels']),('cubic_row',1,()))

        # The default can freeze a third fully occupied pair at its initial
        # syndrome assignment even when it carries all ten intrinsic terms.
        rng = Random(95713)
        for axis in (4,5):
            side = panel.prev.paired.prev.field_values(panel.EXPONENTS,[rng.randrange(64) for _ in panel.EXPONENTS],
                                                    self.field)
            values = [v^(c << (6*axis)) for v,c in zip(values,side)]
        phase = rng.getrandbits(64)
        _,distance = panel.prev.original_distance(values,phase,3,self.field)
        extended = panel.prev.paired.native(phase,values,3,self.field)
        self.assertEqual((extended['method'],len(extended['missed_labels'])),('cubic_row',distance))

    def test_eight_trial_decline_is_repaired_on_original_labels(self):
        matrix = ((41,15,28,40),(54,46,48,14),(43,63,39,35),(44,60,33,8))
        phase = 12148935669047167079
        values = panel.mixed_values((6,10,18,34),matrix,self.field)
        old = panel.prev.paired.native(phase,values,2,self.field,strategy='low_fiber')
        self.assertEqual(old['status'],'declined')
        _,distance = panel.prev.original_distance(values,phase,2,self.field)
        fit = panel.prev.paired.native(phase,values,2,self.field)
        self.assertEqual((fit['method'],fit['attempts'],len(fit['missed_labels'])),('cubic_row',1,distance))
