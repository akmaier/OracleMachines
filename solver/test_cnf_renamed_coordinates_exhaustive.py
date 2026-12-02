"""Small signed CNFs with all subsets of eight interacting binary exclusions."""
from itertools import combinations, product
from unittest import TestCase

from experiments import cnf_renamed_coordinates as rule
from experiments import measure_cnf_renamed_coordinates as measure


class ExhaustiveTransportTests(TestCase):
    def test_signed_optional_exclusions_in_both_source_orders(self):
        matrix = [[1,-2,3],[-4,5,6],[7,8,-9],[-10,11,12]]
        bank = rule.prior.CoordinateBank()
        bank.proofs.append(dict(format=rule.rule.FORMAT,matrix=matrix))
        for row in matrix:
            bank.rows[rule.prior.row_key(row,rule.packed.Meter())] = [0]
        removable = [[-col[a],-col[b]] for col in zip(*matrix) for a,b in ((0,1),(1,2))]
        fixed = [[-col[a],-col[b]] for col in zip(*matrix) for a,b in combinations(range(4),2)
                 if (a,b) not in ((0,1),(1,2))]
        removable.extend([[-matrix[0][0],-matrix[1][1]],[-matrix[1][1],-matrix[2][2]]])
        # Each possible one-cell-per-demand assignment records which optional clauses it violates.
        forbidden = []
        for columns in product(range(3),repeat=4):
            selected = {-row[j] for row,j in zip(matrix,columns)}
            if any(set(clause)<=selected for clause in fixed):
                continue
            forbidden.append(sum(1<<i for i,clause in enumerate(removable) if set(clause)<=selected))
        outcomes,binders = set(),set()
        for mask in range(1<<len(removable)):
            expected = 'sat' if any(not bits & mask for bits in forbidden) else 'unsat'
            outcomes.add(expected)
            binary = fixed+[clause for i,clause in enumerate(removable) if mask & (1<<i)]
            for profile in ('single','one-per-row','polarity'):
                changes = measure.rename_map(matrix,profile,19)
                grouped = matrix+binary
                scattered = [v for i in range(4) for v in (binary[i],matrix[i])]+binary[4:]
                for raw in (grouped,scattered):
                    target = measure.renamed(raw,changes)
                    stats = {}
                    hit,_ = rule.probe(bank,target,rule.packed.Limits(),stats=stats)
                    self.assertIsNotNone(hit)
                    binders.add(stats['binding'])
                    self.assertEqual(hit.verdict,expected)
                    if hit.placement is not None:
                        measure.parent.verify_model(target,hit.proof['matrix'],hit.placement)
        self.assertEqual(outcomes,{'sat','unsat'})
        self.assertEqual(binders,{'full','indexed'})
