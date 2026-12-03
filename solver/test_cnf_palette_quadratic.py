from itertools import product
from random import Random
import unittest

from experiments import cnf_palette_quadratic as quadratic
from experiments import measure_cnf_palette_block_counts as prior


class QuadraticTests(unittest.TestCase):
    def test_interpolation_and_single_entry_edits(self):
        k = 5
        table = prior.truth_table(k,'cycle')
        desc = next(quadratic.descriptions(table,k,prior.meter()))
        out,_,law,slope,offset = desc
        self.assertEqual(out,k)
        for x,value in enumerate(table):
            self.assertEqual(law.value(x,prior.meter()) ^ ((x & slope).bit_count()%2) ^ offset, value)
            edited = table.copy()
            edited[x] ^= 1
            self.assertIsNone(next(quadratic.descriptions(edited,k,prior.meter()),None))

    def test_multilimb_restrictions_and_optional_low_bits(self):
        rng = Random(50112)
        n = 132
        rows = [0]*n
        edges = [(i,j) for i in range(n-1) for j in range(i) if rng.random() < 0.1]
        for i,j in edges:
            rows[i] |= 1 << j
            rows[j] |= 1 << i
        law = quadratic.Quadratic(tuple(rows))
        observed = set()
        for sample in range(120):
            base = [rng.randrange(4) for _ in range(n)]
            change = rng.sample(range(n),sample%4)
            masks = [1 << x for x in base]
            for i in change:
                masks[i] = rng.randrange(16)
            allowed = [[d for d in range(4) if masks[i] & (1 << d)] for i in change]
            expected = False
            for choices in product(*allowed):
                digits = base.copy()
                for i,d in zip(change,choices):
                    digits[i] = d
                if sum(d//2 for d in digits)%2:
                    continue
                value = sum((digits[i]//2)*(digits[j]//2) for i,j in edges)%2
                if sum(d%2 for d in digits)%2 == value:
                    expected = True
                    break
            self.assertEqual(law.has_scope(masks,prior.meter()),expected)
            observed.add(expected)
        self.assertEqual(observed,{False,True})

    def test_streamed_decoder_agrees_on_duplicates_missing_and_inconsistent_rows(self):
        raw,_ = prior.signed_fixture(5,'cycle',2331)
        rng = Random(35)
        long_rows = [i for i,row in enumerate(raw) if len(row) == 5]
        decode = prior.base.signed._decode
        def compare(rows):
            normal = decode(rows,prior.meter())
            self.assertEqual(decode(rows,prior.meter(),streamed=True),normal)
            return normal
        self.assertIsNotNone(compare(raw + raw[:33]))
        for i in rng.sample(long_rows,15):
            self.assertIsNone(compare(raw[:i]+raw[i+1:]))
            other = raw[rng.choice(long_rows)][0]
            changed = list(raw[i])
            changed[0] = other
            compare(raw + (tuple(changed),))

    def test_raw_six_input_cycle_and_boundary(self):
        raw,_ = prior.signed_fixture(7,'cycle',118623)
        run = prior.meter()
        compiled = prior.base.signed.compile_signed_nae(raw,run,scheme='quadratic')
        self.assertIsInstance(compiled.table.factors[0][2],quadratic.Quadratic)
        self.assertLessEqual(run.peak,500000)
        self.assertGreater(run.counts['check_streamed_nae_matchings'],0)
        rows,_ = prior.fixture(3,'cycle',3232)
        shared = prior.previous.single.earlier.prior
        size,edges = shared.prior.hypergraph(4,4,rows)
        roots = [(u,v,None,273) for u,v in edges] + [(v,size+v,v,0) for v in range(16)]
        core = shared.boundary.compile_boundary_core(size+16,roots,'quadratic',prior.meter())
        self.assertIsInstance(core.table.factors[0][2],quadratic.Quadratic)
        for colors in shared.make_queries(4,4,Random(8621)):
            masks = [511 ^ (1 << (3*c)) for c in colors]
            self.assertEqual(core.decide(masks,prior.meter()),shared.permits(colors,rows))
