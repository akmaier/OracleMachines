"""Cross-check physical ANF conversion, lower-degree carries and dense cubic support."""
from itertools import combinations
from unittest import TestCase

from experiments import cnf_palette_binary_trace as binary
from experiments import cnf_palette_cubic_profiles as profiles
from experiments import cnf_palette_cyclic_profiles as cyclic
from experiments import cnf_palette_subfield_witness as witness
from experiments import verify_cnf_palette_wide_witness as verify
from experiments.measure_cnf_palette_cubic_profiles import recoding


def trace_value(polynomial,constant,powers,mul,pivots):
    value = 0
    for indices,c in polynomial.items():
        for i in indices:
            c = mul(c,powers[i])
        value ^= c
    return (binary.minor.coordinates(value,pivots).bit_count()%2)^constant


class BinaryTraceTests(TestCase):
    def test_all_degrees_with_carries_in_even_odd_and_hidden_coordinates(self):
        for s in (4,5,6,7,8,11):
            _,raw,basis = verify.normal_chart(s,s)
            forward,back = recoding(s,48031+s)
            def mul(x,y):
                return forward(raw(back(x),back(y)))
            chart = binary.BinaryTraceChart(s,forward(basis[0]),mul)
            terms = [0,1,6,7,1|(1<<(s-1))|(1<<(s-2)),3,3,2,2]
            results = []
            for merge in (True,False):
                coeffs,constant,_ = chart.convert(terms,merge_pairs=merge)
                results.append({k:witness.linear_image(v,chart.to_physical) for k,v in coeffs.items()})
                self.assertEqual(constant,1)
            # Convert the labels back independently to keep enumeration inexpensive.
            polynomials = [{k:back(v) for k,v in p.items()} for p in results]
            pivots = binary.minor.binary_basis(basis)
            for x in range(1<<s):
                want = sum((x&t)==t for t in terms)%2
                powers = cyclic.conjugate_values(back(x),s,raw)
                for p in polynomials:
                    self.assertEqual(trace_value(p,constant,powers,raw,pivots),want,(s,x))

    def test_all_monomials_against_alternating_tensor(self):
        s = 7
        _,mul,b = verify.normal_chart(s,s)
        chart = binary.BinaryTraceChart(s,b[0],mul)
        # Existing physical-coordinate decoder uses independent trace-Gram inversion.
        _,gram = profiles.trace_gram([1<<j for j in range(s)],mul,1)
        duals = profiles.trace_duals(gram)
        powers = [duals]
        for _ in range(1,s):
            powers.append([mul(v,v) for v in powers[-1]])
        orbits = profiles.orbit_partition(s,())
        for axes in combinations(range(s),3):
            mask = sum(1<<j for j in axes)
            spectrum,_ = profiles.cubic_spectrum([mask],s,mul,powers,orbits)
            coefficients,_,_ = chart.convert([mask])
            self.assertEqual([witness.linear_image(coefficients.get((0,a,b),0),chart.to_physical)
                              for a,b,_,_ in orbits],spectrum)

            dual_words = [chart.dual(1<<i) for i in axes]
            for a,b,_,_ in orbits:
                self.assertEqual(chart.cubic_coefficient(dual_words,a,b),coefficients.get((0,a,b),0))

    def test_normal_batch_entry_solves_original_anfs(self):
        from tempfile import TemporaryDirectory
        from experiments import cnf_palette_block_relations as block
        from experiments import measure_cnf_palette_wide_witness as wide
        s = 11
        field = verify.normal_chart(s,s)
        chart = binary.BinaryTraceChart(s,field[2][0],field[1])
        fixed,_ = wide.setup(s,s)
        targets = [[0,7,5,1],[0,9,3],[],[7,7,0]]
        with TemporaryDirectory() as temp:
            fits = fixed.solve_binary_many(chart,targets,block.build_native(temp),binary.minor.build_native(temp),52001)
        for (slopes,selector,constant),terms in zip(fits,targets,strict=True):
            self.assertEqual(constant,terms.count(0)%2)
            verify.evaluate_labels(s,s,field,fixed.exterior.supports,slopes,selector,None,range(1<<s),
                                   binary_anf=[t for t in terms if t])
        restricted,_ = wide.setup(s,1)
        with self.assertRaises(ValueError):
            restricted.solve_binary_many(chart,[],None,None,52001)
        field = verify.normal_chart(6,6)
        chart = binary.BinaryTraceChart(6,field[2][0],field[1])
        with self.assertRaises(ValueError):
            chart.cubic_coefficient([1,2,4],2,4)

    def test_free_selector_and_duplicates(self):
        s = 11
        _,mul,basis = verify.normal_chart(s,s)
        chart = binary.BinaryTraceChart(s,basis[0],mul)
        coefficients,constant,_ = chart.convert([0,5,7,12,12,1,0])
        cubic,selector = binary.split_trace(coefficients,s)
        self.assertEqual(witness.trace_polynomial(s,s,[],[[0]*s],selector),
                         {k:v for k,v in coefficients.items() if len(k)<3})
        self.assertTrue(cubic)
        self.assertEqual(constant,0)
        self.assertEqual(chart.convert([7,7,0,0])[:2],({},0))
        for bad in (-1,1<<s,15):
            with self.assertRaises(ValueError):
                chart.convert([bad])
        with self.assertRaises(ValueError):
            binary.BinaryTraceChart(s,1,mul)
        with self.assertRaises(ValueError):
            chart.dual(1<<s)
