from itertools import product
from random import Random
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work, _join, _segment_trace, component_charts
from experiments.cnf_cubic_half_squares import half_relation, sector_square
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_cycle_intervals import recognized
from experiments.measure_cnf_cubic_half_squares import half_word, motions, single_pass
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


class HalfSquareTests(TestCase):
    def assert_relation(self, left, right, check_product=False):
        h = len(left)
        rel = half_relation(left, right, sum(a != b for a,b in zip(left,right)), Work(None))
        expected = motions(left,right)
        self.assertEqual(rel is not None, bool(expected))
        if rel is None:
            return
        self.assertIn('blocks' if rel.block_reversal else 'sites', expected)
        for i, vertex in enumerate(right):
            pos = (i-rel.origin) % h
            j = rel.offset+(-2*(pos//2)+pos%2 if rel.block_reversal else rel.direction*pos)
            self.assertEqual(vertex ^ left[(j+rel.origin)%h], rel.flip_x if vertex & 2 else rel.flip_y)
        if check_product:
            radix = 1 << (4*h).bit_length()
            a, b = (_segment_trace(half, radix, Work(None)) for half in (left,right))
            reference = _join(a,b,Work(None))
            for clip in (False,True):
                square, _ = sector_square(a,rel,h,radix,Work(None),clip=clip)
                truth = {key:value for key,value in reference.items()
                         if not clip or max(divmod(key//radix**2,radix)) <= h//2}
                self.assertEqual({key:value for key,value in square.items() if value}, truth)

    def test_motion_scan_and_character_projection(self):
        for h in (4,6):
            for a,b in product(range(1 << h), repeat=2):
                self.assert_relation(half_word(h,a),half_word(h,b))
        rng = Random(54132)
        for h in (8,10,12,14,16,24):
            for i in range(24):
                left = half_word(h,rng.randrange(1 << h))
                offset = 2*rng.randrange(h//2)
                direction = rng.choice((-1,1))
                flips = rng.randrange(2),rng.randrange(2)
                right = tuple(left[(offset+direction*j)%h] ^ flips[j%2] for j in range(h))
                self.assert_relation(left,right,i < 3)
                changed = list(right)
                changed[rng.randrange(h)] ^= 1
                self.assert_relation(left,tuple(changed))

    def test_binary_matrix_word_reversal_at_both_pair_origins(self):
        for h in (14,16,28):
            left, right = half_word(h,207), half_word(h,243)
            for origin in (0,1):
                a, b = (half[origin:]+half[:origin] for half in (left,right))
                flipped = tuple(t ^ int(t & 2 != 0) for t in b)
                self.assert_relation(a, flipped, True)
                changes = sum(x != y for x, y in zip(a, flipped))
                relation = half_relation(a, flipped, changes, Work(None))
                self.assertTrue(relation.block_reversal)
                self.assertEqual(relation.origin, origin)
                self.assertIsNone(half_relation(a, flipped, changes, Work(None), block_reversals=False))
        self.assert_relation(half_word(12,315),half_word(12,567))

    def test_first_maximal_interval_and_pinned_raw_count(self):
        edges = geometry(8,'long cycle')
        phase = 11745
        f = pair_fixture(16,edges,False,phase,0,113,transpose=True)
        expected = physical_cross_walk(8,8,edges,phase)[0]
        # Preserve the measured canonical-cut threshold for this ablation.
        fit = count_products(f.width, f.blocks, max_states=4096, cycle_cuts=False)
        self.assertEqual((fit.count,fit.route,fit.states_visited),(expected,'cycle_interval_weights',4072))
        miss = count_products(f.width, f.blocks, max_states=4071, cycle_cuts=False)
        self.assertEqual((miss.count,miss.states_needed,miss.states_visited),(None,4072,0))
        self.assertIsNone(count_products(f.width,f.blocks,max_states=4096,half_squares=False).count)
        pin = 1 << f.width
        changed = [((a ^ pin,b,c), t ^ 1) for (a,b,c),t in f.blocks]
        lifted = count_products(f.width+2, changed, pin, pin, constant=1, max_states=4072, cycle_cuts=False)
        self.assertEqual((lifted.count,lifted.states_visited),(2*((1 << f.width)-expected),4072))

    def test_single_pass_charges_rejected_probe_and_parity_gate(self):
        rows = chart_input(8, geometry(8, "long cycle"))[2]
        for phase, old_cost, new_cost in ((6060, 3939, None), (9644, 4096, None), (11745, None, 4074)):
            background, chart = component_charts(rows, phase)[0]
            word = chart[2][0][0][1]
            span, search = recognized(word)
            for reuse, expected in ((False, old_cost), (True, new_cost)):
                plan = single_pass(word, span, background, search, reuse=reuse)
                self.assertEqual(plan.states if plan is not None else None, expected)
