from itertools import product
import unittest

from experiments import audit_cnf_branch_subsumption as audit


class BranchSubsumptionTests(unittest.TestCase):
    def test_all_branch_subsets_and_nested_witnesses(self):
        rows = [(), (1,), (1,2), (1,2,3), (-1,2)]
        for masks in product((0,5,9,15), repeat=len(rows)):
            bank = {row:m for row,m in zip(rows,masks) if m}
            reduced, _ = audit.reduce_bank(bank)
            audit.verify_reduction(bank, reduced)
            for i in range(4):
                active = {c for c,m in bank.items() if m & (1 << i)}
                minimal = {c for c in active if not any(set(k) < set(c) for k in active)}
                self.assertEqual(minimal, {c for c,m in reduced.items() if m & (1 << i)})

    def test_wrong_membership_missing_witness_or_nonminimal_output(self):
        source = {(1,):1, (1,2):3}
        good = {(1,):1, (1,2):2}
        self.assertEqual(audit.read_bank(audit.encode_bank(good)),good)
        for bad in (source, {(1,):3}, {(1,):1}, {(1,2):3}):
            with self.assertRaises(ValueError):
                audit.verify_reduction(source,bad)
