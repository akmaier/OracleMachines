from copy import deepcopy
from functools import lru_cache
from itertools import combinations
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_contact_neighborhoods as rule
from experiments import measure_cnf_contact_neighborhoods as measure
from solver.test_cnf_contact_side_sat import excluded_graph

Meter = measure.packed.Meter


def optimum(graph,live):
    @lru_cache(None)
    def recurse(mask):
        if not mask:
            return 0
        bit = mask & -mask
        rest = mask ^ bit
        return max(recurse(rest),1+recurse(rest & ~graph[bit.bit_length()-1]))
    return recurse(live)


class ContactNeighborhoodTests(TestCase):
    def test_domain_unions_cover_all_placements_on_five_vertices(self):
        edges = list(combinations(range(5),2))
        for code in range(1 << len(edges)):
            graph = excluded_graph(5,[e for i,e in enumerate(edges) if code & (1 << i)])
            domains = rule.pair_domains(graph,31,31,Meter())
            self.assertIsNotNone(domains)
            bags = rule.consolidate(graph,0,domains,Meter())
            for mask in range(32):
                if all(not (graph[v] & mask) for v in rule.base.indices(mask)):
                    self.assertTrue(any(not mask & ~bag for bag in bags))
            for bag in bags:
                self.assertTrue(all((graph[v] & bag).bit_count()<=2 for v in rule.base.indices(bag)))

    def test_discovered_bounds_match_exact_occupancy_with_noncontacts(self):
        rng = Random(2026120118)
        checked = 0
        for _ in range(400):
            n = rng.randrange(7,12)
            live = (1 << n)-1
            density = rng.random()
            graph = excluded_graph(n,[e for e in combinations(range(n),2) if rng.random()<density])
            hubs = rule.crossing.branching(graph,live,Meter())
            if not hubs:
                continue
            result = rule.pack_column(graph,live,hubs,Meter(),True,True)
            if result is None:
                continue
            placement,parts = result
            capacity = optimum(graph,live)
            self.assertTrue(all(not graph[v] & placement for v in rule.base.indices(placement)))
            self.assertEqual(placement.bit_count(),capacity)
            self.assertEqual(rule.factor_bound(graph,live,parts,Meter()),capacity)
            checked += 1
        self.assertGreater(checked,200)

    def test_every_pair_can_be_covered_while_a_triangle_is_missing(self):
        a,b = [0,14,65],[1,41,73]
        graph = excluded_graph(74,[(x,y) for x in a for y in b])
        live = sum(1 << v for v in a+b)
        self.assertEqual(rule.cover_bound(graph,live,[a,b],Meter()),3)
        with self.assertRaisesRegex(ValueError,'common-partner'):
            rule.cover_bound(graph,live,[list(pair) for pair in combinations(a,2)]+[b],Meter())
        with self.assertRaisesRegex(ValueError,'permitted pair'):
            rule.cover_bound(graph,live,[[a[0]],a[1:],b],Meter())
        with self.assertRaisesRegex(ValueError,'single contact'):
            rule.cover_bound(graph,live,[a,b[:2]],Meter())

    def test_archived_linked_shortage_and_source_edit(self):
        def source(variant):
            w,h,holes = measure.old.shape('linked',13,variant)
            return [r+r[:1] for r in measure.rectangles.generated(w,h,holes,327)]+[[990001,-990001]]
        short,repair = source('short'),source('repair')
        mode,proof = rule.propose(short,Meter())
        self.assertEqual(mode,'contact-neighborhood-deficit')
        self.assertEqual(len(proof['covers'][0][1][0][1]),6)
        with patch.object(rule,'pair_domains',side_effect=AssertionError), patch.object(rule.base,'layout',side_effect=AssertionError):
            self.assertEqual(rule.check_bound(short,proof,Meter()),44)
            self.assertEqual(rule.check(short,proof,Meter()),'unsat')
            with self.assertRaises(ValueError):
                rule.check(repair,proof,Meter())
            omitted = deepcopy(proof)
            omitted['covers'][0][1][0][1].pop()
            with self.assertRaises(ValueError):
                rule.check(short,omitted,Meter())
        self.assertEqual(rule.decide(repair,Meter())[1].verdict,'sat')

    def test_joined_common_partners_need_a_second_round(self):
        w,h,holes,expected = measure.shape('joined',13,'short')
        source = measure.rectangles.generated(w,h,holes,479)
        row,proof = measure.trial(source,expected)
        self.assertEqual(row['verdict'],'unsat')
        self.assertGreater(row['deferred'],0)
        self.assertEqual(row['rounds'],2)
        self.assertEqual(rule.check_bound(source,proof,Meter()),44)

    def test_disjoint_exclusion_factors_and_a_connecting_edge(self):
        w,h,holes,expected = measure.shape('cliques',9,'short')
        source = measure.rectangles.generated(w,h,holes,381)
        row,proof = measure.trial(source,expected)
        self.assertEqual(row['verdict'],'unsat')
        self.assertEqual(row['extra_factors'],3)
        (column,parts), = proof['covers']
        self.assertEqual(rule.check_bound(source,proof,Meter()),h-1)
        incomplete = deepcopy(proof)
        incomplete['covers'][0][1].pop()
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            rule.check(source,incomplete,Meter())
        x,y = [proof['matrix'][rows[0]][column] for rows,_ in parts[:2]]
        with self.assertRaisesRegex(ValueError,'between submitted factors'):
            rule.check(source+[[-x,-y]],proof,Meter())

    def test_connector_states_on_the_supplied_chain(self):
        for variant in ('short','edit'):
            w,h,holes,expected = measure.shape('chain',11,variant)
            source = measure.rectangles.generated(w,h,holes,785)
            matrix = measure.old.control_matrix(h,w,785)
            result = measure.supplied_chain(source,matrix)
            self.assertEqual(result['connector_states'][1:],[[2,3]]*3)
            self.assertEqual(result['distinct_modules'],1+int(variant=='edit'))
            self.assertEqual(result['coupled'],10+int(variant=='edit'))
            self.assertEqual(w+result['coupled']+3,h-int(expected=='unsat'))
