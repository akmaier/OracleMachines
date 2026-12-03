"""Cross-check prescribed slopes, arbitrary support and all relative-trace cases."""
from functools import reduce
from itertools import product
from operator import xor
from random import Random
from unittest import TestCase

from experiments import measure_cnf_palette_four_term_field as panel

previous = panel.prev


class FourTermFieldTests(TestCase):
    def test_ten_independent_marks_and_one_spare(self):
        row = panel.ten_marks()
        self.assertEqual((row['method'],row['misses']),('one_spare',()))

    def test_prescribed_factor_character_and_physical_slopes(self):
        rng = Random(95461)
        for width in (4,5):
            tables,mul,power = previous.generic_field(width)
            trace = tables[2]
            size = 1 << width
            core = [1 << j for j in range(2,width-1)]
            for trial in range(5):
                right = [rng.randrange(size) for _ in range(width)]
                right[2] = 1
                coeff = [(i,j,rng.randrange(size)) for i in range(len(core)) for j in range(i,len(core))]
                if trial==0:
                    coeff = []
                terms = coeff+[(i,len(core),c) for i,c in enumerate(right[2:-1])]
                terms.append((len(core),len(core),mul(right[-1],right[-1])))
                m = len(core)+1
                # Independently determine the binary character and the field radical.
                vectors = list(product(range(size),repeat=m))
                bias = radical = 0
                for v in vectors:
                    q = reduce(xor,(mul(c,mul(v[i],v[j])) for i,j,c in terms),0)
                    bias += 1-2*trace[q]
                    cov = [0]*m
                    for i,j,c in terms:
                        if i!=j:
                            cov[i] ^= mul(c,v[j])
                            cov[j] ^= mul(c,v[i])
                    radical += not any(cov)
                h = next(h for h in range(m//2+1) if size**(m-2*h)==radical)
                for parity in (0,1):
                    word = sum((reduce(xor,(trace[mul(c,power(t,core[i]+core[j]-1))]
                                            for i,j,c in coeff),0) ^ (parity if t else 0)) << t
                               for t in range(size))
                    fit = previous.clean.minimum_products(word,width,tables,panel.meter(),fixed_right=right)
                    self.assertEqual((fit.polar_rank,fit.pairs),(2*h,h+(bias!=(1-2*parity)*size**(m-h))))
                    self.check_product(word,fit,right,width,tables,mul,power)

    def check_product(self,word,fit,right,width,tables,mul,power):
        order = (1 << width)-1
        for t,point in enumerate(panel.codes.binary_sums(fit.slope_basis)):
            prescribed = reduce(xor,(mul(c,power(t,1 << i)) for i,c in enumerate(right)),0)
            self.assertEqual((point >> width) & order,prescribed)
            sign = (fit.selector_truth >> t) & 1
            for _ in range(fit.pairs):
                sign ^= tables[2][mul(mul(point & order,(point >> width) & order),power(t,order-1))]
                point >>= 2*width
            self.assertEqual(sign,(word >> t) & 1)

    def test_low_and_top_constraints_and_sharp_count(self):
        for width in range(4,11):
            tables,mul,power = previous.generic_field(width)
            size = 1 << width
            core = [1 << j for j in range(2,width-1)]
            for kind in ('anchored','top','low'):
                right = [1,2]+[0]*(width-2)
                if kind=='anchored':
                    right[2] = 1
                if kind=='top':
                    right[-1] = 7
                offset = 1 if kind=='anchored' else 0
                exponents = [core[i]+core[i+1]-1 for i in range(offset,len(core)-1,2)]
                word = sum((reduce(xor,(tables[2][power(t,e)] for e in exponents),0) ^ bool(t)) << t
                           for t in range(size))
                fit = previous.clean.minimum_products(word,width,tables,panel.meter(),fixed_right=right)
                expected = {'anchored':width//2,'top':(width-1)//2,'low':(width+1)//2}
                self.assertEqual(fit.pairs,expected[kind])
                self.check_product(word,fit,right,width,tables,mul,power)

    def test_weights_and_mixed_source_charts(self):
        field = panel.prior.field_arithmetic()
        table,powers,trace,_ = field
        tables = panel.prior.six.field_tables(panel.meter())
        rng = Random(95462)
        supports = [(6,10,12,48),(10,24,34,36,40),(18,24,34,36,40,48),
                    (24,34,36,40,48),(34,36,40,48),panel.EXPONENTS,panel.prior.POWERS]
        for support in supports:
            for scalar in (0,1,32,33):
                coeffs = {e:rng.randrange(1,64) for e in support}
                coeffs.update({2:17,8:3,17:11})
                slot = rng.randrange(4)
                values = [v << (6*slot) for v in panel.field_values(coeffs,coeffs.values(),field)]
                phase = sum((1 ^ trace[table[scalar][row[21]]] ^ trace[table[19][row[11]]]) << t
                            for t,row in enumerate(powers))
                gamma = scalar ^ powers[scalar][4] ^ powers[scalar][16]
                active = [tuple(coeffs.get(e,0) for e in (6,12,18,20,24))]
                expected = panel.codes.shared_data_misses(gamma,active,tables,panel.meter())
                for strategy in ('algebraic',True):
                    fit = panel.codes.solve_refinement(phase,values,2,panel.meter(),joint_slopes=strategy)
                    self.assertEqual(len(fit.missed_labels),expected)
                    self.assertEqual(previous.wrong_labels(phase,values,2,fit,field),fit.missed_labels)

    def test_relative_trace_score_against_all_pair_images(self):
        table,powers,_,inverse = panel.prior.field_arithmetic()
        tables = panel.prior.six.field_tables(panel.meter())
        checks = {powers[z][21] | (powers[z][27] << 6) for z in inverse[1:]}
        rng = Random(95463)
        for ratio in range(64):
            for r in (1,3):
                rows = []
                for _ in range(r):
                    a,c = rng.randrange(64),rng.randrange(64)
                    rows.append((a,table[a][ratio],c,0,table[c][ratio]))
                image = {0}
                for a,b,c,_,d in rows:
                    for x,y in ((a,b),(c,d)):
                        for bit in (1,2,4,8,16,32):
                            u,v = table[x][bit],table[y][bit]
                            sy = (u^powers[u][4]^powers[u][16]) | ((v^powers[v][8]) << 6)
                            image |= {s^sy for s in image}
                for gamma in (0,1,58,59):
                    target = {gamma^x for x in image}
                    wanted = 0 if 0 in target else (1 if checks & target else 2)
                    self.assertEqual(panel.codes.shared_data_misses(gamma,rows,tables,panel.meter()),wanted)
