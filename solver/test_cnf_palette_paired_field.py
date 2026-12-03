"""Reconstruct paired spans and mixed-pair witnesses in their original coordinates."""
from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import measure_cnf_palette_paired_field as panel


class PairedFieldTests(TestCase):
    def test_known_gap_and_first_anchor_exclusion(self):
        cases = panel.controls()
        self.assertEqual([len(c['fit']['missed_labels']) for c in cases],[1,2,0])
        self.assertEqual((cases[-1]['first_template_rank'],cases[-1]['fit']['attempts']),(62,2))

    def test_ten_pairs_in_both_extremal_geometries(self):
        cases = panel.ten_pair_fixtures()['cases']
        self.assertEqual([c['fit']['method'] for c in cases],['paired_span','mixed_spare'])
        self.assertEqual(panel.nine_one_sided()['fit']['method'],'paired_span')

    def test_intrinsic_pivots_in_hidden_source_coordinates(self):
        for copies,mode in ((3,'linear'),(8,'permutation'),(9,'named')):
            row = panel.mixed_source(copies,mode)['field']
            self.assertEqual((row['prescribed_method'],row['missed_labels']),('mixed_paired_span',()))

    def test_saturated_spans_on_arbitrary_reachable_words(self):
        # Start from unrestricted physical slopes on every marked pair and a
        # selector quadratic. The input phase can have binary degree six.
        field = panel.prior.field_arithmetic()
        table,powers,trace,inverse = field
        rng = Random(95538)
        for e,f in combinations(panel.EXPONENTS,2):
            for dependent in (False,True):
                copies = 4
                slots = (1,2,5,6)
                basis = [[1,0,rng.randrange(64),rng.randrange(64)],
                         [0,1,rng.randrange(64),rng.randrange(64)]]
                a,b = rng.randrange(1,64),rng.randrange(1,64)
                g = next(i for i in panel.EXPONENTS if i not in (e,f))
                values = [0]*64
                for n,slot in enumerate(slots):
                    c,d = basis[0][n],basis[1][n]
                    h = (table[c][a]^table[d][b]) if dependent else 0
                    linear,free = rng.randrange(64),rng.randrange(64)
                    for t,row in enumerate(powers):
                        value = table[c][row[e]] ^ table[d][row[f]] ^ table[h][row[g]]
                        values[t] |= (value^table[linear][row[4]]^table[free][row[17]]) << (6*slot)
                original = panel.codes.binary_sums([rng.getrandbits(12*copies) for _ in range(6)])
                phase = panel.prior.six.truth((0,3,36))
                for t,v in enumerate(values):
                    point = original[t]^v
                    for _ in slots:
                        x,y = point & 63,(point >> 6) & 63
                        phase ^= trace[table[inverse[t]][table[x][y]]] << t
                        point >>= 12
                m = panel.meter()
                fit = panel.codes.paired_span_fit(phase,values,(),0,copies,panel.prior.six.field_tables(m),m)
                self.assertIsNotNone(fit,(e,f,dependent))
                self.assertEqual(panel.prev.prev.wrong_labels(phase,values,copies,fit,field),())

    def test_nonfirst_frobenius_weight_on_full_target_space(self):
        field = panel.prior.field_arithmetic()
        table,powers,trace,inverse = field
        rng = Random(95539)
        values = [r[18]^table[9][r[20]]^(r[48] << 12) for r in powers]
        attempts = []
        for _ in range(20):
            slopes = panel.codes.binary_sums([rng.getrandbits(24) for _ in range(6)])
            phase = 0
            for t,point in enumerate(slopes):
                point ^= values[t]
                a,b,c,d = ((point >> k) & 63 for k in (0,6,12,18))
                phase ^= trace[table[inverse[t]][table[a][b]^table[c][d]]] << t
            m = panel.meter()
            fit = panel.codes.paired_span_fit(phase,values,(),5,2,panel.prior.six.field_tables(m),m)
            self.assertIsNotNone(fit)
            self.assertEqual(panel.prev.prev.wrong_labels(phase,values,2,fit,field),())
            attempts.append(fit.templates_tried)
        self.assertGreaterEqual(max(attempts),3)
