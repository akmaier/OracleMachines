"""Verify lower-bound attainment and both-side low corrections on mixed field pairs."""
from fractions import Fraction
from random import Random
from unittest import TestCase

from experiments import cnf_palette_low_field_characters as low
from experiments import measure_cnf_palette_three_mixed_field as panel


class ThreeMixedTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = panel.prior.field_arithmetic()

    def test_arbitrary_phase_on_two_and_three_fully_mixed_pairs(self):
        rng = Random(95620)
        for n in (2,3):
            for case in range(12):
                data = [panel.paired.prev.field_values(panel.EXPONENTS,[rng.randrange(64) for _ in panel.EXPONENTS],
                                                       self.field) for _ in range(2*n)]
                rng.shuffle(data)
                values = [sum(d[t] << (6*s) for s,d in enumerate(data)) for t in range(64)]
                phase = rng.getrandbits(64)
                g,dist = panel.original_distance(values,phase,n,self.field)
                certificate = panel.get_certificate(values,n,g)
                self.assertLess(Fraction(certificate['joint_bias_bound']),1)
                # The public default also reaches the new certificate when older routes decline.
                fit = panel.paired.native(phase,values,n,self.field,strategy=True if case%2 else 'low_fiber')
                self.assertEqual(len(fit['missed_labels']),dist)

    def test_rank_one_geometry_outside_probability_certificate(self):
        _,powers,_,_ = self.field
        values = [r[20]*sum(1 << (6*s) for s in range(6)) for r in powers]
        phase = 0xD6CE07A9B386CCEF
        g,dist = panel.original_distance(values,phase,3,self.field)
        certificate = panel.get_certificate(values,3,g)
        self.assertGreater(Fraction(certificate['joint_bias_bound']),1)
        fit = panel.paired.native(phase,values,3,self.field,strategy='low_fiber')
        self.assertEqual((fit['method'],len(fit['missed_labels'])),('low_fiber',dist))

    def test_quadratic_section_changes_do_not_change_character_counts(self):
        table,powers,_,_ = self.field
        rng = Random(95621)
        n = 3
        values = [sum(row[e] << (6*i) for i,e in enumerate((6,12,18,24,36,48))) for row in powers]
        changed = list(values)
        for s in range(2*n):
            linear = panel.paired.codes.binary_sums([rng.randrange(64) for _ in range(6)])
            section = panel.paired.codes.binary_sums([rng.randrange(64) for _ in range(6)])
            for t in range(64):
                changed[t] ^= (linear[t]^table[t][section[t]]) << (6*s)
        self.assertEqual(panel.get_certificate(values,n,5),panel.get_certificate(changed,n,5))
        changed[7] ^= 1
        run = panel.paired.meter()
        self.assertIsNone(low.certificate(changed,(0,2,4),panel.prior.six.field_tables(run),run))

    def test_inconclusive_two_pair_bound_still_probes_targets(self):
        _,powers,trace,_ = self.field
        phase = sum(trace[row[21]] << t for t,row in enumerate(powers))
        values = [r[10]*sum(1 << (6*s) for s in range(4)) for r in powers]
        self.assertGreater(Fraction(panel.get_certificate(values,2,0)['joint_bias_bound']),1)
        fit = panel.paired.native(phase,values,2,self.field,strategy='low_fiber')
        self.assertEqual((fit['method'],fit['attempts'],len(fit['missed_labels'])),('low_fiber_probe',3,2))

    def test_nonquadratic_three_pair_probe_can_fall_back_to_four_pairs(self):
        _,powers,_,_ = self.field
        values = [r[21]*sum(1 << (6*s) for s in range(8)) for r in powers]
        target = 0x7BAD9CD7489F483F
        _,minimum = panel.original_distance(values,target,4,self.field)
        fit = panel.paired.native(target,values,4,self.field,strategy='low_fiber')
        self.assertEqual(len(fit['missed_labels']),minimum)

    def test_fifth_probe_recovers_a_mixed_two_pair_target(self):
        support = (6,10,18,34)
        mixing = ((18,15,24,19),(26,18,47,40),(56,31,33,31),(56,4,41,53))
        sides = [panel.paired.prev.field_values(support,row,self.field) for row in mixing]
        values = [sum(side[t] << (6*s) for s,side in enumerate(sides)) for t in range(64)]
        fit = panel.paired.native(7254802511925988787,values,2,self.field,strategy='low_fiber')
        self.assertEqual((fit['method'],fit['attempts'],fit['missed_labels']),('low_fiber_probe',5,()))
