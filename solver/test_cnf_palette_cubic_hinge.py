"""Check hidden cubic selectors, the indexed nearest quadratics, and physical certificates."""
from itertools import combinations
import unittest

from experiments import measure_cnf_palette_cubic_hinge as study

hinge = study.hinge
meter = study.meter
Polynomial = study.core.anf.Polynomial


class HingeTests(unittest.TestCase):
    def test_all_five_bit_cubic_parts(self):
        # Forward-generate products in the exterior algebra, independently of the recognizer.
        bits = [1<<i for i in range(5)]
        triples = [a|b|c for a,b,c in combinations(bits,3)]
        counts = [0]*(1<<len(triples))
        for selector in range(1,32):
            pivot = selector & -selector
            images = [0]
            for a,b in combinations([bit for bit in bits if bit!=pivot],2):
                top = sum(1<<j for j,t in enumerate(triples) if t & (a|b)==a|b and selector & (t^a^b))
                images += [v^top for v in images]
            for top in set(images):
                counts[top] += 1
        for code,selectors in enumerate(counts):
            poly = Polynomial(6,tuple(t for j,t in enumerate(triples) if code & (1<<j)))
            model = hinge.recover(poly,meter())
            if code==0:
                self.assertIsNone(model)
            else:
                self.assertIn(selectors,(1,7))
                self.assertEqual(len(model.pairs),1 if selectors==7 else 2)

    def test_all_named_lifts_with_affine_noise_and_unused_coordinate(self):
        for k in (5,6):
            poly,slope,groups,noise = study.sums.fixture(k,study.terms_for(2),5,1,1183,'linear')
            model = hinge.recover(poly,meter(),slope=slope,constant=1)
            self.assertEqual(model.selector,groups[0][0])
            axes = study.previous.axes(k)
            full = (1<<(1<<k))-1
            truth = study.sums.physical_truth(k,study.terms_for(2),groups,noise)^full
            returned = set()
            for index in range(model.count):
                q = model.lift(index,meter())
                study.check_expansion(poly,slope,1,model,index,q,meter())
                returned.add(study.previous.packed_edges(q.edges.neighbors,q.slope,q.constant,axes,full))
            self.assertEqual(returned,study.previous.reference_nearest(truth,k,axes))
            with self.assertRaises(ValueError):
                study.check_expansion(poly,slope,0,model,index,q,meter())
            for invalid in (-1,model.count):
                with self.assertRaises(ValueError):
                    model.lift(invalid,meter())

    def test_six_bit_separation_and_corrupt_certificate(self):
        import json
        from experiments import audit_cnf_cubic_sum_certificate as standalone
        from experiments import cnf_palette_cubic_phase_certificate as phase
        source = study.Path(study.__file__).parent/'results/cnf-palette-cubic-hinge/six-bit-walsh.json'
        proof = json.loads(source.read_bytes())
        law = study.core.factor(Polynomial(7,tuple(proof['triples'])),meter())
        nearest,report = phase.compile_donor(law,proof,meter())
        self.assertEqual((nearest.distance,nearest.count,report['quadratic_classes']),(16,448,512))
        self.assertEqual(standalone.audit(proof)['integer_identities'],1024)
        proof['bias_sum'] += 2
        with self.assertRaises((ValueError,AssertionError)):
            phase.compile_donor(law,proof,meter())
        with self.assertRaises(AssertionError):
            standalone.audit(proof)
        covered = study.two_selector_bound((21,37,41,38,26))
        self.assertEqual(covered['local_correlation'],28)
        self.assertEqual(sum(covered['twist_bounds'].values()),64)

    def test_declines_and_cancellation(self):
        self.assertIsNone(hinge.recover(Polynomial(7,(7,56)),meter()))
        self.assertIsNone(hinge.recover(Polynomial(7,(7,7)),meter()))
        self.assertIsNone(hinge.recover(Polynomial(7,(7,15)),meter()))
        with self.assertRaises(ValueError):
            hinge.recover(Polynomial(7,(65,)),meter())
        # A cancelled leading triple must not supply the three selector coordinates.
        model = hinge.recover(Polynomial(7,(56,56,7)),meter())
        self.assertEqual((model.count,model.distance),(8,8))


if __name__=='__main__':
    unittest.main()
