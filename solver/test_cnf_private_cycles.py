from copy import deepcopy
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_private_cycles as rule
from experiments import measure_cnf_private_cycles as measure

Meter = measure.packed.Meter


def source_for(kind, n, variant):
    w, h, holes = measure.shape(kind, n, variant)
    return measure.rectangles.generated(w, h, holes, 20261201)


class PrivateCycleTests(TestCase):
    def test_exact_on_all_recognized_five_row_graphs(self):
        rows = [68, 0, 7, 63, 24]
        pairs = list(combinations(range(5), 2))
        accepted = 0
        for mask in range(1 << len(pairs)):
            excluded = [(rows[u],rows[v]) for i,(u,v) in enumerate(pairs) if mask & (1 << i)]
            graph = [0]*69
            for u, v in excluded:
                graph[u] |= 1 << v
                graph[v] |= 1 << u
            result = rule.local_packing(rows, graph, Meter())
            if result is None:
                continue
            accepted += 1
            packing, cliques, cycles = result
            choices = [set(subset) for n in range(6) for subset in combinations(rows,n)]
            feasible = [s for s in choices if all(a not in s or b not in s for a,b in excluded)]
            self.assertIn(set(packing), feasible)
            optimum = max(map(len, feasible))
            self.assertEqual(optimum, len(packing))
            self.assertEqual(optimum, len(cliques)+sum(len(c)//2 for c in cycles))
            self.assertEqual(sorted(x for c in [*cliques,*cycles] for x in c),sorted(rows))
            for clique in cliques:
                self.assertTrue(all(graph[a] & (1 << b) for a,b in combinations(clique,2)))
            for ring in cycles:
                self.assertEqual(len(ring)%2, 1)
                self.assertTrue(all(graph[a] & (1 << b) for a,b in zip(ring, ring[1:]+ring[:1])))
        # 376 bipartite graphs, 20 triangles with two free or paired vertices, and 12 pentagons.
        self.assertEqual(accepted, 408)

    def test_signed_cold_proof_and_single_edge_repair(self):
        for kind,n in [('single',7), ('mixed',5), ('two',5)]:
            with self.subTest(kind=kind):
                short = source_for(kind,n,'short')
                repaired = source_for(kind,n,'repair')
                diff = {tuple(sorted(c)) for c in short} - {tuple(sorted(c)) for c in repaired}
                self.assertEqual(len(diff), 1)
                mode, proof = rule.propose(short,Meter())
                self.assertEqual(mode, 'private-cycle-deficit')
                self.assertEqual(proof['format'],rule.FORMAT)
                decorated = [raw+raw[:1] for raw in short]+[[1000001,-1000001]]
                with patch.object(rule,'layout',side_effect=AssertionError), patch.object(rule,'local_packing',side_effect=AssertionError):
                    self.assertEqual(rule.check(decorated,proof,Meter()),'unsat')
                    with self.assertRaisesRegex(ValueError, 'Missing source'):
                        rule.check(repaired,proof,Meter())
                    with self.assertRaisesRegex(ValueError, 'Missing source'):
                        rule.check([r for r in short if set(r)!=set(proof['demands'][0])],proof,Meter())
                self.assertEqual(rule.decide(repaired,Meter())[1].verdict,'sat')

    def test_ring_bags_require_internal_and_both_neighbor_exclusions(self):
        source = source_for('two',5,'short')
        _, proof = rule.propose(source,Meter())
        ring = next(r for r in proof['cycles'] if len(r[0]) > 1)
        for a,b in [(ring[0][0],ring[0][1]), (ring[-1][0],ring[0][0]), (ring[0][0],ring[1][0])]:
            reduced = [clause for clause in source if set(clause) != {-a,-b}]
            self.assertEqual(len(reduced), len(source)-1)
            with self.assertRaisesRegex(ValueError,'Missing source'):
                rule.check(reduced,proof,Meter())

    def test_malformed_and_non_strict_proofs(self):
        source = source_for('single',5,'short')
        _, proof = rule.propose(source,Meter())
        for edit in (lambda p:p['cycles'][0].pop(), lambda p:p['cycles'][0][2].clear(),
                     lambda p:p['cycles'][0][2].append(True),
                     lambda p:p['cycles'][0].__setitem__(1,p['cycles'][0][0]),
                     lambda p:p['demands'].append(p['demands'][0]),
                     lambda p:p['demands'].pop()):
            broken = deepcopy(proof)
            edit(broken)
            with self.assertRaises(ValueError):
                rule.check(source,broken,Meter())

    def test_bridge_requires_fallback(self):
        meter = Meter()
        mode, ans = rule.decide(source_for('bridge',5,'short'),meter)
        self.assertEqual(ans.verdict,'unsat')
        self.assertNotEqual(mode,'private-cycle-deficit')
        self.assertGreater(meter.counts['unsupported_private_component'],0)
