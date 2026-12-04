"""Original-label regressions for the last two-pair cubic row and packed pair discovery."""
from random import Random
from unittest import TestCase

from experiments import cnf_palette_field_fiber as fiber
from experiments import measure_cnf_palette_outer_row as panel


class OuterRowTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = panel.prior.previous.prior.field_arithmetic()

    def test_singular_seed_and_nonzero_mutual_polar_counterexamples(self):
        rows = panel.physical_boundaries(self.field)
        self.assertEqual(rows['previous_control']['fit']['missed_labels'],())
        fixed = rows['forced_reflection']
        self.assertEqual(fixed['original_rank'],11)
        self.assertTrue(fixed['fit']['reflection'])
        self.assertEqual(fixed['fit']['missed_labels'],())

    def test_collinear_columns_including_nonsingular_anchor_need_the_top_shear(self):
        field = self.field
        rng = Random(96198)
        for anchor in ((1,0,0,0),(1,7,0,0),(0,0,2,6)):
            for kind in ('pure6','pure34','proportional'):
                matrix = [[0 if kind=='pure34' else a,0,0,0 if kind=='pure6' else field[0][9][a]] for a in anchor]
                values,_ = panel.cubic.translated(panel.design.mixed_values(panel.SUPPORT,matrix,field),rng,field)
                base = panel.design.product_signs(values,field)
                for target in (base,base^panel.cubic.trace_word(21,1,field),rng.getrandbits(64)):
                    row = panel.compare(target,values,2,field)
                    self.assertTrue(row['nonzero_line'])

    def test_default_native_entry_recovers_an_earlier_decline(self):
        matrix = [[22,0,0,62],[12,0,0,56],[17,0,0,25],[34,0,0,50]]
        data = panel.design.mixed_values(panel.SUPPORT,matrix,self.field)
        phase = 9312292879440219905
        old = panel.paired.native(phase,data,2,self.field,strategy='trace_seed')
        self.assertEqual(old['status'],'declined')
        fit = panel.paired.native(phase,data,2,self.field)
        self.assertEqual((fit['method'],len(fit['missed_labels'])),('outer_row',1))

    def test_protected_high_parity_and_incompatible_orbit_at_width_eight(self):
        tables,mul,power = panel.generic_field(8)
        trace = tables[2]
        coeff = [0]*7+[1]
        exponents = (8+16-1,32+64-1)
        word = sum((int(t!=0)^trace[power(t,exponents[0])]^trace[power(t,exponents[1])]) << t for t in range(256))
        fit = panel.wide.fit(word,coeff,tables,panel.paired.meter())
        self.assertEqual(fit.pairs,3)
        for t,point in enumerate(panel.paired.codes.binary_sums(fit.slope_basis)):
            point ^= power(t,130)
            value = 0
            for _ in range(fit.pairs):
                value ^= mul(point & 255,(point >> 8) & 255)
                point >>= 16
            self.assertEqual(((word^fit.selector_truth) >> t)&1,trace[mul(value,power(t,254))])
        outside = sum(trace[mul(trace.index(1),power(t,27))] << t for t in range(256))
        self.assertIsNone(panel.wide.fit(outside,coeff,tables,panel.paired.meter()))

    def test_compact_rank_recognizes_every_cubic_with_coordinate_marks(self):
        mul,_ = panel.prior.polynomial_field(6,0x43)
        profiles = [[int(i==j) for j in range(6)] for i in range(4)]
        fit = panel.wide.compact_cubic([7,56,3,0],profiles,6,mul)
        self.assertEqual((fit['rank'],fit['probes']),(42,42))
        # The clean cubic code misses two dimensions on six selectors.
        from itertools import combinations
        cubics = [sum(1 << j for j in bits) for bits in combinations(range(6),3)]
        self.assertTrue(any(panel.wide.compact_cubic([m],[],6,mul) is None for m in cubics))
        with self.assertRaises(ValueError):
            panel.wide.compact_cubic([15],profiles,6,mul)

    def test_pair_scanner_checks_each_side_and_every_forbidden_power(self):
        self.assertEqual(panel.scan_audit(self.field)['comparisons'],144)

    def test_arbitrary_pair_positions_and_orientations(self):
        field = self.field
        rng = Random(96199)
        matrix = panel.fixture('independent',rng,field)
        values,_ = panel.cubic.translated(panel.design.mixed_values(panel.SUPPORT,matrix,field),rng,field)
        planted = [rng.randrange(1 << 24) for _ in range(6)]
        summed = panel.paired.codes.binary_sums(planted)
        target = panel.design.product_signs([v^w for v,w in zip(values,summed)],field)
        tables = panel.prior.six.field_tables(panel.paired.meter())
        checks = [field[1][x][21] | (field[1][x][27] << 6) for x in field[3]]
        for slots in ((4,1),(3,6)):
            axes = [side for slot in slots for side in (slot,slot^1)]
            data = [sum(((v >> (6*i)) & 63) << (6*s) for i,s in enumerate(axes)) for v in values]
            q,slopes,method,_ = fiber.lift(target^panel.design.product_signs(values,field),data,slots,tables,checks,
                                panel.paired.meter(),free_low=True,outer_row=True,syndrome_rank=2)
            changed = [sum(((v >> (6*s)) & 63) << (6*i) for i,s in enumerate(axes))
                       for v in panel.paired.codes.binary_sums(slopes)]
            self.assertEqual(method,'outer_row')
            self.assertEqual(q^panel.design.product_signs([v^w for v,w in zip(values,changed)],field),target)
