"""Exact binary border solves, support minima and proper physical cubic images."""
from itertools import combinations
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase

from experiments import cnf_palette_block_relations as block
from experiments import cnf_palette_cyclic_minor as minor
from experiments import cnf_palette_cyclic_profiles as cyclic
from experiments import measure_cnf_palette_cyclic_minor as earlier


class BinaryBorderTests(TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.exe = block.build_native(temp.name)

    def test_rectangular_and_rank_deficient_systems(self):
        rng = Random(50137)
        for nr,nc in ((0,0),(0,9),(9,0),(11,19),(31,17),(80,80),(257,256),(389,513)):
            columns = [tuple(i for i in range(nr) if rng.random()<0.12) for _ in range(nc)]
            if nc>=3:
                columns[-2:] = [columns[0],()]
            rows = block.transpose(columns,nr)
            masks = [sum(1 << r for r in col) for col in columns]
            pivots = minor.binary_basis(masks)
            for target in (rng.getrandbits(nr),sum(1 << i for i in columns[0]) if nc else 0):
                result = block.border_solve(rows,columns,self.exe,target=target,kernel_limit=4)
                self.assertEqual(result['rank'],len(pivots))
                try:
                    minor.coordinates(target,pivots)
                except KeyError:
                    self.assertIsNone(result['solution'])
                else:
                    self.assertIsNotNone(result['solution'])
                self.assertEqual(len(result['kernel']),min(nc-len(pivots),4))

    def test_exterior_basis_after_nonsystematic_mixing(self):
        # No private coordinate is available to every row in the second basis.
        s = 22
        original = [[2,5,8],[3,7,9],[4,10,12]]
        a,b,c = map(set,original)
        bases = (original,[sorted(a^b),sorted(b^c),sorted(a^b^c)])
        ranks = []
        for supports in bases:
            exterior = block.ExteriorColumns(s,supports)
            columns = list(exterior.columns())
            self.assertEqual(len(columns),3*(s-3)-6)
            direct,_ = minor.constant_minor(exterior.layout,supports)
            solved = block.border_solve(block.transpose(columns,len(exterior.layout.orbits)),columns,self.exe)
            ranks.append(solved['rank'])
            self.assertEqual(ranks[-1],len(direct))
            for v in solved['kernel']:
                self.assertEqual(block.orbit_image(exterior,exterior.slopes(v)),0)
        self.assertEqual(ranks[0],ranks[1])

    def test_minimum_support_against_every_subspace_in_three_dimensions(self):
        e = block.ExteriorColumns(9,[[2],[3],[4]])
        rng = Random(50201)
        for _ in range(32):
            slopes = [rng.randrange(1 << 6) << 2 for _ in e.marks]
            info = block.relation_support(e,slopes)
            # Directly project both factors of every wedge into E/W.
            def covers(W):
                masks = [v << 2 for v in W]
                images,lifts = block.quotient_images(9,masks)
                product = [0]*len(lifts)
                for u,v in zip(e.marks,slopes):
                    a = minor.evaluate(u,images)
                    b = minor.evaluate(v,images)
                    for j in block.bits(a):
                        product[j] ^= b
                    for j in block.bits(b):
                        product[j] ^= a
                return not any(product)
            for candidates,expected in ((range(1,8),len(info['rebased'])),((1,2,4),info['named_mask'].bit_count())):
                direct = next(n for n in range(4) if any(covers(W) for W in combinations(candidates,n)))
                self.assertEqual(expected,direct)

    def test_quaternary_rank_with_nonbinary_dependencies(self):
        self.assertEqual(block.gf4_rank([(1,2),(2,3)]),1)
        self.assertEqual(block.gf4_rank([(1,2),(2,1)]),2)

    def test_proper_odd_chart_solves_and_rejects_physical_targets(self):
        with TemporaryDirectory() as temp:
            exe = minor.build_native(temp)
            s = 11
            _,law = earlier.prior.first_field(s)
            chart = minor.MinorChart(s,[[2,3,5]],law,exe)
            direct = earlier.cubic.CubicChart(chart.profiles,s,law)
            self.assertEqual(chart.codimension,1)
            self.assertEqual(chart.rank,direct.rank)
            rng = Random(50301)
            flags = set()
            for _ in range(24):
                target = rng.sample(earlier.prior.monomials(s),8)
                fit = chart.solve(target)
                flags.add(fit is None)
                self.assertEqual(fit is None,direct.solve(target) is None)
                self.assertEqual(fit is None,bool(chart.syndrome(iter(target))))
                if fit is not None:
                    earlier.verify_coefficients(s,chart.profiles,target,fit,law)
            self.assertEqual(flags,{True,False})

    def test_word_field_border_against_direct_residue_elimination(self):
        with TemporaryDirectory() as temp:
            exe = minor.build_native(temp)
            for s in (11,22,82):
                parts,_ = minor.partition_edits(s,0)
                f = cyclic.rotation_factors(s)[1]
                for edits in ((),(2,3)):
                    supports = [tuple(set(parts[0])^set(edits)),*parts[1:]]
                    exterior = block.ExteriorColumns(s,supports)
                    actual = cyclic.ResidueSystem(exterior.layout,supports,f)
                    probe = block.factor_border_probe(exterior,f,exe,52001)
                    self.assertLessEqual(probe['rank_lower_bound'],len(actual.pivots))
                    if probe['full']:
                        self.assertEqual(actual.missing,0)
                    if edits and s in (11,82):
                        self.assertTrue(probe['full'])
