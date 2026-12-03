"""Verify physical fits independently of field reconstruction and of chart coordinates."""
from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import cnf_palette_cubic_slice_check as check
from experiments import cnf_palette_hidden_six_field as hidden
from experiments import measure_cnf_palette_four_selectors as study
from experiments import measure_cnf_palette_hidden_six_field as measured
from experiments import measure_cnf_palette_joint_six_field as joint_study


class HiddenFieldTests(TestCase):
    def test_joint_fit_reaches_the_separate_encoders_lower_bound(self):
        solved = measured.physical(5,21,'permutation',95206,refinement=12)['field']
        self.assertEqual((solved['status'],len(solved['missed_labels'])),('checked',1))
        small = measured.physical(2,21,'linear',95206,refinement=12)['field']
        self.assertEqual((small['status'],len(small['missed_labels']),small['correlation']),
                         ('checked',1,17027072))
        separate = measured.physical(2,21,'linear',95206,refinement=12,joint_slopes=False)['field']
        self.assertEqual((separate['status'],separate['minimum_misses_lower_bound']),('declined',1))

    def test_three_joint_templates_under_coordinate_and_phase_changes(self):
        six = study.six
        logs,powers,trace = six.field_tables(study.meter())
        for e,f,ratio,weight,template in ((6,24,2,0,(32,)),(10,12,2,1,(16,32)),(12,36,1,1,(8,32))):
            for shift in (0,1,2,19):
                phase,defects = 0,[0]*64
                for t in range(64):
                    if not t:
                        phase |= 1
                        continue
                    z = logs[t]+shift
                    value = powers[e*z%63] ^ six.multiply(ratio,powers[f*z%63])
                    # Scaling, a linear data slope and t times a linear slope
                    # all preserve the optimum. Put the residual on the last Y.
                    value = six.multiply(27,value) ^ powers[8*logs[t]%63] ^ powers[17*logs[t]%63]
                    defects[t] = value << 30
                    phase |= (1 ^ trace[powers[21*z%63]] ^ trace[powers[11*z%63]]) << t
                fit = hidden.codes.solve_refinement(phase,defects,3,study.meter())
                self.assertEqual(len(fit.missed_labels),weight)
                if shift==0:
                    self.assertEqual(fit.joint_template,template)
                wrong = []
                for t,addition in enumerate(hidden.codes.binary_sums(fit.slope_basis)):
                    point = addition ^ defects[t]
                    sign = ((phase ^ fit.selector_truth) >> t) & 1
                    for i in range(3):
                        b,c = (point >> (12*i)) & 63,(point >> (12*i+6)) & 63
                        if t:
                            y = next(y for y in range(64) if six.multiply(t,y)==b)
                            sign ^= trace[six.multiply(c,y)]
                        else:
                            self.assertEqual((b,c),(0,0))
                    if sign:
                        wrong.append(t)
                self.assertEqual(tuple(wrong),fit.missed_labels)

    def test_genuine_nonfield_pencil(self):
        self.assertEqual(measured.nonfield()['status'],'declined')

    def test_weighted_three_term_witness(self):
        control = joint_study.three_term_control()
        self.assertEqual(len(control['failed_templates']),8)
        self.assertTrue(all(row['remainder'] for row in control['failed_templates']))
        self.assertEqual(control['minimum_misses'],0)

    def test_future_update_distinguishes_shared_directions(self):
        six = study.six
        logs,powers,_ = six.field_tables(study.meter())
        phase = six.truth(study.trace_terms(21))
        p = [0]+[powers[12*logs[t]%63] for t in range(1,64)]
        def distance(direction):
            defects = [((v if direction & 1 else 0) ^ ((v << 12) if direction & 2 else 0)) for v in p]
            fit = hidden.codes.solve_refinement(phase,defects,6,study.meter())
            return len(fit.missed_labels)
        self.assertEqual((distance(1),distance(2)),(1,1))
        self.assertEqual((distance(1^1),distance(2^1)),(2,1))

    def test_dense_negative_with_extra_physical_variables(self):
        k = 33
        terms = study.six_field_terms(2,21,32)
        poly,affine,_,_ = study.prior.study.fixture(k,terms,30,1,95301,'linear')
        fit = hidden.recover(poly,study.meter(),slope=affine,constant=1)
        self.assertEqual(len(fit.missed_labels),2)
        self.assertEqual(fit.correlation,8*((1 << 24)+(59 << 12)))
        args = poly,affine,1,fit.quadratic,fit.selectors
        scores = check.check_source(*args,study.meter())
        self.assertEqual(scores,study.prior.check_source(*args,study.meter()))
        self.assertEqual(sum(scores),fit.correlation)

    def test_refined_signs_by_solving_field_equations(self):
        six = study.six
        logs,powers,traces = six.field_tables(study.meter())
        phase = six.truth(study.trace_terms(21))
        for exponent,expected in ((6,0),(12,1)):
            defects = [0]+[powers[(exponent*logs[t])%63] for t in range(1,64)]
            fit = hidden.codes.solve_refinement(phase,defects,5,study.meter())
            self.assertEqual(len(fit.missed_labels),expected)
            wrong = []
            for t,addition in enumerate(hidden.codes.binary_sums(fit.slope_basis)):
                point = addition ^ defects[t]
                sign = ((phase ^ fit.selector_truth) >> t) & 1
                for group in range(5):
                    b,c = (point >> (12*group)) & 63,(point >> (12*group+6)) & 63
                    if t:
                        y = next(y for y in range(64) if six.multiply(t,y)==b)
                        sign ^= traces[six.multiply(c,y)]
                    else:
                        self.assertEqual((b,c),(0,0))
                if sign:
                    wrong.append(t)
            self.assertEqual(tuple(wrong),fit.missed_labels)

    def test_sheared_slices_against_truth(self):
        rng = Random(95303)
        k = 8
        for width in (2,3,4,6):
            # An arbitrary cubic times at least one selector has quadratic fibers.
            forms = [(1 << j) | (rng.randrange(1 << (k-width)) << width) for j in range(width)]
            terms = set()
            for selector in forms:
                for i,j in combinations(range(k),2):
                    if rng.randrange(3)==0:
                        for bit in study.core.set_bits(selector):
                            terms.symmetric_difference_update((bit | (1 << i) | (1 << j),))
            poly = study.previous.named_polynomial(k,terms)
            rows = [0]*(k+1)
            for i,j in combinations(range(k),2):
                if rng.randrange(2):
                    rows[i] ^= 1 << j
                    rows[j] ^= 1 << i
            fit = hidden.sums.minima.LiftedQuadratic(study.core.Quadratic(tuple(rows)),rng.randrange(256),1)
            expected = [0]*(1 << width)
            for x in range(1 << k):
                label = sum(study.core.parity(f & x) << j for j,f in enumerate(forms))
                sign = sum((x & m)==m for m in terms) ^ fit.value(x,study.meter())
                expected[label] += (-1)**(sign%2)
            self.assertEqual(check.check_source(poly,0,0,fit,forms,study.meter()),expected)
        with self.assertRaisesRegex(ValueError,'not quadratic'):
            check.check_source(study.previous.named_polynomial(k,(224,)),0,0,fit,(1,2),study.meter())
