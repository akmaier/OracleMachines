from itertools import product
from random import Random
import unittest

from experiments import cnf_palette_quadratic_edits as edits
from experiments import measure_cnf_palette_quadratic as prior

meter = prior.prior.meter


class QuadraticEditTests(unittest.TestCase):
    def test_strict_radius_and_affine_binding(self):
        for k in (4,5,6,9):
            original = prior.truth_table(k,'dense')
            radius = (1 << (k-3))-1
            for positions in (range(radius), Random(k).sample(range(1 << k),radius)):
                table = original.copy()
                for x in positions:
                    table[x] ^= 1
                _,_,law,slope,offset = next(edits.descriptions(table,k,meter()))
                self.assertEqual(law.exceptions,tuple(sorted(positions)))
                for x,value in enumerate(table):
                    self.assertEqual(law.value(x,meter()) ^ ((slope & x).bit_count()%2) ^ offset,value)
            midpoint = [v ^ ((x & 7) == 7) for x,v in enumerate(original)]
            self.assertIsNone(next(edits.descriptions(midpoint,k,meter(),closed=False),None))
            options = list(edits.descriptions(midpoint,k,meter(),all_backgrounds=True))
            self.assertEqual(len({result[2].exceptions for result in options}),8)
            for _,_,candidate,a,b in options:
                self.assertEqual(len(candidate.exceptions),1 << (k-3))
                self.assertTrue(all(candidate.value(x,meter()) ^ ((x & a).bit_count()%2) ^ b == v
                                    for x,v in enumerate(midpoint)))
            exact = next(edits.descriptions(original,k,meter()))[2]
            self.assertIs(type(exact),edits.quadratic.Quadratic)

    def test_edits_create_and_remove_the_last_feasible_tuple(self):
        k = 6
        law = edits.EditedQuadratic((2,1)+(0,)*(k-1),(3,))
        # With inputs 2..5 fixed zero, only x=3 gives background low one.
        masks = [5,5]+[1]*(k-2)+[10]
        self.assertFalse(law.has_scope(masks,meter()))
        self.assertTrue(edits.quadratic.Quadratic(law.neighbors).has_scope(masks,meter()))
        zero = edits.EditedQuadratic((0,)*(k+1),(3,))
        self.assertTrue(zero.has_scope(masks,meter()))
        self.assertFalse(zero.has_scope(masks[:-1]+[8],meter()))  # wrong output parity
        # A low bit with both choices works even when the sole upper point is edited.
        self.assertTrue(law.has_scope([12,4]+[1]*(k-2)+[2],meter()))

    def test_multiword_exception_and_restricted_cube(self):
        k = 131
        rng = Random(50113)
        active = (0,64,130)
        rows = [0]*(k+1)
        rows[0],rows[130] = 1 << 130,1
        exceptional = (1 << 64)|(1 << 130)
        law = edits.EditedQuadratic(tuple(rows),(exceptional,))
        for _ in range(250):
            masks = [1]*(k+1)
            for i in (*active,k):
                masks[i] = rng.randrange(16)
            choices = [[d for d in range(4) if masks[i] & (1 << d)] for i in (*active,k)]
            expected = False
            for a,b,c,y in product(*choices):
                data = [a,b,c]
                if (sum(d//2 for d in data)%2) != y//2:
                    continue
                x = sum((d//2) << i for d,i in zip(data,active))
                if (sum(data)+y)%2 == ((a//2)*(c//2) ^ (x == exceptional)):
                    expected = True
                    break
            self.assertEqual(law.has_scope(masks,meter()),expected)

    def test_boundary_geometry_reconstructs_all_discrepancy_sets(self):
        k = 6
        rng = Random(50115)
        radius = 1 << (k-3)
        seen = set()
        for points in (range(0,1 << k,8), (*range(radius-1),radius),
                       rng.sample(range(1 << k),radius)):
            # An invertible linear change and a translation hide the coordinate flats.
            errors = tuple(sorted((x ^ ((x << 1) & 63)) ^ 53 for x in points))
            table = [int(x in errors) for x in range(1 << k)]
            results = list(edits.descriptions(table,k,meter(),all_backgrounds=True))
            law = results[0][2]
            origin,flats = law.alternative_flats(meter())
            initial = frozenset(law.exceptions)
            descriptions = {initial}
            for a,b in flats:
                flat = {x for x in range(1 << k) if ((x ^ origin) & a).bit_count()%2 == 0
                        and ((x ^ origin) & b).bit_count()%2 == 0}
                descriptions.add(initial ^ flat)
            self.assertEqual(descriptions,{frozenset(r[2].exceptions) for r in results})
            seen.add(len(results))
        self.assertEqual(seen,{1,2,8})

    def test_signed_shuffled_factor_and_negative_control(self):
        for family,expected in [('one flip','EditedQuadratic'),('cycle','Quadratic'),('cubic','EditedQuadratic'),('one row',None)]:
            raw,_ = prior.signed_fixture(6,family,819535)
            profile = prior.base.signed.compile_signed_nae(raw,meter(),scheme='quadratic-edits')
            rules = [type(rule).__name__ for _,_,rule in profile.table.factors if rule]
            self.assertEqual(rules,[expected] if expected else [])
