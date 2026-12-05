from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_tile_edits import first_pair_edit, marked_trace, recover_tile_edits
from experiments.cnf_cubic_tile_words import trace_polynomial
from experiments.measure_cnf_cubic_cross_components import chart_input, geometry
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture
from experiments.measure_cnf_cubic_tile_edits import pricing
from experiments.measure_cnf_cubic_tile_substitutions import substitute


class TileEditTests(TestCase):
    def test_literal_neighbors_and_every_possible_closure(self):
        for n in (2,4,6,8,10):
            codes = []
            for k in range(1,(n & -n).bit_length()):
                code = set()
                for root in product((0,1), repeat=n >> k):
                    word = substitute(root,k)
                    code.update(word[j:]+word[:j] for j in range(1 << k))
                codes.append(code)
            for word in product((0,1),repeat=n):
                repairs = recover_tile_edits(word,Work(None))
                for k, code in enumerate(codes,1):
                    expected = {i for i in range(n) if word[:i]+(1-word[i],)+word[i+1:] in code}
                    self.assertEqual(expected,{r.position for r in repairs if len(r.nesting.offsets)>=k})
                first = first_pair_edit(word,Work(None))
                self.assertEqual(bool(repairs),first is not None)
                if first is not None:
                    actual = trace_polynomial(word,Work(None))[0]
                    for repair in [first,*repairs]:
                        self.assertEqual(marked_trace(repair,Work(None))[0],actual)

    def test_deep_mixed_roots_with_hidden_cut(self):
        for root,depth in (((0,),6),((1,1,0),4),((1,0,1,1,1),3)):
            clean = substitute(root,depth)
            for i in (0,1,len(clean)//3,len(clean)-1):
                edited = clean[:i]+(1-clean[i],)+clean[i+1:]
                edited = edited[3:]+edited[:3]
                repairs = [r for r in recover_tile_edits(edited,Work(None)) if len(r.nesting.offsets)>=depth]
                self.assertEqual([r.position for r in repairs],[(i-3)%len(clean)])
                self.assertEqual(marked_trace(repairs[0],Work(None))[0],trace_polynomial(edited,Work(None))[0])

    def test_shuffled_raw_threshold(self):
        phase = 13846170
        edges = geometry(12,'long cycle')
        fixture = pair_fixture(24,edges,False,phase,0,811,transpose=True)
        expected = physical_cross_walk(12,12,edges,phase)[0]
        hit = count_products(fixture.width,fixture.blocks,max_states=14057)
        self.assertEqual((hit.count,hit.route,hit.states_visited),(expected,'marked_tile_weights',14057))
        masks,signs,_ = chart_input(12,edges)
        for cap,edited in ((14056,True),(14057,False)):
            self.assertGreater(pricing(masks,signs,24,phase,cap,edited).states,cap)
