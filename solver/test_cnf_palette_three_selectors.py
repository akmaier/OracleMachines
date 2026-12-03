"""Regression cases for sign alignment, hidden routing and the fixed-size count spectrum."""
from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import measure_cnf_palette_three_selectors as study

three, core, meter = study.three, study.core, study.meter


class ThreeSelectorTests(TestCase):
    def test_unrank_every_zero_in_small_quadratics(self):
        rng = Random(3781)
        for n in range(9):
            for _ in range(35):
                rows = [0]*n
                for i,j in combinations(range(n),2):
                    if rng.getrandbits(1):
                        rows[i] |= 1 << j
                        rows[j] |= 1 << i
                run = meter()
                q = three.sums.minima.LiftedQuadratic(core.Quadratic(tuple(rows)), rng.randrange(1 << n),
                                                      rng.getrandbits(1))
                family = three.zero_family(q,run)
                want = {x for x in range(1 << n) if not q.value(x,run)}
                self.assertEqual(len(want),family.count)
                self.assertEqual({family.decode(i,run) for i in range(family.count)},want)
                with self.assertRaises(ValueError):
                    family.decode(family.count,run)

    def test_quadric_agrees_with_slice_signs_and_all_translated_sides(self):
        terms = study.prior.terms_for(6,3,67) + ((7 << 12), (3 << 12) | 1)
        poly, affine, _, _ = study.prior.study.fixture(15,terms,15,1,333,'linear')
        family = three.recover(poly,meter(),slope=affine,constant=1)
        self.assertEqual(family.count,4 << 36)
        slices = family.slices
        eq = three.alignment_equation(slices,meter())
        rng = Random(541)
        for _ in range(80):
            z = rng.getrandbits(36)
            masks = [(z >> (12*j)) & 4095 for j in range(3)]
            self.assertEqual(eq.value(z,meter()) == 0, slices.try_lift(0,masks,meter()) is not None)
        fits = set()
        for side in range(8):
            for mixed in (0, family.aligned.count//3, family.aligned.count-1):
                q = family.lift(8*mixed+side,meter())
                scores = study.prior.check_source(poly,affine,1,q,slices.forms[-3:],meter())
                self.assertEqual(scores[side],4096)
                self.assertEqual(sum(scores),4544)
                fits.add(q)
        self.assertEqual(len(fits),24)

    def test_first_witness_and_exhaustive_small_audit(self):
        terms = study.prior.terms_for(6,3,67) + (7 << 12,)
        data = study.case(6,terms,15,'named',3)
        self.assertEqual(data['four_probes']['candidates_attempted'],4)
        self.assertGreaterEqual(data['enumerate']['candidates_attempted'],65)
        self.assertEqual(data['all_fits']['count'],270582939648)
        audit = study.small_alignment_audit()
        self.assertEqual([r['aligned_at_zero'] for r in audit],[147456,114688,131072])

    def test_count_spectrum_of_the_nineteen_bit_family(self):
        self.assertEqual(len(study.certify_blocks()), 30)
        counts = set()
        for e in range(9):
            for phase in (0,1):
                terms = study.spectrum_terms(8,e) + ((7 << 16,) if phase else ())
                q = three.recover(study.named_polynomial(19,terms),meter())
                self.assertEqual(len(q.aligned.pairs),8+e)
                self.assertEqual(q.count,4*((1 << 48) + ((-1 if phase else 1) << (40-e))))
                counts.add(q.count)
        terms = study.spectrum_terms(8,0,balanced=True)
        q = three.recover(study.named_polynomial(19,terms),meter())
        counts.add(q.count)
        self.assertEqual(len(counts),19)

    def test_singular_difference_and_data_triple(self):
        self.assertEqual([r['status'] for r in study.controls()],['declined']*4)
