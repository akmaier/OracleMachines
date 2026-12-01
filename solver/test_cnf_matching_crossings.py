from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_matching_crossings as rule
from experiments import measure_cnf_matching_crossings as measure

Meter = measure.packed.Meter


class MatchingCrossingTests(TestCase):
    def test_every_three_by_three_permission_pattern(self):
        cross = list(product(range(3),range(3,6)))
        for code in range(1 << len(cross)):
            allowed = {e for i,e in enumerate(cross) if code & (1 << i)}
            square = any(all(e in allowed for e in product(ls,rs))
                         for ls in combinations(range(3),2) for rs in combinations(range(3,6),2))
            boxes = {(ls,rs) for ls in range(1,8) for rs in range(1,8)
                     if all((a,b+3) in allowed for a in rule.base.indices(ls) for b in rule.base.indices(rs))}
            expected = {(ls,rs << 3) for ls,rs in boxes
                        if not any((ls,rs)!=(x,y) and not ls & ~x and not rs & ~y for x,y in boxes)}
            graph = [0]*6
            for a,b in set(cross)-allowed:
                graph[a] |= 1 << b
                graph[b] |= 1 << a
            self.assertEqual(set(rule.maximal_bicliques(graph,7,56,Meter())),expected)
            # Alternate the internal paths and singleton choices across patterns.
            internal = [(0,1),(1,2),(3,4),(4,5)]
            for internal_code in (0,5,10,15):
                edges = (set(cross)-allowed) | {e for i,e in enumerate(internal) if internal_code & (1 << i)}
                graph = [0]*6
                for a,b in edges:
                    graph[a] |= 1 << b
                    graph[b] |= 1 << a
                options = rule.star_options(graph,7,56,Meter())
                self.assertEqual(options is None,square)
                optimum = max(mask.bit_count() for mask in range(64)
                              if all(not (mask & (1 << a) and mask & (1 << b)) for a,b in edges))
                self.assertEqual(rule.mixed_bound(graph,63,7,56,Meter()),optimum)
                if square:
                    boxes = list(rule.maximal_bicliques(graph,7,56,Meter()))
                    self.assertEqual(len(boxes),len(set(boxes)))
                    for mask in range(64):
                        if mask & 7 and mask & 56 and all(not (mask & (1 << a) and mask & (1 << b)) for a,b in edges):
                            self.assertTrue(any(not mask & ~(ls|rs) for ls,rs in boxes))
                    continue
                pairs,centers = options
                # Every feasible mixed placement is covered by a forced pair or center.
                for mask in range(64):
                    if not (mask & 7 and mask & 56) or any(mask & (1 << a) and mask & (1 << b) for a,b in edges):
                        continue
                    self.assertTrue(any(mask == (1 << a) | (1 << b) for a,b in pairs)
                                    or any(mask & side == 1 << center for center,side in centers))

    def test_signed_matching_and_stale_deficit_on_repairs(self):
        for kind in ('matching','perfect','fan','square'):
            def source(variant):
                w,h,holes = measure.shape(kind,13,variant)
                raw = measure.rectangles.generated(w,h,holes,1717)
                return [r+r[:1] for r in raw]+[[1000003,-1000003]]
            short = source('short')
            meter = Meter()
            mode,proof = rule.propose(short,meter)
            self.assertEqual(mode,'matching-crossing-deficit')
            if kind=='perfect':
                self.assertEqual(meter.counts['mixed_isolated_pair'],6)
                self.assertLess(meter.counts['mixed_distinct_residual'],8)
            repaired = source('repair')
            with patch.object(rule.base,'layout',side_effect=AssertionError), patch.object(rule,'discover_matching',side_effect=AssertionError):
                self.assertEqual(rule.check_bound(short,proof,Meter()),31)
                with self.assertRaises(ValueError):
                    rule.check(repaired,proof,Meter())
            repaired_meter = Meter()
            self.assertEqual(rule.decide(repaired,repaired_meter)[1].verdict,'sat')
            if kind=='square':
                self.assertEqual(repaired_meter.counts['mixed_biclique'],1)

    def test_pivot_recovers_perfect_matching_with_sparse_row_names(self):
        rng = Random(473443)
        n = 11
        for perm in (list(range(2*n)),rng.sample(range(84),2*n)):
            graph = [0]*(max(perm)+1)
            def add(i,j):
                a,b = perm[i],perm[j]
                graph[a] |= 1 << b
                graph[b] |= 1 << a
            for start in (0,n):
                for i in range(n):
                    add(start+i,start+(i+1)%n)
            for a,b in product(range(6),repeat=2):
                if a!=b:
                    add(a,n+b)
            live = sum(1 << v for v in perm)
            meter = Meter()
            pack,left,right = rule.discover_matching(graph,live,rule.previous.branching(graph,live,meter),meter)
            self.assertEqual({left,right},{sum(1 << perm[start+i] for i in range(6)) for start in (0,n)})
            self.assertEqual(pack.bit_count(),8)
            self.assertTrue(all(not graph[a] & (1 << b) for a,b in combinations(rule.base.indices(pack),2)))
            self.assertEqual(meter.counts['trial_contact_pivot'],1)


    def test_crown_has_exponentially_many_maximal_bicliques(self):
        for size in range(3,10):
            left = (1 << size)-1
            right = left << size
            graph = [1 << (size+i) for i in range(size)]+[1 << i for i in range(size)]
            boxes = list(rule.maximal_bicliques(graph,left,right,Meter()))
            self.assertEqual(len(boxes),(1 << size)-2)
            self.assertTrue(all(b == ((left ^ a) << size) for a,b in boxes))
            self.assertEqual(rule.mixed_bound(graph,left|right,left,right,Meter()),size)
