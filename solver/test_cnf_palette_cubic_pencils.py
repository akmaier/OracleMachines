"""Recognition, strict-rank certificates and named fits for cubic selector pencils."""
from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import measure_cnf_palette_cubic_pencils as study

pencils = study.pencils
core = study.core


class SelectorPencilTests(TestCase):
    def test_signed_gauss_sums_against_every_point(self):
        rng = Random(107)
        for d in range(9):
            for _ in range(40):
                rows = [0] * d
                for i, j in combinations(range(d), 2):
                    if rng.getrandbits(1):
                        rows[i] ^= 1 << j
                        rows[j] ^= 1 << i
                slope, offset = rng.randrange(1 << d), rng.getrandbits(1)
                form = core.Quadratic(tuple(rows))
                run = study.meter()
                want = sum((-1)**(form.value(x, run) ^ core.parity(x & slope) ^ offset)
                           for x in range(1 << d))
                self.assertEqual(pencils.quadratic_sum(rows, slope, offset, run), want)
                self.assertEqual(study.gram_sum(rows, slope, offset, run), want)

    def test_partition_and_unique_data_space(self):
        types = study.eight.FAMILIES
        admitted = [i for i, terms in types.items()
                    if pencils.recover(study.eight.prior.find.law_for(terms), study.meter())]
        self.assertEqual(admitted, [24])
        audit = study.audit_slices()
        self.assertEqual(audit['data_spaces_examined'], 10795)
        self.assertEqual(audit['quadratic_data_spaces'], [(1, 4, 16, 32, 64, 128)])
        self.assertEqual(audit['data_twist_score_caps'][88], 4)
        self.assertEqual(sum(audit['data_twist_score_caps'].values()), 32768)

    def test_cold_table_and_same_budget_baseline(self):
        row = study.case(3, 8, 'linear', 94901, table=True, native=True)
        for name in ('two_selectors', 'paired_slices'):
            self.assertEqual((row[name]['distance'], row[name]['count']), (84, 16384))
            self.assertEqual(row[name]['physical_points_checked'], 256)
        self.assertLess(row['two_selectors']['work'], row['paired_slices']['work'])

    def test_original_polynomial_check_detects_wrong_fit_and_wrong_section(self):
        poly, affine, _, _ = study.study.fixture(9, study.eight.FAMILIES[24], 8, 1, 814, 'linear')
        law = core.factor(poly, study.meter())
        fit = pencils.recover(law, study.meter(), slope=affine, constant=1)
        for index in (0, 1, 2, 3, 192, fit.count-1):
            q = fit.lift(index, study.meter())
            scores = study.check_source(poly, affine, 1, q, fit.forms[-2:], study.meter())
            self.assertEqual(sum(scores), fit.correlation)
            reversed_scores = study.check_source(poly, affine, 0, q, fit.forms[-2:], study.meter())
            self.assertEqual(reversed_scores, [-x for x in scores])
        with self.assertRaises(ValueError):
            fit.lift(fit.count, study.meter())
        native = core.anf.Polynomial(9, study.eight.FAMILIES[24])
        zero = pencils.sums.minima.LiftedQuadratic(core.Quadratic((0,) * native.arity), 0, 0)
        with self.assertRaisesRegex(ValueError, 'not quadratic'):
            study.check_source(native, 0, 0, zero, (1, 4), study.meter())

    def test_compose_unequal_pencils_with_free_physical_edges(self):
        first = study.eight.FAMILIES[24]
        second = study.terms_for(4, 2, 19)
        terms = first + tuple(t << 8 for t in second)
        poly, affine, _, _ = study.study.fixture(20, terms, 18, 1, 7731, 'permutation')
        run = study.meter(poly.words)
        scheme = pencils.recover_independent(poly, run, slope=affine, constant=1)
        self.assertEqual(scheme.count, 16384 * (1 << 18))
        self.assertEqual(scheme.correlation, 4 * 88 * 304)
        for index in (0, scheme.count//3, scheme.count-1):
            q = scheme.lift(index, run)
            self.assertEqual(study.check_independent(poly, affine, 1, q,
                             [s for s, _ in scheme.blocks], run), scheme.correlation)
        with self.assertRaises(ValueError):
            scheme.lift(-1, run)

    def test_irreducible_certificate_and_invalid_modifications(self):
        known = set(study.eight.census.irreducibles(8))
        for modulus in range(4, 512):
            self.assertEqual(pencils.irreducible(modulus, study.meter(), 1), modulus in known)
        m, s, modulus = 6, 3, 67
        terms = study.terms_for(m, s, modulus)
        def certify(mod, supports):
            return pencils.certify_field(core.anf.Polynomial(2*m+s+1, supports), s, mod, study.meter())
        score = certify(modulus, terms)[0]
        axes = [1 << i for i in range(2*m+s)]
        truth = study.study.physical_truth(2*m+s, terms, [axes], [])
        self.assertEqual(score, (1 << (2*m+s)) - 2*truth.bit_count())
        self.assertEqual(score, 4544)
        self.assertIsNone(certify(modulus, terms + (7,)))
        self.assertIsNone(certify(modulus, terms[:-1]))
        self.assertIsNone(certify(65, study.terms_for(m, s, 65)))

    def test_one_entry_edit_fails_acquisition(self):
        from contextlib import closing
        truth = bytearray(sum((x&t)==t for t in study.eight.FAMILIES[24]) % 2 for x in range(256))
        truth[29] ^= 1
        with closing(core.descriptions(truth, 8, study.meter())) as options:
            self.assertIsNone(next(options, None))
