from itertools import product
from math import comb
from unittest import TestCase

from experiments.cnf_cubic_cross_components import Work
from experiments.cnf_cubic_marked_decoder import zero_slice
from experiments.cnf_cubic_pair_mark_decoder import (
    pair_letters, recover_pair_mark_band, recover_pair_mark_cycle, recover_pair_mark_quartic, recover_pair_mark_slice,
    reverse_complement,
)
from experiments.cnf_cubic_pair_run_lengths import marked_runs
from experiments.cnf_cubic_pair_trace_rows import (
    RunTraceRows, band_from_cycle, interval_probe, quartic_at_two, quartic_from_cycle, quartic_from_slice,
)
from experiments.cnf_cubic_tile_algebra import trace_polynomial
from experiments.measure_cnf_cubic_pair_interleavings import interleave
from experiments.measure_cnf_cubic_pair_mark_decoder import band_from_word
from experiments.measure_cnf_cubic_pair_trace_rows import inventory_of


class PairTraceRowTests(TestCase):
    def test_packed_rows_against_subsets_and_the_formal_trace(self):
        for n in range(1, 8):
            reduced_profiles = {}
            for word in product((0, 1), repeat=n-1):
                runs = marked_runs(word)
                m = len(runs)//2
                inv = inventory_of(runs)
                chart = RunTraceRows.for_inventory(inv, m)
                full_code = chart.trace(runs)
                reduced = RunTraceRows.sufficient_for_equality(inv)
                self.assertEqual(reduced_profiles.setdefault((inv,reduced.trace(runs)),full_code),full_code)
                rows = chart.unpack(full_code)
                # Normalized deck in the basis z**k * (1+z)**(m-k).
                deck_rows = [{} for _ in rows]
                for mask in product((0, 1), repeat=len(runs)):
                    k = sum(bit != mask[j-1] for j, bit in enumerate(mask))//2
                    degree = sum(bit*length for bit, length in zip(mask, runs))
                    for h in range(k, m+1):
                        row = deck_rows[h]
                        row[degree] = row.get(degree, 0) + (-1)**sum(mask)*comb(m-k, h-k)
                self.assertEqual(rows, [{j:x for j,x in row.items() if x} for row in deck_rows])
                terms = trace_polynomial(pair_letters(word), Work(None))[0]
                for h, row in enumerate(rows):
                    for r in (-3, 2):
                        expected = sum(c*comb(n-i-j,h)*(1-r)**(2*(n-i-j))*(-r)**i*(1+r*r)**j
                                       for (i,j),c in terms.items() if n-i-j >= h)
                        self.assertEqual(sum(v*r**k for k,v in row.items()), expected)
                self.assertEqual(interval_probe(runs), sum(v*(1<<j) for j,v in rows[1].items()))
                for h in range(m+1):
                    prefix = RunTraceRows.for_inventory(inv,h)
                    self.assertEqual(prefix.unpack(prefix.trace(runs)),rows[:h+1])

    def test_global_diagonal_fiber_with_no_layout_given(self):
        # Exhaust *all* length-14 suffixes against the global diagonals of
        # the 3-pair inner family. No layout assumption in the reference.
        target = {}
        for fine in product((0, 1), repeat=2):
            word = interleave(fine, (0, 1, 1, 0))
            target[band_from_word(word, 1, Work(None))] = set()
        for word in product((0, 1), repeat=14):
            band = band_from_word(word, 1, Work(None))
            if band in target:
                target[band].add(min(word, reverse_complement(word)))
        for band, expected in target.items():
            answer = recover_pair_mark_band(band, Work(None))
            self.assertEqual(set(answer.representatives), expected)
            for word in expected:
                value = quartic_at_two(marked_runs(word), Work(None))
                self.assertEqual(recover_pair_mark_quartic(band,value,Work(None)).representatives, (word,))
            self.assertIsNone(recover_pair_mark_quartic(band,-1,Work(None)))

    def test_fivefold_even_and_composite_roots_against_divisor_projections(self):
        from experiments.measure_cnf_cubic_pair_fibers import scan_seed_diagonal
        for m in (2, 4, 6, 8, 9, 12):
            for seed in range(min(32, 1<<(m-1))):
                fine = tuple((seed>>j)&1 for j in range(m-1))
                word = interleave(fine,(1,0,0,1))
                expected = set()
                def visit(other):
                    expected.add(min(other,reverse_complement(other)))
                scan_seed_diagonal(word,Work(None),visit)
                band = band_from_word(word,-1,Work(None))
                self.assertEqual(set(recover_pair_mark_band(band,Work(None)).representatives),expected)

    def test_fivefold_quartic_difference_and_physical_layer(self):
        for size in range(1, 8):
            for fine in product((0,1), repeat=size):
                base = 4**size
                upper = 3*sum(4**j for j,bit in enumerate(fine) if not bit)
                lower = 3*sum(4**(size-1-j) for j,bit in enumerate(fine) if bit)
                words = [interleave(fine, c) for c in ((0,1,1,0),(1,0,0,1))]
                a,b = [quartic_at_two(marked_runs(w), Work(None)) for w in words]
                self.assertEqual(a-b, 6*base*(upper-lower)*(
                    (upper+lower)*(8*base+2)+16*base**2-12*base+5))
                self.assertEqual(a==b, fine==reverse_complement(fine))
        for word in ((1,), (1,0,0), interleave((0,0),(0,1,1,0))):
            for sign in (-1,1):
                table = zero_slice(pair_letters(word), sign, Work(None))
                value = quartic_at_two(marked_runs(word), Work(None))
                self.assertEqual(quartic_from_slice(table,len(word)+1,sign,Work(None)), value)
                seam = int(sign < 0)
                cycle = tuple((v ^ bit) | (2*(j % 2)) for v in pair_letters(word)
                              for j,bit in enumerate((0,seam,1,1-seam)))
                self.assertEqual(quartic_from_cycle(cycle, sign, Work(None)), value)
                self.assertEqual(band_from_cycle(cycle, Work(None)), band_from_word(word,sign,Work(None)))
                answer = recover_pair_mark_slice(table, Work(None))
                self.assertIn(min(word,reverse_complement(word)), answer.representatives)
                self.assertEqual(recover_pair_mark_cycle(cycle, Work(None)), answer)
                self.assertIsNone(recover_pair_mark_cycle((4,)+cycle[1:], Work(None)))
