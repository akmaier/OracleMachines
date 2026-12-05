import random
import unittest
from collections import Counter
from itertools import product

from experiments.cnf_binary_block_projection import projected_block_join
from experiments.cnf_repairable_binary_core import peel_private, recover_binary
from experiments.cnf_residual_dag import holds
from experiments.measure_cnf_repairable_binary_core import decorated_cycle


class RepairableBinaryTests(unittest.TestCase):
    def test_returned_cores_preserve_ports_and_lift_every_model(self):
        names = (1, 3, 5, 9)
        rng = random.Random(351)
        clauses = [tuple(sorted(v*s for v,s in zip(names, signs) if s))
                   for signs in product((-1,0,1), repeat=len(names)) if any(signs)]
        points = [dict(zip(names,bits)) for bits in product((False,True),repeat=len(names))]
        accepted = 0
        for _ in range(500):
            block = sorted(rng.sample(clauses,rng.randrange(18)))
            ports = {v for v in names if rng.getrandbits(1)}
            result = recover_binary(block,ports,Counter())
            if result is None:
                continue
            accepted += 1
            core, trace = result
            for point in points:
                if holds(block, point):
                    self.assertTrue(holds(core,point))
                if holds(core,point):
                    repaired = point.copy()
                    for c,pivot in reversed(trace):
                        self.assertNotIn(abs(pivot),ports)
                        if not holds([c],repaired):
                            repaired[abs(pivot)] = pivot > 0
                    self.assertTrue(holds(block,repaired))
                    self.assertTrue(all(repaired[v]==point[v] for v in ports))
        self.assertGreater(accepted,100)

    def test_boundary_freezing_and_reverse_repair(self):
        block = [(1,2),(-2,3)]
        core, trace = peel_private(block,{1},Counter())
        self.assertEqual(core, [])
        point = {1:False, 2:False, 3:False}
        for c,pivot in reversed(trace):
            if not holds([c],point):
                point[abs(pivot)] = pivot > 0
        self.assertEqual(point, {1:False,2:True,3:True})
        self.assertEqual(peel_private(block,{1,2,3},Counter()), (block,[]))

    def test_materialized_and_extended_interfaces_agree_with_private_repairs(self):
        for size in (3,4):
            raw, _ = decorated_cycle(size,3,6,'charge','balanced')
            raw += [(10001,-10001)]
            for explicit in (False,True):
                work = Counter()
                sat, model = projected_block_join((iter(c) for c in raw), work,
                                                  recovery=recover_binary, materialize=explicit)
                self.assertEqual(sat,size==4)
                self.assertGreater(work['affine_subclause_conflicts'],0)
                if sat:
                    self.assertTrue(holds(raw,model))
                    self.assertIn(10001,model)

    def test_valid_binary_boundary_can_still_be_declined(self):
        for size in (3,4):
            raw, _ = decorated_cycle(size,2,7,'fano','chain')
            self.assertEqual(projected_block_join(raw,Counter(),recovery=recover_binary), (None,None))
