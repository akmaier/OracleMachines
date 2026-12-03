from itertools import product
from random import Random
import unittest

from experiments import cnf_palette_polynomial as anf
from experiments import cnf_palette_cubic_blocks as blocks
from experiments import measure_cnf_palette_quadratic_edits as prior

meter = prior.meter


class PolynomialTests(unittest.TestCase):
    def test_disjoint_certificate_after_eliminating_a_different_shore(self):
        source = anf.Polynomial(7,(7,56,9))
        # Exchange the last input with the output by parity substitution, so
        # the two triples overlap in the stored representation.
        changed = source.restricted_terms(0,32,95,0,0,meter())
        def swap_last(term):
            return (term & 31) | ((term & 64) >> 1) | ((term & 32) << 1)
        law = anf.Polynomial(7,tuple(map(swap_last,changed)))
        certificate = blocks.recover(law,meter())
        self.assertIsNotNone(certificate)
        self.assertNotEqual(certificate.omitted,6)
        self.assertEqual(len(certificate.triples),2)
        outputs = set()
        for choices in product(range(8),repeat=2):
            background = certificate.nearest_quadratic(choices,meter())
            error = []
            for x in range(64):
                point = x | ((x.bit_count()%2) << 6)
                value = sum(point & t == t for t in background)%2
                error.append(value ^ law.value(point,meter()))
            self.assertEqual(sum(error),14)
            outputs.add(tuple(error))
        self.assertEqual(len(outputs),64)

    def test_pivot_minimizes_expansion_when_output_is_fixed(self):
        rng = Random(54132)
        law = anf.Polynomial(8,(7,13,35,48,69,76,80))
        for _ in range(200):
            free = rng.randrange(1,128)
            forced = rng.randrange(256) & ~free
            parity = forced.bit_count()%2
            slope,offset = rng.randrange(256),rng.randrange(2)
            options = [1 << i for i in range(7) if free & (1 << i)]
            first = options[0]
            chosen = law.choose_pivot(forced | (first if parity else 0),first,free ^ first,slope,offset,meter())
            def emitted(pivot):
                rest = free ^ pivot
                linear = slope & rest
                if slope & pivot:
                    linear ^= rest
                base = forced | (pivot if parity else 0)
                count = linear.bit_count() + (offset ^ ((slope & base).bit_count()%2))
                for term in law.terms:
                    if term & ~(forced | free):
                        continue
                    if term & pivot:
                        count += (rest & ~term).bit_count() + (parity ^ ((term & rest).bit_count()%2))
                    else:
                        count += 1
                return count
            self.assertEqual(emitted(chosen),min(map(emitted,options)))

    def test_degree_bound_and_reconstruction(self):
        for k in (3,4,6,9):
            terms = (0,1,3,7,1 << (k-1))
            table = [sum(x & term == term for term in terms)%2 for x in range(1 << k)]
            for degree in (2,3,4):
                result = next(anf.descriptions(table,k,meter(),max_degree=degree),None)
                self.assertEqual(result is None,degree < 3)
                if result:
                    _,_,law,slope,constant = result
                    self.assertTrue(all(law.value(x,meter()) ^ ((x & slope).bit_count()%2) ^ constant == v
                                        for x,v in enumerate(table)))
            table[-1] ^= 1
            if k > 3:
                self.assertIsNone(next(anf.descriptions(table,k,meter()),None))
                self.assertIsNotNone(next(anf.descriptions(table,k,meter(),max_degree=k),None))

    def test_parity_pivot_and_colliding_monomials(self):
        rng = Random(251215)
        k = 7
        terms = tuple(x for x in range(1,1 << k) if x.bit_count() in (2,3,4) and rng.randrange(3)==0)
        law = anf.Polynomial(k+1,terms)
        for _ in range(400):
            free = rng.randrange(1 << (k+1))
            forced = rng.randrange(1 << (k+1)) & ~free
            pivot = free & -free
            if not pivot and forced.bit_count()%2:
                continue
            base = forced | (pivot if forced.bit_count()%2 else 0)
            rest = free ^ pivot
            slope,offset = rng.randrange(1 << (k+1)),rng.randrange(2)
            result = law.restricted_terms(base,pivot,rest,slope,offset,meter())
            values = []
            for x in range(1 << (k+1)):
                if x.bit_count()%2 or (x ^ base) & ~free:
                    continue
                z = x & rest
                expected = offset ^ ((x & slope).bit_count()%2) ^ (sum(x & term == term for term in terms)%2)
                values.append(expected)
                self.assertEqual(sum(z & term == term for term in result)%2,expected)
            self.assertEqual(law._restricted(base,pivot,rest,slope,offset,meter()),0 in values)

    def test_multiword_and_optional_low_bits(self):
        rng = Random(72188)
        k = 131
        active = (0,64,65,130)
        supports = tuple(sum(1 << active[i] for i in range(4) if mask & (1 << i)) for mask in (7,13,9))
        law = anf.Polynomial(k+1,supports)
        for _ in range(250):
            masks = [1]*(k+1)
            for i in (*active,k):
                masks[i] = rng.randrange(16)
            choices = [[d for d in range(4) if masks[i] & (1 << d)] for i in (*active,k)]
            expected = False
            for *digits,y in product(*choices):
                x = sum((d//2) << i for i,d in zip(active,digits))
                low = sum(x & term == term for term in supports)%2
                if x.bit_count()%2 == y//2 and (sum(digits)+y)%2 == low:
                    expected = True
                    break
            self.assertEqual(law.has_scope(masks,meter()),expected)

    def test_signed_and_boundary_entry_points(self):
        raw,_ = prior.signed_fixture(7,'two cubics',891455)
        run = meter()
        profile = prior.base.signed.compile_signed_nae(raw,run,scheme='cubic')
        self.assertIsInstance(profile.table.factors[0][2],anf.Polynomial)
        self.assertLessEqual(run.peak,500000)
        rows,_ = prior.fixture(3,'halfway',5522)
        shared = prior.prior.prior.previous.single.earlier.prior
        size,edges = shared.prior.hypergraph(4,4,rows)
        roots = [(u,v,None,273) for u,v in edges]+[(v,size+v,v,0) for v in range(16)]
        core = shared.boundary.compile_boundary_core(size+16,roots,'cubic',meter())
        self.assertIsInstance(core.table.factors[0][2],anf.Polynomial)
        for colors in shared.make_queries(4,4,Random(8621)):
            masks = [511 ^ (1 << (3*c)) for c in colors]
            self.assertEqual(core.decide(masks,meter()),shared.permits(colors,rows))
