from dataclasses import replace
from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_exclusion_slots as rule
from experiments import measure_cnf_exclusion_slots as measure

Meter = rule.packed.Meter


class ExclusionSlotTests(TestCase):
    def test_signed_binding_at_byte_word_and_row_boundaries(self):
        for h in (5, 16, 64, 65, 66):
            rng = Random(h)
            matrix = [[(-1 if rng.randrange(2) else 1)*(1+r*3+j) for j in range(3)] for r in range(h)]
            binary = [[-a, -b] for col in zip(*matrix) for a,b in combinations(col, 2) if rng.random() < 0.94]
            binary += [binary[0][::-1], binary[-1], [-matrix[0][1],-matrix[0][2]],
                       [-matrix[-1][0],-matrix[0][2]], [10001,-10001], [10123,10124,-10123]]
            raw = [list(reversed(c)) for c in matrix] + [matrix[0]+matrix[0][:1]] + binary
            rng.shuffle(raw)
            self.assertEqual(rule.relations(raw, matrix, Meter()), rule.linked.relations(raw, matrix, Meter()))

    def test_malformed_sources_and_certificates_match_original_rejection(self):
        matrix = [[1,-2,3],[4,5,6],[7,8,9],[10,11,12]]
        for raw in (matrix[:-1], matrix+[[0,0]], matrix+[[-1,-1]], matrix+[[True,False]],
                    matrix+[[100,-2]], matrix+[[1,4,11]], matrix+[[1,1,1]], matrix+[[-1,'2']]):
            for bind in (rule.relations, rule.linked.relations):
                with self.assertRaises(ValueError):
                    bind(raw, matrix, Meter())
        for bad in ([matrix[0]]*4, [[True,-2,3], *matrix[1:]], [matrix[0][:2], *matrix[1:]]):
            with self.assertRaises(ValueError):
                rule.relations(matrix, bad, Meter())

    def test_unequal_palettes_against_exhaustive_assignments(self):
        rng = Random(20261202)
        sizes = [2,3,2,1,3,2]
        domains = {v:range(k+1) for v,k in enumerate(sizes)}
        for _ in range(24):
            bad = {(i,j):{(x,y) for x in range(sizes[i]) for y in range(sizes[j]) if rng.randrange(3)==0}
                   for i,j in combinations(domains,2)}
            def allowed(values):
                return all((values[i],values[j]) not in edges for (i,j),edges in bad.items())
            expected = min(sum(d==k for d,k in zip(values,sizes))
                           for values in product(*domains.values()) if allowed(values))
            minimum, digits = rule.partial.optimum(domains, bad, Meter())
            self.assertEqual(expected, minimum)
            self.assertTrue(allowed(digits))
            self.assertEqual(sum(digits[v]==k for v,k in enumerate(sizes)), minimum)

    def test_competing_edits_and_cold_certificate_reuse(self):
        rec = dict(family='staggered', topology='ring', height=66, seed=26122060, order='column-major', edit='short')
        row,proof = measure.trial(measure.control_source(rec), 'unsat', rule.packed.Limits())
        self.assertEqual((row['verdict'],proof['format']), ('unsat',rule.FORMAT))
        with patch.object(rule, 'propose', side_effect=AssertionError):
            for edit,expected,minimum in (('short','unsat',4),('neutral','unsat',4),('repair','sat',3)):
                raw = measure.control_source(dict(rec,edit=edit))
                stats = {}
                verdict,placement = rule.classify(raw, proof, Meter(), stats=stats)
                self.assertEqual((verdict,stats['minimum'],stats['slack']), (expected,minimum,3))
                if placement is not None:
                    model = {v if placement[r]==j else -v for r,line in enumerate(proof['matrix']) for j,v in enumerate(line)}
                    self.assertTrue(all(any(v in model for v in clause) for clause in raw))

    def test_large_shuffled_ring_resolves_competing_majority_cores(self):
        rec = dict(family='ring', owners=10, height=66, seed=26121860, order='shuffled', repair=False)
        raw = measure.parent.control_source(rec)
        row,proof = measure.trial(raw,'unsat',rule.packed.Limits())
        self.assertEqual((row['verdict'], row['mode']), ('unsat','exclusion-slots'))
        self.assertEqual(rule.check(raw,proof,Meter()),'unsat')

    def test_ambiguous_sample_can_still_use_the_partial_palette_checker(self):
        rec = dict(family='two-four', topology='blocks', height=70, seed=26123100, order='shuffled', edit='short')
        raw = measure.control_source(rec)
        limits = replace(rule.packed.Limits(), work=4_000_000, storage=400_000)
        with patch.object(rule.linked, 'anchor_coordinates', wraps=rule.linked.anchor_coordinates) as anchor:
            row, proof = measure.trial(raw, 'unsat', limits)
        anchor.assert_called_once()
        self.assertEqual((row['verdict'],proof['format']), ('unsat',rule.FORMAT))
