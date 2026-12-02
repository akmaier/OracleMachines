from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import cnf_variable_vacancies as rule
from experiments import measure_cnf_renamed_coordinates as previous


class VariableVacanciesTests(TestCase):
    def setUp(self):
        self.matrix = [[(-1 if (r+j)%3 == 0 else 1)*(1+6*r+j) for j in range(6)] for r in range(7)]
        self.bank = rule.prior.prior.CoordinateBank()
        self.bank.proofs.append(dict(format=rule.prior.rule.FORMAT, matrix=self.matrix))
        for row in self.matrix:
            self.bank.rows[rule.prior.prior.row_key(row, rule.packed.Meter())] = [0]
        self.changes = {abs(v): -1000-abs(v) for i, row in enumerate(self.matrix) for v in row[:i%6]}
        self.demands = previous.renamed(self.matrix, self.changes)
        self.binary = [[-a, -b] for col in zip(*self.demands) for a, b in combinations(col, 2)]

    def test_infers_different_counts_including_zero_and_one(self):
        raw = self.demands + self.binary
        Random(85).shuffle(raw)
        for revisit in (True, False):
            stats = {}
            hit, _ = rule.probe(self.bank, raw, rule.packed.Limits(), stats=stats, revisit=revisit)
            self.assertEqual(hit.verdict, 'unsat')
            self.assertEqual(rule.prior.decode(self.bank.proofs, hit.patch), hit.proof)
            self.assertEqual(hit.proof['matrix'], self.demands)
            self.assertEqual(sum(stats['assigned_by'].values()), len(self.changes))

    def test_invalid_fresh_names_survivors_and_exclusions(self):
        for bad in (0, False, self.demands[2][1], -self.demands[2][1], -self.matrix[2][0],
                    self.demands[1][0], -self.demands[1][0], self.matrix[6][0]):
            rows = [r.copy() for r in self.demands]
            rows[2][0] = bad
            self.assertIsNone(rule._align(self.matrix, rows, rule.packed.Meter()))
        for clause in ([True, -1], [1, '1'], [-self.demands[1][0]]*2, [0,0], [999999, 987654]):
            raw = self.demands + self.binary + [clause]
            self.assertIsNone(rule.probe(self.bank, raw, rule.packed.Limits())[0])

    def test_dense_triangular_bytes_match_both_orientations_and_sparse_holes(self):
        for height, width in ((7,6), (19,17), (70,8)):
            rng = Random(height)
            matrix = [[1+r*width+j for j in range(width)] for r in range(height)]
            clauses = []
            for j in range(width):
                for r, s in combinations(range(height), 2):
                    if rng.randrange(5):
                        pair = [-matrix[r][j], -matrix[s][j]]
                        rng.shuffle(pair)
                        clauses.append(pair)
            clauses += clauses[:11] + [clause[::-1] for clause in clauses[:13]]
            clauses += [[-matrix[0][0], -matrix[1][1]], [-matrix[0][0], -matrix[0][2]], [99999,-99999]]
            raw = clauses + matrix
            rng.shuffle(raw)
            for reverse in (True, False):
                stream = reversed(raw) if reverse else iter(raw)
                offsets = [i for i, c in enumerate(stream) if len(c) != 2]
                args = raw, reverse, offsets, matrix
                self.assertEqual(rule._relations(*args, rule.packed.Meter()),
                                 rule.prior.runs.relations(*args, rule.packed.Meter()))

    def test_checked_sat_witness_with_optional_last_pair_and_reversed_exclusions(self):
        omitted = {-self.demands[0][0], -self.demands[1][0]}
        raw = self.demands + [c[::-1] for c in self.binary if set(c) != omitted]
        Random(9003).shuffle(raw)
        hit, _ = rule.probe(self.bank, raw, rule.packed.Limits(), last_pair=True)
        self.assertEqual(hit.verdict, 'sat')
        previous.parent.verify_model(raw, hit.proof['matrix'], hit.placement)
        self.assertEqual(rule.prior.rule.classify(raw, hit.proof, rule.packed.Meter())[0], 'sat')

    def test_budget_rejection_and_missing_donor(self):
        raw = self.demands + self.binary
        before = repr(vars(self.bank))
        for limits in (rule.packed.Limits(work=100), rule.packed.Limits(storage=650)):
            with self.assertRaises(rule.packed.LimitReached):
                rule.probe(self.bank, raw, limits)
        self.assertEqual(repr(vars(self.bank)), before)
        unknown = {abs(v): 100000+abs(v) for row in self.demands for v in row}
        self.assertIsNone(rule.probe(self.bank, previous.renamed(raw, unknown), rule.packed.Limits())[0])
        bad = [row.copy() for row in self.demands]
        bad[1][0] = 1 << 64
        self.assertIsNone(rule._align(self.matrix, bad, rule.packed.Meter()))
