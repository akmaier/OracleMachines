from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_nested_expansion import PhysicalExpansion
from experiments.cnf_cubic_tile_substitutions import lift_nesting, recover_nesting
from experiments.cnf_cubic_tile_words import expand_trace, trace_polynomial
from experiments.measure_cnf_cubic_cross_components import geometry
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture
from experiments.measure_cnf_cubic_tile_substitutions import dispatch_control


class TileSubstitutionTests(TestCase):
    def test_pure_and_mixed_root_dispatch(self):
        pure = dispatch_control((0,),3,36238)
        mixed = dispatch_control((0,0,1),1,13060)
        self.assertEqual((pure['before'],pure['after']),(36344,36238))
        self.assertEqual((mixed['before'],mixed['after'],mixed['route']),(8931,8931,'cycle_interval_weights'))

    def test_alignment_and_reconstruction_on_all_small_cycles(self):
        for n in range(1,11):
            for word in product((0,1),repeat=n):
                nesting = recover_nesting(word,Work(None))
                rebuilt = nesting.root
                for offset in reversed(nesting.offsets):
                    rebuilt = tuple(v ^ i for v in rebuilt for i in (0,1))
                    if offset:
                        rebuilt = rebuilt[-1:]+rebuilt[:-1]
                self.assertEqual(rebuilt,word)
                root,peak = trace_polynomial(nesting.root,Work(None))
                self.assertEqual(lift_nesting(nesting,root,peak,Work(None))[0],trace_polynomial(word,Work(None))[0])

    def test_physical_coefficients_at_every_available_depth(self):
        for root,depth in (((0,),3),((1,1,0),2),((1,0,1,1),1)):
            word = root
            for _ in range(depth):
                word = tuple(v ^ i for v in word for i in (0,1))
            for sign in (-1,1):
                flat,_ = trace_polynomial(word,Work(None))
                expected,_,_ = expand_trace(flat,len(word),sign,Work(None))
                for limit in range(depth+1):
                    nest = recover_nesting(word,Work(None),limit)
                    terms,_ = trace_polynomial(nest.root,Work(None))
                    e = PhysicalExpansion(len(word),sign,Work(None))
                    self.assertEqual(e.evaluate(terms,len(nest.root),len(nest.offsets)),expected)
        for n in (1,2):
            nest = recover_nesting((0,1)[:n],Work(None))
            top,_ = trace_polynomial(nest.root,Work(None))
            e = PhysicalExpansion(n,1,Work(None))
            flat,_ = trace_polynomial((0,1)[:n],Work(None))
            self.assertEqual(e.evaluate(top,1,len(nest.offsets)),expand_trace(flat,n,1,Work(None))[0])

    def test_hidden_raw_input_tighter_threshold_and_pin(self):
        phase = 11625
        edges = geometry(8,'long cycle')
        f = pair_fixture(16,edges,False,phase,0,811,transpose=True)
        expected = physical_cross_walk(8,8,edges,phase)[0]
        self.assertIsNone(count_products(f.width,f.blocks,max_states=3300,nested_tiles=False).count)
        hit = count_products(f.width,f.blocks,max_states=3278)
        self.assertEqual((hit.count,hit.route,hit.states_visited),(expected,'substitution_seed_weights',3278))
        self.assertIsNone(count_products(f.width,f.blocks,max_states=3277).count)
        pin = 1 << f.width
        blocks = [((a ^ pin,b,c),t ^ 1) for (a,b,c),t in f.blocks]
        pinned = count_products(f.width+2,blocks,pin,pin,constant=1,max_states=3278)
        self.assertEqual(pinned.count,2*((1 << f.width)-expected))
