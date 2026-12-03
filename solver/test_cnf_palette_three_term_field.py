"""Cross-check transported optima and sharp field-product counts."""
from functools import reduce
from itertools import product
from operator import xor
from random import Random
from unittest import TestCase

from experiments import measure_cnf_palette_three_term_field as panel


class ThreeTermFieldTests(TestCase):
    def test_dense_support_with_exponent_twenty(self):
        field = panel.prior.field_arithmetic()
        table,powers,trace,_ = field
        rng = Random(95417)
        for coefficient in range(1,64):
            scalars = [coefficient if e==20 else rng.randrange(1,64) for e in panel.prior.POWERS]
            phase_scalar = (0,1,32,33)[coefficient%4]
            phase = sum(trace[table[phase_scalar][row[21]]] << t for t,row in enumerate(powers))
            values = [reduce(xor,(table[c][row[e]] for c,e in zip(scalars,panel.prior.POWERS)))
                      for row in powers]
            fit = panel.codes.solve_refinement(phase,values,2,panel.meter())
            self.assertEqual((fit.joint_template,fit.templates_tried,fit.missed_labels),((),1,()))
            self.assertEqual(panel.wrong_labels(phase,values,2,fit,field),())
            c = (fit.slope_basis[0] >> 6) & 63
            for j,col in enumerate(fit.slope_basis):
                self.assertEqual((col >> 6) & 63,table[c][powers[1 << j][2]])

    def test_solve_in_source_chart(self):
        field = panel.prior.field_arithmetic()
        mul,powers,trace,_ = field
        for shift,phase_coefficient in ((1,1),(3,32),(13,33),(21,0)):
            values = []
            phase = 0
            for t in range(64):
                y = mul[t][powers[2][shift]]
                p = powers[y][12] ^ mul[5][powers[y][18]] ^ mul[51][powers[y][48]]
                values.append((mul[23][p] ^ powers[t][16] ^ powers[t][33]) << 18)
                phase |= (1 ^ trace[mul[phase_coefficient][powers[y][21]]] ^ trace[powers[t][11]]) << t
            fit = panel.codes.solve_refinement(phase,values,2,panel.meter())
            self.assertTrue(fit.orbit_parameters)
            self.assertEqual(panel.wrong_labels(phase,values,2,fit,field),fit.missed_labels)
            if phase_coefficient in (1,0):
                self.assertEqual(fit.missed_labels,())

    def test_quadratic_character_decides_minimum_count_independently(self):
        # Summing the character on all field vectors detects the signed type
        # and a nonvanishing square on the polar radical, without choosing pivots.
        rng = Random(95415)
        for width in (4,5,6):
            tables,mul,power = panel.generic_field(width)
            _,_,trace = tables
            size = 1 << width
            n = width-3
            degrees = [1 << i for i in range(2,width-1)]
            for sample in range(3):
                terms = [(i,j,rng.randrange(size)) for i in range(n) for j in range(i,n)
                         if i==j or sample!=0]
                bias = 0
                table = [[mul(a,b) for b in range(size)] for a in range(size)]
                for x in product(range(size),repeat=n):
                    sign = reduce(xor,(trace[table[c][table[x[i]][x[j]]]] for i,j,c in terms),0)
                    bias += 1-2*sign
                for parity in (0,1):
                    word = sum((reduce(xor,(trace[mul(c,power(t,degrees[i]+degrees[j]-1))]
                                            for i,j,c in terms),0) ^ (parity if t else 0)) << t
                               for t in range(size))
                    fit = panel.clean.minimum_products(word,width,tables,panel.meter())
                    h = fit.polar_rank//2
                    self.assertEqual(fit.pairs,h+(bias!=(1-2*parity)*size**(n-h)))

    def test_reject_outside_clean_code_and_check_sharp_family(self):
        tables,_,power = panel.generic_field(6)
        trace = tables[2]
        word = sum(trace[power(t,21)] << t for t in range(64))
        self.assertIsNone(panel.clean.minimum_products(word,6,tables,panel.meter()))
        records = panel.product_cases()
        self.assertTrue(all(row['pairs']==(row['width']-1)//2 for row in records
                            if row['kind']=='opposite_parity'))
