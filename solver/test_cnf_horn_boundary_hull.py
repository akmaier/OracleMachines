import random
import unittest
from collections import Counter
from itertools import product

from experiments.cnf_binary_block_projection import projected_block_join
from experiments.cnf_horn_boundary_hull import block_flips, boundary_hull, horn_hull_join, pinned_model
from experiments.cnf_repairable_binary_core import recover_binary
from experiments.cnf_residual_dag import holds
from experiments.measure_cnf_horn_boundary_hull import bank_network, occurrence_copy


class HornHullTests(unittest.TestCase):
    def test_signed_horn_pins_against_all_models(self):
        names = [2, 5, 23, 71]
        rng = random.Random(305)
        clauses = [tuple(s*v for s,v in zip(signs, names) if s)
                   for signs in product((-1,0,1), repeat=4) if any(signs) and signs.count(1)<=1]
        points = [dict(zip(names,bits)) for bits in product((False,True),repeat=4)]
        for _ in range(50):
            signs = {v:rng.choice((-1,1)) for v in names}
            block = tuple(tuple(l*signs[abs(l)] for l in c)
                          for c in rng.sample(clauses, rng.randrange(1,15)))
            work = Counter()
            flips = block_flips(block,work)
            self.assertIsNotNone(flips)
            models = [a for a in points if holds(block,a)]
            hull = boundary_hull(block,names,flips,work)
            self.assertEqual(hull is None, not models)
            for pattern in product((-1,0,1), repeat=4):
                pins = tuple(v*s for v,s in zip(names,pattern) if s)
                valid = any(holds([(l,) for l in pins],a) for a in models)
                model = pinned_model(block,flips,pins,work)
                self.assertEqual(model is not None,valid)
                if valid:
                    self.assertTrue(holds(block,model))
                    self.assertTrue(holds([(l,) for l in pins],model))
                if hull is not None and 1 <= len(pins) <= 2:
                    self.assertEqual(tuple(-l for l in pins) in hull, not valid)

    def test_failed_relaxation_lift_is_unknown_on_both_verdicts(self):
        clauses = list(product((1,-1),(2,-2),(3,-3)))
        missed_sat = [c for c in clauses if horn_hull_join(occurrence_copy([c]),Counter())[0] is None]
        self.assertTrue(missed_sat)
        for seed in ([missed_sat[0]], clauses):
            work = Counter()
            self.assertEqual(horn_hull_join(occurrence_copy(seed),work), (None,None))
            self.assertEqual(work['failed_full_rows'],1)

    def test_mixed_affine_and_horn_blocks_in_both_outer_modes(self):
        for size in (3,4):
            raw, _ = bank_network(size,2,2,charge_degree=3)
            raw += [(10201,-10201)]
            self.assertIsNone(horn_hull_join(raw,Counter())[0])
            self.assertIsNone(projected_block_join(raw,Counter(),recovery=recover_binary)[0])
            for explicit in (True,False):
                work = Counter()
                sat, model = projected_block_join((iter(c) for c in raw),work,materialize=explicit,
                                                  recovery=recover_binary,horn_hulls=True)
                self.assertEqual(sat,size==4)
                self.assertGreater(work['hull_clauses'],0)
                self.assertGreater(work['affine_subclause_conflicts'],0)
                if sat:
                    self.assertIn(10201,model)
                    self.assertTrue(holds(raw,model))

    def test_degenerate_inputs_and_empty_projection(self):
        self.assertEqual(horn_hull_join([],Counter()),(True,{}))
        self.assertEqual(horn_hull_join([[]],Counter()),(False,None))
        self.assertEqual(horn_hull_join([(99,-99)],Counter()),(True,{99:False}))
        block = ((15,),(-15,))
        self.assertIsNone(boundary_hull(block,[],frozenset(),Counter()))
