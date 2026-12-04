"""Regression tests for the physical lift of a cached implicit border inverse."""
from random import Random
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_palette_block_relations as block
from experiments import cnf_palette_cyclic_minor as minor
from experiments import cnf_palette_cyclic_profiles as cyclic
from experiments import cnf_palette_subfield_witness as witness
from experiments import measure_cnf_palette_wide_witness as measure
from experiments import verify_cnf_palette_wide_witness as verify


class SubfieldWitnessTests(TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.binary = block.build_native(temp.name)
        cls.field = minor.build_native(temp.name)

    def test_native_inverse_covers_small_and_word_fields(self):
        for s,f in ((82,cyclic.rotation_factors(82)[1]),(785,31)):
            # Use a small square minor with nontrivial triangular routing.
            # The two rotation factors exercise different native scalar sizes.
            rows = [[(i,0),((i+1)%9,1),((i+3)%9,2)] for i in range(9)]
            rows[0] = [(0,2)]
            exterior = SimpleNamespace(layout=SimpleNamespace(s=s),products=range(9))
            with patch.object(block,'residue_rows',return_value=rows):
                border = block.FactorBorder(exterior,f,self.field,52001)
            cert = border.certify()
            self.assertTrue(cert['full'])
            self.assertGreater(border.n,1)
            rng = Random(s)
            for _ in range(3):
                expected = [rng.randrange(border.size) for _ in rows]
                rhs = [border._dot(i,expected) for i in range(len(rows))]
                self.assertEqual(border.solve(rhs),expected)
            data = witness.pack(border.recurrence,border.degree)
            border.restore(data,cert['recurrence_sha256'])
            self.assertEqual(border.solve(rhs),expected)
            with self.assertRaises(ValueError):
                border.restore(data[:-1]+bytes([data[-1]^1]),cert['recurrence_sha256'])
            self.assertEqual(border.solve([0]*9),[0]*9)
            with self.assertRaises(ValueError):
                border.solve([border.size]*9)

    def test_small_width_trace_identity_and_all_physical_inputs(self):
        s = 11
        for period in (1,11):
            chart,targets = measure.setup(s,period)
            rhs = [chart.coordinates(t)[1] for t in targets]
            words = [[0]*len(chart.exterior.products) for _ in targets]
            for f in cyclic.rotation_factors(period):
                if f==3:
                    answers = [u for u,_ in witness.binary_component(chart.exterior,rhs,self.binary)]
                else:
                    border = block.FactorBorder(chart.exterior,f,self.field,52001)
                    self.assertTrue(border.certify()['full'])
                    answers = witness.factor_solutions(border,rhs)
                for w,a in zip(words,answers,strict=True):
                    witness.add_component(w,a,f,period)
            fits = chart.solve_many(targets,self.binary,self.field,52001)
            self.assertEqual(fits,[chart.finish(t,w) for t,w in zip(targets,words)])
            field = verify.normal_chart(s,period)
            for target,w in zip(targets,words):
                checked = verify.check_fit(s,period,chart,target,w,field,range(1<<s))
                self.assertEqual(set(checked['physical_label_bits']),{0,1})

    def test_private_anchors_allow_shared_orbits_and_reject_corruption(self):
        templates = witness.OrbitTemplates(5,[{'a':2,'c':3},{'b':4,'c':5}])
        for a in range(32):
            for b in range(32):
                target = templates.target([a,b])
                self.assertEqual(templates.recognize(target),[a,b])
                target['c'] = target.get('c',0)^1
                self.assertIsNone(templates.recognize(target))
                w, = templates.compose([a,b],[[3],[5]])
                self.assertEqual(w,templates.target([a,b]).get('c',0))
        with self.assertRaises(ValueError):
            witness.OrbitTemplates(5,[{'a':3}],require_private=True)
        with self.assertRaises(ValueError):
            witness.OrbitTemplates(5,[{'a':1},{'a':2}],require_private=True)

    def test_invalid_orbit_and_period(self):
        chart,_ = measure.setup(11,11)
        _,mul,_ = verify.normal_chart(11,1)
        convert = witness.normal_coordinates(1,1,mul)
        with self.assertRaises(ValueError):
            convert({(1,2):2})
        for t in ({(0,1):1},{(9,10):1},{(1,2):2048}):
            with self.assertRaises(ValueError):
                chart.coordinates(t)
        with self.assertRaises(ValueError):
            witness.SubfieldChart(chart.exterior,5)
