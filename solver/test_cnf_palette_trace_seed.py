"""Regression cases for exact-trace transport and the original physical correction."""
from random import Random
from unittest import TestCase

from experiments import cnf_palette_field_fiber as fiber
from experiments import measure_cnf_palette_trace_seed as panel


class TraceSeedTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = panel.previous.prior.field_arithmetic()

    def test_public_solver_recovers_previously_declined_rank_three_target(self):
        matrix = [[35,8,0,38],[3,5,0,13],[50,42,0,61],[12,5,0,43]]
        phase = 3987543202499179043
        data = panel.design.mixed_values(panel.SUPPORT,matrix,self.field)
        self.assertEqual(panel.paired.native(phase,data,2,self.field,strategy='rotated_row')['status'],'declined')
        fit = panel.paired.native(phase,data,2,self.field)
        self.assertEqual((fit['method'],fit['attempts'],len(fit['missed_labels'])),('trace_seed',1,1))

    def test_spare_high_axis_free_parameter_and_both_zero_control(self):
        rows = panel.controls(self.field)
        self.assertTrue(rows['saved_power16']['spare_power16'])
        self.assertNotIn(1,rows['fixed_parameter']['attainable_orbit19'])
        self.assertEqual(rows['fixed_parameter']['fit']['missed_labels'],())
        self.assertNotEqual(rows['both_middle_zero']['fallback'].get('method'),'trace_seed')

    def test_zero_d6_two_misses_and_off_support_routing(self):
        matrix = [[0,1,0,0],[0,2,0,2],[0,0,0,3],[0,0,0,0]]
        values = panel.design.mixed_values(panel.SUPPORT,matrix,self.field)
        target = panel.design.product_signs(values,self.field)^panel.cubic.trace_word(21,1,self.field)
        fit = panel.compare(target,values,2,self.field)
        self.assertEqual((fit['syndrome_rank'],fit['minimum_misses']),(0,2))
        outside = panel.design.mixed_values(panel.SUPPORT+(12,),[r+[1] for r in matrix],self.field)
        self.assertNotEqual(panel.paired.native(target,outside,2,self.field,strategy='trace_seed').get('method'),'trace_seed')

    def test_transport_in_even_extension_degree_and_all_pivot_positions(self):
        mul,power = panel.polynomial_field(4,0x13)
        inv = lambda x:power(x,14)
        elements = [r for r in range(16) if power(r,4)==r]
        for target in elements:
            value = panel.seed.trace_lift(target,4,mul,inv)
            self.assertTrue(value)
            self.assertEqual(value^power(value,4),target)
            for i in range(4):
                anchor = tuple(5 if i==j else 0 for j in range(4))
                original = (2,1,1,1)
                transform = panel.seed.prescribe(original,anchor,anchor,value,mul,inv)
                w = panel.seed.apply(original,transform,mul)
                self.assertEqual(mul(w[3-i],5),value)
                self.assertEqual(mul(w[0],w[3])^mul(w[1],w[2]),3)

    def test_nonconsecutive_and_flipped_pairs_after_section_change(self):
        field = self.field
        rng = Random(96011)
        tables = panel.six.field_tables(panel.paired.meter())
        checks = [field[1][u][21] | (field[1][u][27] << 6) for u in field[3]]
        for h in (0,1,6):
            matrix = panel.fixture(h,3,rng,field)
            data,_ = panel.cubic.translated(panel.design.mixed_values(panel.SUPPORT,matrix,field),rng,field)
            # Choose a reachable absolute phase even if the section already
            # carries a short coefficient. Construct its witness independently.
            measured = [rng.randrange(1 << 24) for _ in range(6)]
            varied = [a^b for a,b in zip(data,panel.paired.codes.binary_sums(measured))]
            phase = panel.design.product_signs(varied,field)^((1 << 64)-1)
            for slots in ((5,0),(1,4)):
                axes = [s for slot in slots for s in (slot,slot^1)]
                physical = [sum(((v >> (6*i)) & 63) << (6*s) for i,s in enumerate(axes)) for v in data]
                selector,slopes,method,tries = fiber.lift(phase^panel.design.product_signs(data,field),
                     physical,slots,tables,checks,panel.paired.meter(),free_low=True,trace_seed=True,syndrome_rank=2)
                self.assertEqual((method,tries),('trace_seed',1))
                self.assertTrue(all(c & ~sum(63 << (6*s) for s in axes)==0 for c in slopes))
                changes = [sum(((v >> (6*s)) & 63) << (6*i) for i,s in enumerate(axes))
                           for v in panel.paired.codes.binary_sums(slopes)]
                self.assertEqual(selector^panel.design.product_signs([v^w for v,w in zip(data,changes)],field),phase)

    def test_all_37_norm_constrained_trace_images_can_be_necessary(self):
        records = panel.catalog_witnesses(6,0x43,0)
        self.assertEqual((records['size'],records['verified_necessary_points']),(37,37))
