from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_cycle_attachments as rule
from experiments import measure_cnf_cycle_attachments as measure

Meter = measure.packed.Meter


def source_for(kind, n, variant, seed=20261201):
    width,height,holes = measure.shape(kind,n,variant)
    return measure.rectangles.generated(width,height,holes,seed)


class AttachmentTests(TestCase):
    def test_detachment_and_hub_avoidance_on_all_five_vertex_graphs(self):
        rows = [0,4,63,68,71]
        pairs = list(combinations(range(5),2))
        detached = 0
        for code in range(1 << len(pairs)):
            graph = [0]*72
            edges = [(rows[a],rows[b]) for i,(a,b) in enumerate(pairs) if code & (1 << i)]
            for a,b in edges:
                graph[a] |= 1 << b
                graph[b] |= 1 << a
            (relaxed,), rings = rule.detach([graph],[rows],Meter())
            if not rings:
                continue
            detached += 1
            hubs = {ring[0] for _,ring in rings}
            self.assertTrue(all(any(graph[u] != relaxed[u] for u in ring) for _,ring in rings))
            best = best_avoiding = 0
            for n in range(1,6):
                for subset in combinations(rows,n):
                    feasible = all(not (graph[u] & (1 << v)) for u,v in combinations(subset,2))
                    if feasible:
                        best = n
                    if hubs.isdisjoint(subset) and all(not (relaxed[u] & (1 << v)) for u,v in combinations(subset,2)):
                        self.assertTrue(feasible)
                        best_avoiding = n
            self.assertEqual(best, best_avoiding)
            self.assertEqual(max(len(s) for n in range(6) for s in combinations(rows,n)
                                 if all(not (relaxed[u] & (1 << v)) for u,v in combinations(s,2))),best)
        self.assertGreater(detached,0)

    def test_several_cuts_one_rotation_per_occupied_hub(self):
        total_rotations = 0
        for seed in range(7):
            for kind in ('chain','fan'):
                meter = Meter()
                source = source_for(kind,5,'enough',seed)
                decorated = [r+r[:1] for r in source]+[[1000005,-1000005]]
                mode,answer = rule.decide(decorated,meter)
                self.assertEqual((mode,answer.verdict),('attached-cycle-model','sat'))
                self.assertEqual(meter.counts['detached_cycle'],2 if kind=='chain' else 1)
                self.assertEqual(meter.counts['relaxed_exclusion'],2)
                total_rotations += meter.counts['rotated_cycle']
        self.assertGreater(total_rotations,0)

    def test_forced_endpoints_and_stale_refutations(self):
        for kind in ('paths','chain','fan'):
            short = source_for(kind,5,'short')
            repaired = source_for(kind,5,'repair')
            mode,proof = rule.propose(short,Meter())
            with patch.object(rule,'detach',side_effect=AssertionError):
                self.assertEqual(rule.check(short,proof,Meter()),'unsat')
                with self.assertRaises(ValueError):
                    rule.check(repaired,proof,Meter())
            self.assertEqual(mode,'private-column-deficit' if kind=='paths' else 'attached-cycle-deficit')
            self.assertEqual(rule.decide(repaired,Meter())[1].verdict,'sat')

    def test_two_distinct_contacts_and_overlapping_sharing_supports(self):
        for variant in ('enough','short','repair'):
            meter = Meter()
            mode,answer = rule.decide(source_for('double',5,variant),meter)
            self.assertEqual(answer.verdict,'unsat' if variant=='short' else 'sat')
            self.assertEqual(meter.counts['detached_cycle'],0)
        graph = [[0]*5,[0]*5]
        unchanged,rings = rule.detach(graph,[[0,1,2,3],[2,4]],Meter())
        self.assertIs(unchanged,graph)
        self.assertFalse(rings)
