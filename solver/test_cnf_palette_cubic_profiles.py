"""Regression cases for reusable cubic maps, immutable mark counts and physical certificates."""
from itertools import combinations
from math import comb
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_palette_cubic_profiles as lib
from experiments import measure_cnf_palette_cubic_profiles as panel


class CubicProfileTests(TestCase):
    def test_lower_bound_is_attained_and_retry_exclusions_are_real(self):
        for s,minimum,offset in ((4,0,1),(8,1,1),(11,1,2),(16,2,1),(22,3,4)):
            with self.subTest(s=s):
                result = panel.census(s)
                self.assertEqual((result['marks'],result['candidates'][-1]['offset']),(minimum,offset))
                for trial in result['candidates'][:-1]:
                    self.assertEqual(trial['codimension'],1)
                    self.assertEqual(trial['excluded_monomial'].bit_count(),3)

    def test_analytic_pure_ranks_match_independent_numeric_systems(self):
        for s in range(4,11):
            _,mul = panel.first_field(s)
            bases = lib.frobenius_basis(s,mul)
            for n in range(s//2):
                for ds in combinations(range(2,s//2+1),n):
                    maps = [bases[d] for d in ds]
                    orbits = lib.orbit_partition(s,iter(ds))
                    codim = sum(p for _,_,p,hit in orbits if not hit)
                    direct = lib.PowerChart.recognize(maps,s,mul)
                    fit = panel.compact_cubic([],maps,s,mul)
                    self.assertEqual(direct.codimension,codim)
                    self.assertEqual(fit['rank'],direct.rank)
                    if codim:
                        chart = lib.CubicChart(maps,s,mul)
                        m = chart.excluded_monomial()
                        self.assertIsNone(direct.solve([m]))
                        self.assertIsNotNone(direct.solve([m,m]))
            self.assertEqual(len(lib.pure_powers(s)),panel.exhaustive_pure_minimum(s))

    def test_scalar_marks_never_add_a_cubic_dimension(self):
        s = 9
        _,mul = panel.first_field(s)
        axes = [1 << i for i in range(s)]
        maps = [[mul(c,x) for x in axes] for c in (0,1,3,7)]
        chart = lib.prepare_chart(maps,s,mul)
        self.assertIsInstance(chart,lib.PowerChart)
        self.assertEqual(chart.codimension,comb(s,3)-s*(s-3))
        # A scalar identity, a repeated factor and its inverse rotation have all been routed.
        maps.extend([lib.frobenius_basis(s,mul)[d] for d in (2,2,s-2)])
        chart = lib.prepare_chart(maps,s,mul)
        self.assertEqual(chart.rank,panel.compact_cubic([],maps,s,mul)['rank'])
        self.assertIsNone(chart.solve([lib.CubicChart(maps,s,mul).excluded_monomial()]))

    def test_direct_and_mixed_witnesses_survive_unknown_chart_recoding(self):
        for s in (6,9,13):
            result = panel.hidden_trial(s)
            self.assertNotEqual(result['physical_unit'],1)
            self.assertEqual(result['rank'],result['mixed_rank'])

    def test_zero_rank_defect_and_universal_fallback(self):
        s = 11
        _,mul = panel.first_field(s)
        rng = Random(97811)
        target = [m for m in panel.monomials(s) if rng.randrange(2)]
        with patch.object(lib,'reciprocal_profiles',return_value=[[0]*s]):
            chart,method = lib.universal_chart(s,mul)
        self.assertEqual(method,('frobenius',0))
        self.assertIsInstance(chart,lib.PowerChart)
        self.assertEqual(chart.codimension,0)
        fit = chart.solve(target)
        panel.verify(s,chart.profiles,target,fit,range(1 << s),mul)
        with self.assertRaises(ValueError):
            chart.solve([15])

    def test_syndrome_composes_at_fixed_width_under_two_depths(self):
        self.assertEqual([(r['depth'],r['recognition_bits']) for r in panel.joins()],[(7,1),(126,1)])
