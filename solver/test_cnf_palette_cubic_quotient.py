"""Check the cubic quotient recognizer, algebraic scalar choice and physical lifts."""
from random import Random
from unittest import TestCase

from experiments import cnf_palette_field_fiber as fiber
from experiments import measure_cnf_palette_cubic_quotient as panel


class CubicQuotientTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = panel.prev.prior.field_arithmetic()
        cls.tables = panel.prev.prior.six.field_tables(panel.prev.paired.meter())

    def test_saved_one_miss_is_optimal_in_original_orientation(self):
        old = panel.prior.dependent_control(self.field)
        data = panel.prior.mixed_values(panel.SUPPORT,old['mixing'],self.field)
        fit = panel.prev.paired.native(old['phase'],data,2,self.field)
        self.assertEqual(old['original']['status'],'declined')
        self.assertEqual((fit['method'],fit['attempts'],fit['missed_labels']),('cubic_quotient',1,(9,)))

    def test_scalar_selection_for_arbitrary_binary_six_by_six_map(self):
        rng = Random(95810)
        table,_,_,_ = self.field
        basis = [1 << j for j in range(6)]
        for trial in range(110):
            # Also exercise a quotient represented in nonconsecutive higher bits.
            rng.shuffle(basis)
            packed = [b << 22 for b in basis]
            def coords(x):
                return sum(v for j,v in enumerate(packed) if (x >> j)&1)
            if trial<64:
                # The only good scalar is trial.
                images = [table[b][b]^table[trial][b] for b in (1,2,4,8,16,32)]
            elif trial==64:
                images = [0]*6
            else:
                images = [rng.randrange(64) for _ in range(6)]
            a = panel.cubic.plane_scalar(packed,[coords(x) for x in images],6,self.tables,panel.prev.paired.meter())
            all_values = panel.prev.paired.codes.binary_sums(images)
            self.assertEqual(len({val^table[a][b] for b,val in enumerate(all_values)}),64)
            if trial<64:
                self.assertEqual(a,trial)

    def test_single_bit_can_require_an_alternate_scalar(self):
        meter = panel.prev.paired.meter()
        product = [0,0,1 << 19,0,0,0]
        self.assertEqual(panel.cubic.plane_scalar(product,[0]*6,1,self.tables,meter),1)
        self.assertEqual(panel.cubic.plane_scalar(product,product,1,self.tables,meter),0)

    def test_nonconsecutive_oriented_pairs_and_translated_section(self):
        rng = Random(95811)
        _,powers,_,inverse = self.field
        checks = [powers[t][21] | (powers[t][27] << 6) for t in inverse]
        for missing in (1,6):
            matrix = panel.prior.full_matrix(rng,self.field)
            for row in matrix:
                if missing==6:
                    row[0] = row[1]^row[2]
                row[3] = self.field[0][7][row[0]]^row[1]
            data,_ = panel.translated(panel.prior.mixed_values(panel.SUPPORT,matrix,self.field),rng,self.field)
            slots = (5,0)
            axes = [s for slot in slots for s in (slot,slot^1)]
            values = [sum(((v >> (6*i)) & 63) << (6*s) for i,s in enumerate(axes)) for v in data]
            target = panel.trace_word(7,33,self.field)^panel.trace_word(23,51,self.field)^((1 << 64)-1)
            selector,columns,method,tries = fiber.lift(target,values,slots,self.tables,checks,panel.prev.paired.meter(),
                                free_low=True,cubic_quotient=True,syndrome_rank=2)
            self.assertEqual((method,tries),('cubic_quotient',1))
            self.assertTrue(all(v & ~sum(63 << (6*s) for s in axes)==0 for v in columns))
            changes = [sum(((v >> (6*s)) & 63) << (6*i) for i,s in enumerate(axes))
                       for v in panel.prev.paired.codes.binary_sums(columns)]
            final = [a^b for a,b in zip(data,changes)]
            self.assertEqual(selector^panel.prior.product_signs(data,self.field)^
                             panel.prior.product_signs(final,self.field),target)

    def test_dependent_middle_columns_fall_back(self):
        control = panel.boundary(self.field)
        self.assertNotEqual(control['unrestricted_fit']['method'],'cubic_quotient')
        self.assertEqual(control['unrestricted_fit']['missed_labels'],())
