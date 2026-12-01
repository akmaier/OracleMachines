from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_private_columns as rule
from experiments import measure_cnf_private_columns as measure
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid

Meter = measure.packed.Meter


def setup_control(k, kind, deficit):
    width, height, holes = measure.shape(k,kind,deficit)
    matrix, raw = encoded_grid(height,width,784072)
    return matrix, delete_edges(raw,matrix,holes)


class PrivateColumnTests(TestCase):
    def test_every_five_row_exclusion_graph(self):
        rows = [65,4,0,71,29]
        edges = list(combinations(range(5),2))
        accepted = 0
        for mask in range(1 << len(edges)):
            forbidden = {p for i,p in enumerate(edges) if mask & (1 << i)}
            allowed = {tuple(sorted((rows[a],rows[b]))) for a,b in edges if (a,b) not in forbidden}
            colorable = any(all(((color >> a) ^ (color >> b)) & 1 for a,b in forbidden) for color in range(32))
            result = rule.private_optimum(rows,allowed,Meter())
            self.assertEqual(result is not None,colorable)
            if result is None:
                continue
            accepted += 1
            best = max(len(group) for size in range(6) for group in combinations(rows,size)
                       if all(tuple(sorted(p)) in allowed for p in combinations(group,2)))
            for packing, partition in [result,rule.private_optimum(rows,allowed,Meter(),fast_pairs=False)]:
                self.assertEqual(len(packing),best)
                self.assertEqual(len(partition),best)
                self.assertEqual(sorted(i for group in partition for i in group),sorted(rows))
                self.assertTrue(all(tuple(sorted(p)) in allowed for p in combinations(packing,2)))
                self.assertTrue(all(tuple(sorted(p)) not in allowed for c in partition for p in combinations(c,2)))
        self.assertEqual(accepted,376)

    def test_two_exclusions_sharing_a_row(self):
        rows = [0,1,2,3]
        allowed = [(0,3),(1,2),(1,3),(2,3)]
        meter = Meter()
        packing, bound = rule.private_optimum(rows,allowed,meter)
        self.assertEqual(set(packing),{1,2,3})
        self.assertEqual(len(bound),3)
        self.assertEqual(meter.counts['private_disjoint_pairs'],0)
        self.assertGreater(meter.counts['private_augmentation'],0)

    def test_one_clause_repair_invalidates_cold_capacity_proof(self):
        matrix, source = setup_control(11,'pairs',True)
        _, repaired = setup_control(11,'repair',True)
        clauses = lambda raw: {tuple(sorted(c)) for c in raw}
        self.assertEqual(len(clauses(source)-clauses(repaired)),1)
        self.assertFalse(clauses(repaired)-clauses(source))
        mode, proof = rule.propose(source,Meter())
        self.assertEqual(mode,'private-column-deficit')
        self.assertEqual(len(proof['demands']),len(proof['groups'])+1)
        with patch.object(rule,'private_optimum',side_effect=AssertionError), patch.object(rule.matching,'augment',side_effect=AssertionError):
            decorated = [r+r[:1] for r in source]+[[1000002,-1000002]]
            self.assertEqual(rule.check(decorated,proof,Meter()),'unsat')
            with self.assertRaisesRegex(ValueError,'Missing source demand or exclusion'):
                rule.check(repaired,proof,Meter())
            with self.assertRaises(ValueError):
                rule.check([r for r in source if set(r)!=set(matrix[0])],proof,Meter())
        repaired.append([-1000002,1000002])
        mode, answer = rule.decide(repaired,Meter())
        self.assertEqual((mode,answer.verdict),('private-column-model','sat'))
        self.assertIn(1000002,answer.evidence['names'])

    def test_isolated_rows_and_nonbipartite_fallback(self):
        for kind in ('pairs','fork','even','odd'):
            for deficit in (False,True):
                with self.subTest(kind=kind,deficit=deficit):
                    matrix,source = setup_control(4,kind,deficit)
                    mode,answer = rule.decide(source,Meter())
                    self.assertEqual(answer.verdict,'unsat' if deficit else 'sat')
                    self.assertEqual(mode.startswith('private-column'),kind!='odd')
                    self.assertEqual(measure.reference_capacity(matrix,source),len(matrix)-int(deficit))
