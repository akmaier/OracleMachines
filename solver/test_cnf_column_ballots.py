from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_column_ballots as rule
from experiments import measure_cnf_column_ballots as measure

Meter = rule.packed.Meter


class ColumnBallotTests(TestCase):
    def test_cross_links_revise_provisional_labels_under_the_original_cap(self):
        revisions = 0
        for rec in measure.parent.recipes():
            if rec['height'] != 64:
                continue
            with self.subTest(case=rec):
                source = measure.parent.control_source(rec)
                expected = 'sat' if rec['repair'] else 'unsat'
                row, proof = measure.trial(source, expected, rule.packed.Limits())
                self.assertEqual((row['mode'], row['verdict']), ('column-ballots', expected))
                w, h, *_ = measure.parent.geometry(rec)
                actual = measure.parent.parent.positions.control_matrix(h, w, rec['seed'])
                self.assertEqual(measure.columns(proof['matrix']), measure.columns(actual))
                self.assertGreater(row['samples']['collisions'], 0)
                revisions += row['samples']['revisions']
        self.assertGreater(revisions, 0)

    def test_grouped_blocks_find_the_next_boundary_after_missing_exclusions(self):
        rec = dict(family='ring', owners=10, height=66, seed=26121860, order='column-major', repair=False)
        short = measure.control_source(rec)
        repair = measure.control_source(dict(rec, repair=True))
        row, proof = measure.trial(short, 'unsat', rule.packed.Limits())
        self.assertEqual(row['verdict'], 'unsat')
        self.assertEqual(row['samples']['clauses'], 0)
        self.assertGreater(row['samples']['grouped_pairs'], 0)
        with patch.object(rule, 'recover', side_effect=AssertionError):
            for source, expected in ((short, 'unsat'), (repair, 'sat')):
                self.assertEqual(rule.check(source, proof, Meter()), expected)
        with self.assertRaises(ValueError):
            rule.check(short + [[1]], proof, Meter())

    def test_row_completion_can_reverse_a_false_join_and_decline_a_tie_without_evidence(self):
        literals = [4, -7, 9]
        proposal = rule.complete_rows(literals, [0, 1, 2], [1, 1, 5], {0:{1:6}, 1:{0:7}}, 3, Meter())
        self.assertEqual(proposal['matrix'], [[-7, 4, 9]])
        self.assertIsNone(rule.complete_rows(literals, [-1, -1, 2], [0, 0, 5], {}, 3, Meter()))

    def test_declined_proposals_and_budget_stops(self):
        with patch.object(rule, 'dimensions', return_value=[(4, 3)]), patch.object(rule, 'recover', return_value=None):
            source = [[1, 2, 3], [-1], [-2], [-3]]
            self.assertEqual(rule.decide(source, Meter())[1].verdict, 'unsat')
        before = dict(family='ring', owners=10, height=64, seed=2026122821, repair=False)
        source = measure.parent.control_source(before)
        for limits in (replace(rule.packed.Limits(), work=1000), replace(rule.packed.Limits(), storage=1000)):
            row, proof = measure.trial(source, 'unsat', limits)
            self.assertEqual(row['verdict'], 'open')
            self.assertIsNone(proof)
