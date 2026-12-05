from itertools import product
from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_cross_components import Work, _segment_trace
from experiments.cnf_cubic_tile_words import expand_trace, tile_word, trace_polynomial
from experiments.measure_cnf_cubic_block_runs import placed
from experiments.measure_cnf_cubic_cross_components import geometry
from experiments.measure_cnf_cubic_cycle_cuts import numeric_trace
from experiments.measure_cnf_cubic_marked_cycles import phase_mask
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture
from experiments.measure_cnf_cubic_tile_words import labeled_words, partitions, rank_witness


class TileWordTests(TestCase):
    def test_alignment_withheld_on_every_phase(self):
        for n in (4,8,12):
            framed = labeled_words(n)
            for mask in range(1 << n):
                bits = tuple((mask >> i) & 1 for i in range(n))
                sites = tuple(v+2*(i % 2 == 0) for i,v in enumerate(bits))
                found = tile_word(sites,Work(None))
                self.assertEqual(found is not None, phase_mask(bits) in framed)
                if found is not None:
                    aligned = bits[found.offset:]+bits[:found.offset]
                    self.assertEqual(tuple(v ^ c for c in found.letters for v in aligned[:4]), aligned)
        self.assertIsNone(tile_word((2,0,3,1,2,0),Work(None)))

    def test_closed_coefficients_for_every_five_tile_word(self):
        for letters in product((0,1),repeat=5):
            terms, _ = trace_polynomial(letters,Work(None))
            for sign_bit in (0,1):
                tile = (2,sign_bit,3,1-sign_bit)
                sites = tuple(v ^ c for c in letters for v in tile)
                result, radix, _ = expand_trace(terms,5,1-2*sign_bit,Work(None))
                full = _segment_trace(sites,radix,Work(None))
                self.assertEqual(result,{k:v for k,v in full.items() if max(divmod(k//radix**2,radix)) <= 5})
                for x,y,z in ((1,3,1),(2,3,2),(0,-2,-1)):
                    p = numeric_trace(tile,x,y,z)
                    d = x*x*y*y*(z-1)**4
                    q = numeric_trace(tile+tuple(v ^ 1 for v in tile),x,y,z)
                    self.assertEqual(sum(c*p**(5-2*i-2*j)*d**i*q**j for (i,j),c in terms.items()),
                                     numeric_trace(sites,x,y,z))

    def test_continuations_and_specialized_ranks(self):
        ranks = [r['rank'] for r in rank_witness()]
        self.assertEqual(ranks,[4,4,2,1,1,0])
        census = partitions(6)
        self.assertEqual((census['continuations'],census['numeric_traces']),(64,8))

    def test_shuffled_physical_input_and_budget(self):
        edges = geometry(8,'long cycle')
        phase = placed((1,1,1,1),-1)
        f = pair_fixture(16,edges,False,phase,0,347,transpose=True)
        expected = physical_cross_walk(8,8,edges,phase)[0]
        self.assertIsNone(count_products(f.width,f.blocks,max_states=4096,tile_words=False).count)
        result = count_products(f.width,f.blocks,max_states=4096)
        self.assertEqual((result.count,result.route,result.states_visited),(expected,'tile_word_weights',3536))
        self.assertIsNone(count_products(f.width,f.blocks,max_states=result.states_needed-1).count)
