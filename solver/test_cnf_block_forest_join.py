import unittest
from collections import Counter
from itertools import product

from experiments.cnf_block_forest_join import bridge_message_join, bridge_portfolio
from experiments.cnf_residual_dag import holds
from experiments.measure_cnf_block_forest_join import path, star
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_horn_boundary_hull import bank_network


class BridgeMessageTests(unittest.TestCase):
    def test_all_binary_links_between_two_restricted_endpoints(self):
        points = list(product((False,True),repeat=2))
        for relation,left,right in product(range(16),range(4),range(4)):
            raw = [(19,-19),(99,-99)]
            for j,(a,b) in enumerate(points):
                if not relation & (1<<j):
                    raw.append((-19 if a else 19,-99 if b else 99))
            for v,domain in ((19,left),(99,right)):
                for value in (0,1):
                    if not domain & (1<<value):
                        raw.append((-v if value else v,))
            expected = any(holds(raw,{19:a,99:b}) for a,b in points)
            ans,model = bridge_message_join(raw,Counter(),core_width=0)
            self.assertEqual(ans,expected)
            if ans:
                self.assertEqual(set(model),{19,99})
                self.assertTrue(holds(raw,model))

    def test_parallel_links_use_physical_endpoint_pairs(self):
        raw = [(1,2,3),(4,5,6),(1,4),(2,5)]
        self.assertIsNone(bridge_message_join(raw,Counter(),core_width=0)[0])
        work=Counter()
        self.assertTrue(bridge_message_join(raw,work)[0])
        self.assertEqual(work['peak_core_ports'],2)
        self.assertIsNone(bridge_message_join(raw+[(3,6)],Counter())[0])

    def test_source_models_lift_across_signed_links(self):
        for expected in (True,False):
            for raw in (path(7,True,not expected),star(4,3,expected)):
                cnf,_ = presentation(raw,351)
                cnf.append((10001,-10001))
                answer,model = bridge_message_join((iter(c) for c in cnf),Counter())
                self.assertEqual(answer,expected)
                if expected:
                    self.assertIn(10001,model)
                    self.assertTrue(holds(cnf,model))

    def test_portfolio_keeps_prior_result_and_input_iterator(self):
        for size in (3,4):
            raw,_ = bank_network(size,3,2)
            self.assertIsNone(bridge_message_join(raw,Counter())[0])
            work=Counter()
            answer,model=bridge_portfolio((iter(c) for c in raw),work)
            self.assertEqual(answer,size==4)
            self.assertEqual(work['previous_router_calls'],1)
            if answer:
                self.assertTrue(holds(raw,model))

    def test_long_tree_and_empty_cases(self):
        self.assertEqual(bridge_message_join([],Counter()),(True,{}))
        self.assertEqual(bridge_message_join([[]],Counter()),(False,None))
        raw=[(1,)] + [(-v,v+1) for v in range(1,2401)]
        work=Counter()
        sat,model=bridge_message_join(raw,work)
        self.assertTrue(sat and all(model.values()))
        self.assertGreater(work['peel_height'],1000)
        self.assertEqual(work['messages'],2400)
