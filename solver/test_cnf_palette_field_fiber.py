"""Verify lifted field slopes against source signs, including non-cubic phases."""
from random import Random
from unittest import TestCase

from experiments import cnf_palette_field_fiber as fiber
from experiments import measure_cnf_palette_paired_field as panel


class FieldFiberTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = panel.prior.field_arithmetic()

    def product_signs(self, values, copies):
        table,_,trace,inverse = self.field
        result = 0
        for t,point in enumerate(values):
            product = 0
            for _ in range(copies):
                product ^= table[point & 63][(point >> 6) & 63]
                point >>= 12
            result |= trace[table[inverse[t]][product]] << t
        return result

    def test_planted_targets_with_dense_coefficients_and_permuted_partners(self):
        table,powers,_,_ = self.field
        rng = Random(95568)
        for copies,slots,method in ((3,(1,2,5),'core_plane'),
                                    (4,tuple(range(8)),'mixed_fiber'),
                                    (6,(0,1,3,4,5,7,9,10,11),'core_plane')):
            for _ in range(5):
                values = [0]*64
                for slot in slots:
                    coeffs = [rng.randrange(64) for _ in panel.EXPONENTS]
                    for t,row in enumerate(powers):
                        value = 0
                        for coeff,e in zip(coeffs,panel.EXPONENTS):
                            value ^= table[coeff][row[e]]
                        values[t] |= value << (6*slot)
                planted = panel.codes.binary_sums([rng.getrandbits(12*copies) for _ in range(6)])
                phase = self.product_signs([v^p for v,p in zip(values,planted)],copies)
                phase ^= panel.prior.six.truth((0,3,34))
                fit = panel.native(phase,values,copies,self.field,strategy='fiber')
                self.assertEqual((fit['method'],fit['missed_labels']),(method,()))

    def test_uniform_draws_satisfy_the_conditioned_syndrome(self):
        _,powers,trace,inverse = self.field
        meter = panel.meter()
        tables = panel.prior.six.field_tables(meter)
        checks = [powers[z][21] | (powers[z][27] << 6) for z in inverse]
        base = [(r[20] | (r[10] << 6))*sum(1 << (12*i) for i in range(4)) for r in powers]
        word = sum(trace[r[19]] << t for t,r in enumerate(powers))
        rng = Random(95569)
        draws = []
        def draw(width):
            draws.append(width)
            return rng.getrandbits(width)
        selector,slopes,method,attempts = fiber.lift(word,base,(0,2,4,6),tables,checks,meter,draw_bits=draw)
        self.assertEqual(method,'mixed_fiber')
        self.assertEqual(attempts,len(draws))
        self.assertTrue(all(91<=d<96 for d in draws))
        fit = panel.codes.NativeSolution(selector,slopes,(),0,0)
        phase = word ^ self.product_signs(base,4)
        self.assertEqual(panel.prev.prev.wrong_labels(phase,base,4,fit,self.field),())

    def test_alternate_core_plane_and_rotated_two_axis_chart(self):
        table,powers,trace,_ = self.field
        word = sum(trace[table[2][r[27]]] << t for t,r in enumerate(powers))
        single = [r[20] for r in powers]
        plane = panel.codes.solve_refinement(word,single,3,panel.meter(),joint_slopes='fiber')
        self.assertEqual((plane.prescribed_method,plane.templates_tried,plane.clean_pairs_used),('core_plane',2,1))
        self.assertEqual(panel.prev.prev.wrong_labels(word,single,3,plane,self.field),())
        values = [r[10] | ((r[18]^r[20]^r[40]) << 12) for r in powers]
        fit = panel.native(11574251045037015040,values,2,self.field,strategy='fiber')
        self.assertEqual((fit['method'],fit['attempts'],fit['missed_labels']),('paired_span',13,()))

    def test_all_three_distances_on_four_two_sided_pairs(self):
        _,powers,trace,_ = self.field
        phase = sum(trace[r[21]] << t for t,r in enumerate(powers))
        for e,expected in ((6,0),(12,1),(10,2)):
            values = [r[e]*sum(1 << (6*i) for i in range(8)) for r in powers]
            for strategy in ('fiber',True):
                with self.subTest(power=e,strategy=strategy):
                    fit = panel.native(phase,values,4,self.field,strategy=strategy)
                    self.assertEqual(len(fit['missed_labels']),expected)
