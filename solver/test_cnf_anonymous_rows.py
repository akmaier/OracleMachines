from itertools import combinations
from random import Random
from unittest import TestCase

from experiments import cnf_anonymous_rows as rule
from experiments import measure_cnf_anonymous_rows as bench


class AnonymousRowTests(TestCase):
    def setUp(self):
        self.matrix = [[(-1 if (r+j)%3 == 0 else 1)*(1 + 6*r + j) for j in range(6)] for r in range(7)]
        self.source = self.matrix + [[-a, -b] for col in zip(*self.matrix) for a, b in combinations(col, 2)]
        self.bank = rule.prior.prior.CoordinateBank()
        self.bank.proofs.append(dict(format=rule.prior.rule.FORMAT, matrix=self.matrix))
        for row in self.matrix:
            self.bank.rows[rule.prior.prior.row_key(row, rule.packed.Meter())] = [0]

    def test_owner_forced_even_when_nameless_demand_is_first(self):
        for owner in (0, 3, 6):
            omitted = {-self.matrix[0][0], -self.matrix[1][0]}
            for expected in ('unsat', 'sat'):
                source = [c for c in self.source if expected == 'unsat' or set(c) != omitted]
                raw, changes = bench.recode(source, self.matrix, [owner], Random(49 + owner))
                fresh = {abs(v) for v in changes.values()}
                # Put the anonymous demand first and finish with a binary record.
                raw.sort(key=lambda c: 0 if all(abs(v) in fresh for v in c) else (1 if len(c) > 2 else 2))
                hit, _ = rule.probe(self.bank, raw, rule.packed.Limits())
                self.assertEqual(hit.verdict, expected)
                self.assertEqual(hit.proof, rule.prior.decode(self.bank.proofs, hit.patch))
                self.assertEqual(hit.proof['matrix'], bench.old.renamed(self.matrix, changes))
                if hit.placement is not None:
                    bench.old.parent.verify_model(raw, hit.proof['matrix'], hit.placement)

    def test_swap_uses_literal_signs_and_preserves_every_multiplicity(self):
        source = self.source + [self.source[-1]]
        owners, swap = bench.row_pair(source, self.matrix, Random(5), symmetric=True)
        self.assertEqual(bench.clause_multiset(source), bench.clause_multiset(bench.old.renamed(source, swap)))
        raw, changes = bench.recode(source, self.matrix, owners, Random(15))
        alternate = {v: bench.signed_image(swap[v], changes) for v in changes}
        self.assertTrue(all(changes[v] != alternate[v] for v in changes))
        self.assertEqual(bench.clause_multiset(raw), bench.clause_multiset(bench.old.renamed(source, alternate)))
        hit, _ = rule.probe(self.bank, raw, rule.packed.Limits())
        matches = [bench.correspondence(self.matrix, hit.proof['matrix'], m, 2) for m in (changes, alternate)]
        self.assertEqual(sorted(matches), [0, 12])
        # Adding a second copy of just one affected demand breaks this symmetry.
        asymmetric = source + [self.matrix[owners[0]]]
        self.assertNotEqual(bench.clause_multiset(asymmetric), bench.clause_multiset(bench.old.renamed(asymmetric, swap)))

    def test_validation_rejects_mixed_partial_duplicate_and_unanchored_rows(self):
        fresh = [[1000 + 6*r + j for j in range(6)] for r in range(7)]
        rows = [r.copy() for r in self.matrix]
        rows[1] = fresh[1].copy()
        self.assertEqual(rule._align(self.matrix, rows, rule.packed.Meter())[1], [1])
        for bad in (False, 0, 1 << 64, fresh[1][0], -fresh[1][0], self.matrix[6][5], -self.matrix[1][5]):
            modified = [r.copy() for r in rows]
            modified[1][2] = bad
            self.assertIsNone(rule._align(self.matrix, modified, rule.packed.Meter()))
        for bad_row in (rows[0], rows[0][:-1] + [fresh[1][2]], rows[0][:-1] + [rows[0][0]]):
            self.assertIsNone(rule._align(self.matrix, [*rows[:2], bad_row, *rows[3:]], rule.packed.Meter()))
        self.assertIsNone(rule._align(self.matrix, fresh, rule.packed.Meter()))
        rows[2] = fresh[2].copy()
        rows[2][4] = -rows[1][2]
        self.assertIsNone(rule._align(self.matrix, rows, rule.packed.Meter()))

    def test_malformed_exclusions_and_budget_leave_bank_intact(self):
        raw, _ = bench.recode(self.source, self.matrix, [2], Random(47))
        before = repr(vars(self.bank))
        for bad in ([True, -1], [0, 0], [1000000, -4000000], None):
            self.assertIsNone(rule.probe(self.bank, raw + [bad], rule.packed.Limits())[0])
        for cap in (rule.packed.Limits(work=120), rule.packed.Limits(storage=650)):
            with self.assertRaises(rule.packed.LimitReached):
                rule.probe(self.bank, raw, cap)
        self.assertEqual(repr(vars(self.bank)), before)

    def test_reference_witness_distinguishes_counts_even_when_both_clauses_exist(self):
        owners = [1, 4]
        swap = bench.row_swap(*(self.matrix[r] for r in owners))
        for duplicate in (self.matrix[1], [-self.matrix[1][0], -self.matrix[0][0]]):
            original = self.source + [duplicate]
            raw, changes = bench.recode(original, self.matrix, owners, Random(15))
            opposite = {v: bench.signed_image(swap[v], changes) for v in changes}
            for i, proposal in enumerate((changes, opposite)):
                matrix = bench.old.renamed(self.matrix, proposal)
                chosen, witness = bench.resolve_reference_rows(bench.clause_multiset(original), raw, self.matrix, matrix)
                self.assertEqual(chosen, changes)
                self.assertEqual(witness['orientation'], i)
                self.assertEqual(set(witness['target_counts']), {1, 2})
            matrix = bench.old.renamed(self.matrix, changes)
            self.assertEqual(bench.resolve_reference_rows(bench.clause_multiset(self.source), raw,
                                                         self.matrix, matrix), (None, None))
