"""Independent truth tables and exhaustive cubic tops for the hidden-factor decoder."""
from itertools import combinations,product
from unittest import TestCase
from experiments import cnf_palette_binary_trace as binary
from experiments import cnf_palette_trace_factors as factors
from experiments import verify_cnf_palette_wide_witness as verify


def chart_at(s):
    _,mul,b = verify.normal_chart(s,s)
    return binary.BinaryTraceChart(s,b[0],mul)


def parity(m,t):
    return (m&t).bit_count()%2


class TraceFactorTests(TestCase):
    def test_complete_five_bit_cubic_census(self):
        s = 5
        chart = chart_at(s)
        axes = [sum(1<<j for j in triple) for triple in combinations(range(s),3)]
        monomials = [chart.convert([mask])[0] for mask in axes]
        # Independent Boolean polarization, one bit per named square-free cubic.
        allowed = set()
        for rows in combinations(range(1,1<<s),3):
            if len(binary.minor.binary_basis(rows))<3:
                continue
            word = 0
            for j,mask in enumerate(axes):
                v = mask
                value = 0
                while v:
                    value ^= all(parity(m,v) for m in rows)
                    v = (v-1)&mask
                word |= value<<j
            allowed.add(word)
        self.assertEqual(len(allowed),155)
        for word in range(1<<len(axes)):
            trace = binary.combine((k,v) for j,d in enumerate(monomials) if word&(1<<j) for k,v in d.items())
            fit = chart.factor_cubic(trace)
            self.assertEqual(fit is not None,word==0 or word in allowed)
            if fit is not None:
                for t in range(1<<s):
                    expected = sum(1 for j,m in enumerate(axes) if word&(1<<j) and (m&t)==m)%2
                    self.assertEqual(fit.evaluate(chart,t),expected)

    def test_affine_cosets_and_partial_counts(self):
        chart = chart_at(5)
        masks = (3,12,16)
        # Interpolate source ANF on ordinary labels, independently of trace products.
        original = [sum(parity(m,t)<<j for j,m in enumerate(masks)) for t in range(32)]
        for b in range(8):
            anf = [int(x==b) for x in original]
            for j in range(5):
                for i in range(32):
                    if i&(1<<j):
                        anf[i] ^= anf[i^(1<<j)]
            trace,c,_ = chart.convert([i for i,x in enumerate(anf) if x])
            fit = chart.factor_cubic(trace,c)
            self.assertIsNotNone(fit)
            hom = fit.homogeneous_masks()
            self.assertEqual(hom is not None,b!=0)
            for t in range(32):
                self.assertEqual(fit.evaluate(chart,t),original[t]==b)
                if hom:
                    self.assertEqual(all(parity(m,t) for m in hom),original[t]==b)
            for digits in product(range(3),repeat=5):
                fixed = sum(1<<j for j,x in enumerate(digits) if x)
                bits = sum(1<<j for j,x in enumerate(digits) if x==2)
                models = [t for t in range(32) if t&fixed==bits and original[t]==b]
                count,label = fit.coset_completion(5,fixed,bits)
                self.assertEqual(count,len(models))
                self.assertTrue(label in models if models else label is None)

    def test_short_orbits_and_rejected_completions(self):
        for s in (6,9,12):
            chart = chart_at(s)
            masks = (3,5,12)
            trace = chart.product_trace(masks)
            # Absolute trace of these perturbations vanishes on the short orbits.
            key = (0,s//3,2*s//3)
            trace[key] = trace.get(key,0)^1^(1<<(s//3))
            if s%2==0:
                short = (0,s//2)
                trace[short] = trace.get(short,0)^1^(1<<(s//2))
            fit = chart.factor_cubic(trace)
            self.assertIsNotNone(fit)
            for t in range(1<<min(s,7)):
                self.assertEqual(fit.evaluate(chart,t),all(parity(m,t) for m in masks))
            trace[key] ^= 1
            self.assertIsNone(chart.factor_cubic(trace))
            pure_low = chart.factor_cubic({(0,):1},1)
            self.assertEqual(pure_low.masks,())
            with self.assertRaises(ValueError):
                pure_low.coset_completion(s,0,0)
        chart = chart_at(11)
        for bad in ({(1,2,3):1},{(0,2,2):0},{(0,):1<<11}):
            with self.assertRaises(ValueError):
                chart.factor_cubic(bad)

    def test_disjoint_recovery_and_falsification_at_every_orbit(self):
        from experiments.cnf_palette_cubic_profiles import orbit_partition
        for s in (9,11,13):
            chart = chart_at(s)
            trace = chart.product_trace((5,11,19))
            proposals = []
            for step in (1,2,s-1):
                keys = []
                def read(k):
                    keys.append(k)
                    return trace.get(k,0)
                roots = factors.propose_duals(chart,read,step=step)
                proposals.append((roots,set(keys)))
            self.assertEqual(proposals[0][0],proposals[1][0])
            self.assertEqual(proposals[0][0],proposals[2][0])
            self.assertTrue(proposals[0][1].isdisjoint(proposals[1][1]))
            for a,b,_,_ in orbit_partition(s,()):
                bad = dict(trace)
                bad[0,a,b] = bad.get((0,a,b),0)^1
                self.assertIsNone(chart.factor_cubic(bad))
