"""Cross-check cubic transporters and the orbit cover against independent enumeration."""
from itertools import permutations
import unittest

from experiments import cnf_palette_cubic_symmetry as symmetry
from experiments import cnf_palette_cubic_transport as transport
from experiments import measure_cnf_palette_cubic_core as study


def prototype(family):
    r,terms,_,_ = study.FAMILIES[family]
    return study.core.factor(study.core.anf.Polynomial(r+1,terms),study.meter())


class CubicSymmetryTests(unittest.TestCase):
    def test_walsh_transport_against_affine_group(self):
        # Exhaust the group independently, in ordinary point coordinates.
        todo = set(range(256))
        while todo:
            first = min(todo)
            orbit = set()
            for a,b,c in permutations(range(1,8),3):
                if a ^ b == c:
                    continue
                for shift in range(8):
                    images = [shift ^ (a if p&1 else 0) ^ (b if p&2 else 0)
                              ^ (c if p&4 else 0) for p in range(8)]
                    orbit.add(sum(((first >> i)&1) << q for i,q in enumerate(images)))
            todo -= orbit
            for other in range(256):
                found = symmetry.transporter(first,other,3,study.meter())
                self.assertEqual(found is not None,other in orbit)
                if found is not None:
                    matrix,offset = found
                    images = symmetry.point_images(matrix,3,study.meter())
                    self.assertEqual(sum(((first >> i)&1) << (q ^ offset)
                                         for i,q in enumerate(images)),other)

    def test_minimum_orbits_and_mixed_reuse(self):
        for family,sizes,occupancies in [('56 seeds',[56],[12]),
                                         ('rank-seven extension',[40,48],[24,28])]:
            donor = prototype(family)
            run = study.meter
            nearest = symmetry.minima.nearest(donor,run())
            packed = symmetry.compress(nearest,run())
            flat = packed.flatten(run())
            self.assertEqual(sorted(packed.cover.sizes),sizes)
            self.assertEqual(sorted((e.bit_count()+max(abs(v) for v in
                             symmetry.walsh(e,len(donor.forms),run())[1:]))//2
                             for e in packed.cover.roots),occupancies)
            for i,seed in enumerate(nearest.seeds):
                self.assertEqual(packed.error(i,run()),seed)
                self.assertEqual(packed.lift(i,i%(1<<len(donor.forms)),run()),
                                 nearest.lift(i,i%(1<<len(donor.forms)),run()))
                self.assertEqual(flat.lift(i,3,run()),nearest.lift(i,3,run()))
            k = len(donor.forms)+2
            values,_ = study.planted(k,family,514261)
            _,_,target,_,_ = next(study.core.descriptions(values,k,run()))
            result = transport.transfer(packed.cover,target,run())
            self.assertIsNotNone(result)
            cover,_,_ = result
            expected = symmetry.minima.nearest(target,run())
            regenerated = [e for i in range(len(cover.roots)) for e in cover.seeds(i,run())]
            self.assertCountEqual(expected.seeds,regenerated)
            self.assertEqual(expected.distance,cover.distance)

    def test_inequivalent_tensors(self):
        first = prototype('56 seeds')
        self.assertIsNone(transport.tensor_map(first,prototype('hinge'),study.meter()))
        self.assertIsNone(transport.tensor_map(first,prototype('disjoint'),study.meter()))
