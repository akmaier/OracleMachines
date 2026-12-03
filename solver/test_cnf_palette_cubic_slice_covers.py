"""Regress incomplete slice certificates, false optima and donor routing on hidden mixtures."""
import json
from unittest import TestCase

from experiments import measure_cnf_palette_cubic_slice_covers as study


class CubicSliceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proofs = json.loads((study.DIRECTORY/'cuts.json').read_bytes())

    def test_seven_bit_gap_needs_another_cut(self):
        proof = self.proofs['f6']
        law = study.find.law_for(proof['terms'])
        actual,report = study.cover.compile_cover(law,proof,study.meter())
        self.assertEqual((actual.distance,actual.count,report['classes']),(36,1024,16384))
        self.assertEqual(study.first_cut(law,56)['unresolved_twists'],256)
        short = dict(proof,cuts=[row for row in proof['cuts'] if len(row)==5])
        with self.assertRaisesRegex(ValueError,'8 local twists'):
            study.cover.compile_cover(law,short,study.meter())
        with self.assertRaisesRegex(ValueError,'8 uncertified twists'):
            study.audit.audit_cover(short)

    def test_reject_bad_slice_or_attainment(self):
        proof = self.proofs['one triple']
        law = study.find.law_for(proof['terms'])
        for malformed in (dict(proof,cuts=[[1,1]]),dict(proof,cuts=[[1,8]]),dict(proof,bias=8)):
            with self.assertRaises(ValueError):
                study.cover.compile_cover(law,malformed,study.meter())
        with self.assertRaises(ValueError):
            study.audit.audit_cover(dict(proof,attaining_quadratic=[0]))
        other = self.proofs['f5']
        with self.assertRaisesRegex(ValueError,'nonzero cubic'):
            study.cover.compile_cover(study.find.law_for(other['terms']),dict(other,cuts=[[1,2,4]]),study.meter())

    def test_mixed_pair_checks_named_lifts(self):
        catalog = {}
        for name in ('f6','f9'):
            proof = self.proofs[name]
            catalog[name],_ = study.cover.compile_cover(study.find.law_for(proof['terms']),proof,study.meter())
        case = study.mixed_product(['f6','f9'],14,'linear',92705,catalog,table=True)
        self.assertEqual((case['distance'],case['nearest_count']),(6624,131072))
        self.assertCountEqual(case['recovered'],catalog.keys())
        self.assertEqual(case['cube_checked_per_lift'],16384)
        self.assertEqual(case['sampled_lifts'],6)

    def test_complementary_cuts_cover_all_attaining_twists(self):
        law = study.find.law_for(study.find.FAMILIES['f6'])
        obstruction = study.fixed_cut_obstruction(law,56)
        first,second = (set(row['tight_codes']) for row in obstruction['complementary_cuts'])
        self.assertEqual((len(first),len(second),first & second),(4,4,set()))
        self.assertEqual(first | second,set(obstruction['attaining_twists']))

    def test_eight_bit_extensions_reproduce_the_covering_radius(self):
        rows = study.eight_bit_floor()
        self.assertEqual({name:row['alternate_slice_check'] for name,row in rows.items()},
                         {'f6':80,'f7':80,'f9':80,'f11':88,'56 seeds':88})

    def test_orbit_lower_bounds_fill_the_space(self):
        catalog = {name:study.find.law_for(terms) for name,terms in study.find.FAMILIES.items()}
        census = study.audit.seven_bit_census(catalog)
        self.assertEqual(census['named_parts'],1<<35)
        self.assertEqual(census['essential_rank_seven']['f6']['named_parts'],238109760)
