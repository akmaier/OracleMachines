from copy import deepcopy
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_crossing_contacts as rule
from experiments import measure_cnf_crossing_contacts as measure

Meter = measure.packed.Meter


class CrossingTests(TestCase):
    def test_all_six_vertex_graphs_recognized_packings_match_brute_force(self):
        edges = list(combinations(range(6),2))
        accepted = 0
        # Include every labeled graph. Reuse subset feasibility between
        # graphs by precomputing the internal edge bitset of each subset.
        internal = [sum(1 << i for i,(a,b) in enumerate(edges)
                        if subset & (1 << a) and subset & (1 << b)) for subset in range(64)]
        for code in range(1 << len(edges)):
            graph = [0]*6
            for i,(a,b) in enumerate(edges):
                if code & (1 << i):
                    graph[a] |= 1 << b
                    graph[b] |= 1 << a
            meter = Meter()
            found = rule.discover_crossing(graph,63,rule.branching(graph,63,meter),meter)
            if found is None:
                continue
            pack,left,right = found
            self.assertFalse(code & internal[pack])
            alpha = max(mask.bit_count() for mask,used in enumerate(internal) if not used & code)
            self.assertEqual(pack.bit_count(),alpha)
            # Check the value computed by the independent verifier component by component.
            bounds = [rule.path_bound(graph,63 ^ side,Meter()) for side in (left,right)]
            for a in rule.base.indices(left):
                for b in rule.base.indices(right & ~graph[a]):
                    bounds.append(2+rule.path_bound(graph,63 & ~(left|right|graph[a]|graph[b]),Meter()))
            self.assertEqual(max(bounds),alpha)
            accepted += 1
        self.assertGreater(accepted,100)

    def test_signed_shortage_repair_and_cold_replay(self):
        def source(variant):
            w,h,holes = measure.old.shape('four-four',15,variant)
            raw = measure.rectangles.generated(w,h,holes,22341)
            return [r+r[:1] for r in raw]+[[1000005,-1000005]]
        short, repaired = source('short'),source('repair')
        mode,proof = rule.propose(short,Meter())
        self.assertEqual(mode,'crossing-contact-deficit')
        self.assertEqual(len(proof['crossings']),1)
        with patch.object(rule.base,'layout',side_effect=AssertionError), patch.object(rule,'discover_crossing',side_effect=AssertionError):
            self.assertEqual(rule.check_bound(short,proof,Meter()),35)
            with self.assertRaises(ValueError):
                rule.check(repaired,proof,Meter())
            for descriptor in [[0,[True],[1]],[0,[2],[2]],[10000,[0],[1]]]:
                bad = dict(proof,crossings=[descriptor])
                with self.assertRaises(ValueError):
                    rule.check(short,bad,Meter())
            bad = deepcopy(proof)
            bad['matrix'][1][0] = bad['matrix'][0][0]
            with self.assertRaises(ValueError):
                rule.check(short,bad,Meter())
            stripped = [c for c in short if set(c)!=set(proof['matrix'][0])]
            with self.assertRaises(ValueError):
                rule.check(stripped,proof,Meter())
        meter = Meter()
        mode,result = rule.decide(repaired,meter)
        self.assertEqual((mode,result.verdict,meter.counts['crossing_alternative']),('crossing-contact-model','sat',3))

    def test_two_missing_pairs_force_checker_to_reconsider(self):
        def source(variant):
            w,h,holes = measure.shape('two-pairs',13,variant)
            return measure.rectangles.generated(w,h,holes,9211)
        short,repaired = source('short'),source('repair')
        mode,proof = rule.propose(short,Meter())
        self.assertEqual(mode,'crossing-contact-deficit')
        self.assertEqual(rule.check(short,proof,Meter()),'unsat')
        with self.assertRaisesRegex(ValueError,'Multiple permitted cross pairs'):
            rule.check(repaired,proof,Meter())

    def test_two_private_crossings_compose(self):
        n = 9
        height = 4*n+3
        holes = []
        for j in range(2):
            start = 2*j*n
            rings = [list(range(start+i*n,start+(i+1)*n)) for i in range(2)]
            blocked = {tuple(sorted((v,ring[(i+1)%n]))) for ring in rings for i,v in enumerate(ring)}
            blocked.update((a,b) for a in rings[0][:4] for b in rings[1][:4])
            holes.extend((j,a,b) for a,b in combinations(rings[0]+rings[1],2) if (a,b) not in blocked)
        holes.extend((2,a,b) for a,b in combinations(range(height-3,height),2))
        # Two seven-row packs and one three-row pack save fourteen columns.
        for short in (0,1):
            raw = measure.rectangles.generated(height-14-short,height,holes,1726)
            meter = Meter()
            mode,answer = rule.decide(raw,meter)
            self.assertEqual(answer.verdict,'unsat' if short else 'sat')
            self.assertEqual(meter.counts['crossing_alternative'],4)
            if short:
                self.assertEqual(mode,'crossing-contact-deficit')
                self.assertEqual(rule.check_bound(raw,answer.evidence,Meter()),height-1)
