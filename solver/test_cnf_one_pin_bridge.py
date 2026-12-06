import unittest
from collections import Counter
from itertools import product

from experiments.cnf_one_pin_bridge import branch, one_pin_bridge
from experiments.cnf_residual_dag import holds
from experiments.measure_cnf_binary_block_join import presentation
from experiments.measure_cnf_one_pin_bridge import guarded_network, hard_copy


class OnePinBridgeTests(unittest.TestCase):
    def test_signed_directional_gates_require_a_split(self):
        for sat in (True, False):
            raw, _ = presentation(guarded_network(2, 3, sat, one_way=True), 187)
            raw += [(10001, -10001), tuple(raw[0])]
            self.assertIsNone(one_pin_bridge(raw, Counter(), split=False)[0])
            work = Counter()
            answer, model = one_pin_bridge((iter(c) for c in raw), work)
            self.assertEqual(answer, sat)
            self.assertEqual(work['branch_calls'], 2)
            self.assertEqual(work['both_branches_decided'], 1)
            if answer:
                self.assertEqual(set(model), {abs(l) for c in raw for l in c})
                self.assertTrue(holds(raw, model))

    def test_signed_equality_control_is_decided_without_a_split(self):
        for sat in (False, True):
            raw, _ = presentation(guarded_network(2, 3, sat), 263)
            work = Counter()
            answer, model = one_pin_bridge(raw, work)
            self.assertEqual(answer, sat)
            self.assertEqual(work['root_quotient_decisions'], 1)
            self.assertEqual(work['branch_calls'], 0)
            if sat:
                self.assertTrue(holds(raw, model))

    def test_one_refuted_branch_and_one_unknown_stay_unknown(self):
        raw = hard_copy([], 2)
        gate = 1 + max(abs(l) for c in raw for l in c)
        raw.extend(((gate,gate+1), (gate,-(gate+1))))
        self.assertIs(branch(raw, gate, False, Counter())[0], False)
        self.assertIsNone(branch(raw, gate, True, Counter())[0])
        self.assertEqual(one_pin_bridge(raw, Counter()), (None, None))

    def test_connected_hard_inputs_exhaust_all_candidates(self):
        for seed in ([], list(product((1, -1), (2, -2), (3, -3)))):
            raw = hard_copy(seed, 2)
            work = Counter()
            self.assertEqual(one_pin_bridge(raw, work), (None, None))
            self.assertEqual(work['branch_calls'], 2 * work['eligible_pivots'])
            self.assertEqual(work['core_width_declines'], 1 + work['branch_calls'])

    def test_degenerate_inputs_and_units_kept_in_original_model(self):
        self.assertEqual(one_pin_bridge([], Counter()), (True, {}))
        self.assertEqual(one_pin_bridge([(), (1,)], Counter()), (False, None))
        raw, _ = presentation(guarded_network(1, 0, True), 19)
        work = Counter()
        answer, model = one_pin_bridge(raw, work, split=False, quotient=False)
        self.assertTrue(answer and holds(raw, model))
        self.assertEqual(work['root_unit_decisions'], 1)
