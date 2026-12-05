from unittest import TestCase

from experiments.cnf_cubic_block_counts import count_products
from experiments.cnf_cubic_block_runs import block_runs, run_response
from experiments.cnf_cubic_cross_components import Work, _segment_trace
from experiments.measure_cnf_cubic_block_runs import literal_classes, order_controls, spectral_partition
from experiments.measure_cnf_cubic_cross_components import geometry
from experiments.measure_cnf_cubic_marked_cycles import phase_mask
from experiments.measure_cnf_cubic_matched_pairs import physical_cross_walk
from experiments.measure_cnf_cubic_pair_signs import pair_fixture


class BlockRunTests(TestCase):
    def test_seams_agree_with_literal_language(self):
        for n in (8, 12):
            truth = literal_classes(n)
            for mask in range(1 << n):
                bits = [(mask >> j) & 1 for j in range(n)]
                word = tuple(2*(j % 2 == 0)+bit for j, bit in enumerate(bits))
                self.assertEqual(block_runs(word, Work(None)) is not None, phase_mask(bits) in truth)
            self.assertEqual(len(truth), 2*n*(n//4-1))

    def test_full_corner_for_both_seam_signs_and_unequal_powers(self):
        for a,b in ((1,1),(1,2),(2,2),(1,3),(3,4),(1,7)):
            for y in (0,1):
                tile = (2,y,3,1-y)
                word = tile*a + tuple(t ^ 1 for t in tile)*b
                for shifted in (word, word[-1:]+word[:-1], tuple(reversed(word))):
                    runs = block_runs(shifted, Work(None))
                    self.assertEqual(sorted((runs.first, runs.second)), sorted((a,b)))
                    table, radix, stats = run_response(runs, Work(None))
                    expected = _segment_trace(shifted, radix, Work(None))
                    corner = {key:v for key,v in expected.items() if max(divmod(key//radix**2,radix)) <= a+b}
                    self.assertEqual(table, corner)
                    self.assertEqual(stats.steps, a+b+min(a,b)-2)

    def test_original_labels_and_exact_threshold(self):
        phase = 11625
        edges = geometry(8, 'long cycle')
        fixture = pair_fixture(16, edges, False, phase, 0, 379, transpose=True)
        expected = physical_cross_walk(8, 8, edges, phase)[0]
        self.assertIsNone(count_products(fixture.width, fixture.blocks, max_states=4096, run_powers=False).count)
        fit = count_products(fixture.width, fixture.blocks, max_states=3577, nested_tiles=False)
        self.assertEqual((fit.count, fit.states_visited, fit.route), (expected, 3577, 'block_run_weights'))
        miss = count_products(fixture.width, fixture.blocks, max_states=3576, nested_tiles=False)
        self.assertEqual((miss.count, miss.states_needed), (None, 3577))
        pin = 1 << fixture.width
        changed = [((a ^ pin,b,c), t ^ 1) for (a,b,c),t in fixture.blocks]
        lifted = count_products(fixture.width+2, changed, pin, pin, constant=1, max_states=3577, nested_tiles=False)
        self.assertEqual((lifted.count, lifted.states_visited), (2*((1 << fixture.width)-expected), 3577))

    def test_split_spectra_and_four_run_control(self):
        self.assertEqual(spectral_partition(8)['classes_by_order'], [1]+[3]*4+[5]*4+[7]*4+[9])
        self.assertEqual(len(order_controls()), 6)
