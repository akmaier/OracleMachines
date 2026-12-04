"""Cross-check primary-component routing, canonical states and recipe collisions."""
from itertools import product
from random import Random
from unittest import TestCase

from experiments import cnf_palette_cyclic_minor as minor
from experiments import cnf_palette_subfield_witness as witness
from experiments import cnf_palette_cyclic_profiles as cyclic
from experiments.measure_cnf_palette_joint_templates import BinaryRouter
from experiments.measure_cnf_palette_wide_witness import setup


class JointTemplateTests(TestCase):
    def test_exhaustive_small_even_and_odd_periods(self):
        rng = Random(55301)
        for period in (1,2,3,4,5,6):
            size = 1<<period
            cases = [[{},{}],[{0:3%size},{0:3%size}]]
            cases += [[{k:rng.randrange(size) for k in range(2)} for _ in range(2)] for _ in range(3)]
            for templates in cases:
                router = witness.OrbitTemplates(period,templates)
                observed = {}
                for weights in product(range(size),repeat=2):
                    t = router.target(weights)
                    pair = (t.get(0,0),t.get(1,0))
                    observed[pair] = observed.get(pair,0)+1
                self.assertEqual(len(observed),1<<router.image_bits)
                self.assertEqual(set(observed.values()),{1<<router.kernel_bits})
                generators = [router.target(w) for w in router.generator_recipes()]
                reduced = witness.OrbitTemplates(period,generators)
                states = set()
                for pair in product(range(size),repeat=2):
                    t = {i:v for i,v in enumerate(pair) if v}
                    state = router.encode(t)
                    if pair in observed:
                        states.add(state)
                        self.assertEqual(reduced.target(router.generator_weights(state)),t)
                        self.assertEqual(router.target(router.weights(state)),t)
                    else:
                        self.assertIsNone(state)
                self.assertEqual(states,set(range(1<<router.image_bits)))
                self.assertIsNone(router.recognize({'outside':1}))
                collisions = []
                for kernel,bits in router.collisions():
                    self.assertEqual(router.target(kernel),{})
                    for h in range(bits):
                        collisions.append(sum(minor.rotate(v,h,period)<<(i*period) for i,v in enumerate(kernel)))
                self.assertEqual(len(collisions),router.kernel_bits)
                self.assertEqual(len(minor.binary_basis(collisions)),router.kernel_bits)

    def test_nonunit_pivot_then_inconsistent_dependent_row(self):
        router = witness.OrbitTemplates(8,[{'a':3,'b':5},{'a':3,'b':5}])
        self.assertEqual((router.image_bits,router.kernel_bits),(7,9))
        self.assertIsNone(router.encode({'a':1}))
        self.assertIsNone(router.encode({'a':3,'b':4}))
        for t in (0,1,7,31,255):
            u,v = router.target([t,12]),router.target([11,t])
            total = {k:u.get(k,0)^v.get(k,0) for k in u.keys()|v.keys()}
            self.assertEqual(router.encode(total),router.encode(u)^router.encode(v))

    def test_higher_rank_and_primary_torsion_against_binary_images(self):
        rng = Random(55657)
        for period in (8,12,18,22,35):
            modulus = (1<<period)|1
            base = [{i:rng.getrandbits(period) for i in range(5)} for _ in range(4)]
            templates = [{i:minor.multiply(v,c,modulus) for i,v in t.items()}
                         for t,c in zip(base,(1,3,7,9))]
            templates.append({i:templates[0][i]^templates[1][i] for i in range(5)})
            router = witness.OrbitTemplates(period,templates)
            binary = BinaryRouter(period,templates)
            self.assertEqual(router.image_bits,len(binary.pivots))
            local_minima = []
            for f in cyclic.rotation_factors(period):
                projector = cyclic.primary_projector(period,f)
                projected = [{k:minor.multiply(v,projector,modulus) for k,v in t.items()} for t in templates]
                multiple = [{k:minor.multiply(v,f,modulus) for k,v in t.items()} for t in projected]
                dimension = len(BinaryRouter(period,projected).pivots)-len(BinaryRouter(period,multiple).pivots)
                local_minima.append(dimension//(f.bit_length()-1))
            self.assertEqual(len(router.generator_recipes()),max(local_minima))
            for _ in range(16):
                t = router.target([rng.getrandbits(period) for _ in templates])
                for candidate in (t,{**t,0:t.get(0,0)^1}):
                    a,b = router.recognize(candidate),binary.recognize(candidate)
                    self.assertEqual(a is None,b is None)
                    if a is not None:
                        self.assertEqual(router.target(a),router.target(b))

    def test_uniform_spare_constructor_bypasses_the_border(self):
        for s in (5,6,8,11,22,82):
            t = {(1,j):1<<(j%s) for j in range(2,s-1)}
            slope = witness.clean_spare_slope(s,t)
            self.assertEqual(witness.trace_polynomial(s,s,[],[slope],{}),{(0,a,b):v for (a,b),v in t.items()})
        chart,_ = setup(11,11)
        target = {(1,2):5,(1,8):3}
        zero,fit = chart.solve_many([{},target],None,None,0)
        self.assertFalse(any(any(row) for row in zero[0]))
        self.assertEqual(fit[0][-1],witness.clean_spare_slope(11,target))
        self.assertIsNone(witness.clean_spare_slope(11,{(2,4):1}))
        with self.assertRaises(ValueError):
            witness.clean_spare_slope(11,{(1,10):1})

    def test_empty_library_and_noncanonical_inputs(self):
        for templates in ([],[{},{}]):
            router = witness.OrbitTemplates(7,templates)
            self.assertEqual(router.encode({}),0)
            self.assertIsNone(router.encode({0:1}))
            with self.assertRaises(ValueError):
                router.weights(1)
            with self.assertRaises(ValueError):
                router.encode({0:128})
