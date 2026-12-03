from itertools import product
from random import Random
import unittest

from experiments import cnf_palette_block_counts as blocks
from experiments import measure_cnf_palette_weight_set as previous

meter = previous.single.meter


class BlockCountTests(unittest.TestCase):
    def test_edit_moves_from_one_to_two_then_three_counts(self):
        k = 5
        expected = [([1, 5], 1), ([1, 1, 4], 2), ([1, 1, 1, 3], 3)]
        for edits,(sizes,minimum) in zip(((), (1,), (1, 3)), expected):
            truth = [((9 >> x.bit_count()) & 1) ^ (x in edits) for x in range(1 << k)]
            groups,_,_ = blocks.exchangeable_groups(truth, k, meter())
            self.assertEqual(sorted(g.bit_count() for g in groups), sizes)
            found = list(blocks.descriptions(truth, k, meter()))
            if minimum <= 2:
                self.assertEqual(len(found), 1)
                self.assertIsInstance(found[0][2], blocks.TwoCounts if minimum == 2 else blocks.symmetric.WeightSet)
            else:
                self.assertEqual(found, [])

    def test_multiword_weight_grid_and_complete_queries(self):
        k = 15
        first = sum(1 << i for i in range(0,k,2))
        stride = first.bit_count()+1
        cells = stride*(k-first.bit_count()+1)
        mask = sum(1 << i for i in (0, 3, 26, 63, 64, cells-1))
        odd = sum(((i%stride+i//stride)%2) << i for i in range(cells))
        rule = blocks.TwoCounts(k, first, mask, odd)
        rng = Random(934)
        for x in [0, (1 << k)-1, *(rng.randrange(1 << k) for _ in range(90))]:
            low_bits = rng.randrange(1 << k)
            index = (x & first).bit_count() + stride*(x & ~first).bit_count()
            expected = 2*(x.bit_count()%2) + (low_bits.bit_count()%2 ^ ((mask >> index) & 1))
            data = [2*((x >> i) & 1) + ((low_bits >> i) & 1) for i in range(k)]
            for output in range(4):
                colors = [0 if v == choice else 1 + (i == k)
                          for i,choice in enumerate([*data,output]) for v in range(4)]
                self.assertEqual(rule.point(colors, meter()), output != expected)

    def test_anonymous_binding_and_both_entry_points(self):
        k = 3
        rows,names = previous.scopes_from_correction(k, 132, lambda x,_: int(x in (1,2)))
        recovered,law = blocks.recover(rows, k+1, meter())
        self.assertIsInstance(law, blocks.TwoCounts)
        edges = set(rows)
        for choices in product(range(4), repeat=k+1):
            pinned = {names[4*i+x] for i,x in enumerate(choices)}
            colors = [0 if v in pinned else 1+(v in names[-4:]) for v in recovered]
            self.assertEqual(law.point(colors,meter()), tuple(sorted(pinned)) not in edges)
        prior = previous.single.earlier.prior
        size, graph = prior.prior.hypergraph(k+1,4,rows)
        roots = [(u,v,None,273) for u,v in graph] + [(v,size+v,v,0) for v in range(4*(k+1))]
        core = prior.boundary.compile_boundary_core(size+4*(k+1), roots, 'block-counts', meter())
        self.assertIsInstance(core.table.factors[0][2], blocks.TwoCounts)
        for colors in prior.make_queries(k+1,4,Random(8621)):
            self.assertEqual(core.decide([511 ^ (1 << (3*c)) for c in colors], meter()),
                             prior.permits(colors,rows))
        raw,_ = previous.signed_fixture(6,'asymmetric edit',712500)
        profile = previous.base.signed.compile_signed_nae(raw, meter(), scheme='block-counts')
        self.assertIsInstance(profile.table.factors[0][2], blocks.TwoCounts)
