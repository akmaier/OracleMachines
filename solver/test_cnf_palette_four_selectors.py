"""Check simultaneous unranking, sixteen hidden slices and the six-selector obstruction."""
from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import measure_cnf_palette_four_selectors as study

four, six, core, meter = study.four, study.six, study.core, study.meter


class FourSelectorTests(TestCase):
    def test_prefix_counts_and_every_index(self):
        rng = Random(95210)
        for n in range(9):
            for variables in (1,3,5):
                equations = []
                for _ in range(variables):
                    rows = [0]*n
                    for i,j in combinations(range(n),2):
                        if rng.getrandbits(1):
                            rows[i] |= 1 << j
                            rows[j] |= 1 << i
                    eq = four.sums.minima.LiftedQuadratic(core.Quadratic(tuple(rows)),rng.randrange(1 << n),
                                                          rng.getrandbits(1))
                    equations.append(eq)
                expected = [x for x in range(1 << n) if all(not e.value(x,meter()) for e in equations)]
                zeros = four.simultaneous_zeros(equations,meter())
                self.assertEqual([zeros.decode(i,meter()) for i in range(zeros.count)],expected)
                with self.assertRaises(ValueError):
                    zeros.decode(zeros.count,meter())

    def test_hidden_counts_and_every_flat_slice(self):
        m = 7
        terms = study.prior.terms_for(m,4,131)+(14 << (2*m),)
        poly,affine,_,_ = study.prior.study.fixture(18,terms,18,1,95082,'linear')
        family = four.recover(poly,meter(),slope=affine,constant=1)
        self.assertEqual(family.count,study.field_count(m,True))
        for side in range(16):
            fit = family.lift(16*(family.aligned.count*side//16)+side,meter())
            scores = study.prior.check_source(poly,affine,1,fit,family.slices.forms[-4:],meter())
            self.assertEqual(scores[side],1 << 14)
            self.assertEqual(sum(scores),18304)

    def test_all_five_equations_and_declined_controls(self):
        records = study.controls()
        self.assertEqual([r['status'] for r in records[:-1]],['declined']*4)
        self.assertEqual(records[-1]['zero_slope_syndrome'],[0,1,0,0,0])

    def test_six_selector_misses_and_expanded_fit(self):
        terms = study.trace_terms(21)
        fit = six.nearest(terms,4,meter())
        self.assertEqual(fit.missed_labels,(2,12))
        self.assertEqual(study.check_six_physical(terms,fit,meter())['score'],(1 << 48)+(59 << 24))
        positive = six.nearest(study.trace_terms(11),4,meter())
        self.assertEqual(positive.missed_labels,())
        self.assertEqual(six.check_labels(study.trace_terms(11),positive,meter()),(1 << 48)+(63 << 24))

    def test_cubic_partition_at_growing_width(self):
        for s,bad in ((5,0),(6,2),(7,7),(27,2277)):
            self.assertEqual(study.subfield_partition(s)['obstruction_dimension'],bad)

    def test_two_field_pairs_cover_all_four_cubic_syndromes(self):
        labels = []
        for coefficient in (0,1,32,33):
            terms = study.trace_terms(21,coefficient) + study.trace_terms(11)
            fit = six.nearest(terms,2,meter())
            six.check_labels(terms,fit,meter())
            labels.append(fit.missed_labels)
        self.assertEqual(labels,[(),(2,12),(1,11),(1,6)])

    def test_hidden_six_selector_obstruction(self):
        cert = study.hidden_six(2,21,'linear')
        self.assertEqual(cert['status'],'checked')
        self.assertEqual(cert['minimum_misses_lower_bound'],2)
        self.assertEqual(len(cert['dependencies']),5)
