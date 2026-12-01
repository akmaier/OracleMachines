from copy import deepcopy
from itertools import combinations
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_bridge_messages as rule
from experiments import measure_cnf_bridge_messages as measure
from solver.test_cnf_contact_neighborhoods import optimum
from solver.test_cnf_contact_side_sat import excluded_graph

Meter = measure.packed.Meter


def connected_count(graph,live):
    count = 0
    while live:
        todo = [next(rule.base.indices(live))]
        live ^= 1 << todo[0]
        for v in todo:
            new = graph[v] & live
            todo.extend(rule.base.indices(new))
            live ^= new
        count += 1
    return count


class BridgeMessageTests(TestCase):
    def test_bridges_and_articulations_on_all_five_row_graphs(self):
        edges = list(combinations(range(5),2))
        for code in range(1 << len(edges)):
            present = [e for i,e in enumerate(edges) if code & (1 << i)]
            graph = excluded_graph(5,present)
            forest,pivot = rule.bridge_blocks(graph,31,Meter(),True)
            count = connected_count(graph,31)
            expected = set()
            for a,b in present:
                reduced = list(graph)
                reduced[a] ^= 1 << b
                reduced[b] ^= 1 << a
                if connected_count(reduced,31)>count:
                    expected.add((a,b))
            actual = {tuple(sorted((p,q))) for _,parent,p,q in (forest or []) if parent>=0}
            self.assertEqual(actual,expected)
            if forest:
                self.assertEqual(sum(mask.bit_count() for mask,_,_,_ in forest),5)
                for i,(mask,parent,p,q) in enumerate(forest):
                    if parent>=0:
                        self.assertGreater(parent,i)
                        self.assertTrue(mask & (1 << p) and forest[parent][0] & (1 << q))
            else:
                cuts = {v for v in range(5) if connected_count(graph,31 ^ (1 << v))>count}
                if cuts:
                    self.assertIn(pivot,cuts)
                else:
                    self.assertIsNone(pivot)

    def test_iterative_bridge_walk_on_a_long_path(self):
        graph = excluded_graph(1100,[(i,i+1) for i in range(1099)])
        forest,pivot = rule.bridge_blocks(graph,(1 << 1100)-1,Meter())
        self.assertIsNone(pivot)
        self.assertEqual(len(forest),1100)

    def test_tree_traceback_and_cold_bound_against_exact_packing(self):
        rng = Random(2026120119)
        checked = 0
        for _ in range(300):
            n = rng.randrange(5,15)
            graph = excluded_graph(n,[e for e in combinations(range(n),2) if rng.random()<0.20])
            live = (1 << n)-1
            forest,_ = rule.bridge_blocks(graph,live,Meter())
            if not forest:
                continue
            templates = []
            result = rule.pack_tree(graph,forest,{},templates,Meter(),True)
            if result is None:
                continue
            seats,parts = result
            expected = optimum(graph,live)
            self.assertEqual(seats.bit_count(),expected)
            self.assertTrue(all(not graph[v] & seats for v in rule.base.indices(seats)))
            self.assertEqual(rule.forest_bound(graph,live,parts,templates,{},Meter()),expected)
            checked += 1
        self.assertGreater(checked,200)

    def test_equal_degrees_do_not_authorize_proof_transfer(self):
        cycle = excluded_graph(6,[(0,1),(1,2),(2,3),(3,4),(4,5),(5,0)])
        triangles = excluded_graph(6,[*combinations(range(3),2),*combinations(range(3,6),2)])
        templates = [[[0,2,4],['paths',[]]]]
        ref,cache = [0,list(range(6))],{}
        self.assertEqual(rule.read_query(cycle,63,ref,templates,cache,Meter()),3)
        with self.assertRaisesRegex(ValueError,'different signed exclusions'):
            rule.read_query(triangles,63,ref,templates,cache,Meter())

    def test_archived_shortage_repair_and_template_tampering(self):
        def source(variant):
            w,h,holes,_ = measure.old.shape('chain',11,variant)
            raw = measure.rectangles.generated(w,h,holes,381)
            return [r+r[:1] if i%17==0 else r for i,r in enumerate(raw)]+[[9000001,-9000001]]
        short,repair = source('short'),source('edit')
        meter = Meter()
        mode,proof = rule.propose(short,meter)
        self.assertEqual(mode,'bridge-message-deficit')
        self.assertEqual(meter.counts['found_exclusion_bridge'],3)
        self.assertGreater(meter.counts['reused_bridge_template'],0)
        with patch.object(rule,'bridge_blocks',side_effect=AssertionError), patch.object(rule,'local_proof',side_effect=AssertionError):
            self.assertEqual(rule.check_bound(short,proof,Meter()),49)
            self.assertEqual(rule.check(short,proof,Meter()),'unsat')
            with self.assertRaises(ValueError):
                rule.check(repair,proof,Meter())
            lost = deepcopy(proof)
            lost['columns'][0][2][0].pop()
            with self.assertRaisesRegex(ValueError,'Incomplete bridge partition'):
                rule.check(short,lost,Meter())
            wrong = deepcopy(proof)
            wrong['templates'][0][0].clear()
            with self.assertRaises(ValueError):
                rule.check(short,wrong,Meter())
        self.assertEqual(rule.decide(repair,Meter())[1].verdict,'sat')

    def test_cyclic_connectors_require_both_branches(self):
        w,h,holes,expected = measure.shape('ring',2,'short')
        source = measure.rectangles.generated(w,h,holes,192)
        row,proof = measure.trial(source,expected)
        self.assertEqual(row['verdict'],'unsat')
        self.assertEqual(row['conditioned'],1)
        self.assertEqual(rule.check_bound(source,proof,Meter()),h-1)
        proof['columns'][0][2].pop()
        with self.assertRaisesRegex(ValueError,'Missing conditional bridge branch'):
            rule.check(source,proof,Meter())

    def test_supplied_port_exposes_two_distinct_interfaces(self):
        w,h,holes,_ = measure.shape('two-port-ring',2,'short')
        source = measure.rectangles.generated(w,h,holes,192)
        hint = measure.price_supplied_port(source,measure.old.old.control_matrix(h,w,192))
        self.assertEqual(hint['bounds'],[10,10])
        self.assertGreater(hint['hits'],0)
        self.assertEqual(w+max(hint['bounds'])+3,h-1)

    def test_equal_fundamental_cycle_signatures_find_a_two_edge_cut(self):
        left,right = [0,2,4,66,74],[1,3,5,67,75]
        edges = [*combinations(left,2),*combinations(right,2),(0,1),(2,3)]
        live = sum(1 << v for v in left+right)
        graph = excluded_graph(76,edges)
        self.assertEqual(rule.bridge_blocks(graph,live,Meter(),True),(None,None))
        forest,pivot = rule.bridge_blocks(graph,live,Meter(),True,True)
        self.assertIsNone(forest)
        self.assertIn(pivot,(0,1,2,3))
        self.assertEqual(connected_count(graph,live ^ (1 << pivot)),1)
        # A third disjoint joining edge removes this two-edge cut.
        graph = excluded_graph(76,edges+[(4,5)])
        self.assertEqual(rule.bridge_blocks(graph,live,Meter(),True,True),(None,None))

    def test_recovered_port_on_two_port_ring(self):
        w,h,holes,e = measure.shape('two-port-ring',2,'short')
        source = measure.rectangles.generated(w,h,holes,192)
        row,proof = measure.trial(source,e)
        self.assertEqual((row['two_edge'],row['conditioned'],row['verdict']),(1,1,'unsat'))
        self.assertEqual(rule.check_bound(source,proof,Meter()),49)
        self.assertEqual(measure.trial(source,e,two_edge=False)[0]['verdict'],'open')

    def test_two_edge_candidates_against_removing_pairs(self):
        rng = Random(2026120119)
        with_cut = without_cut = 0
        for sample in range(120):
            n = rng.randrange(6,10)
            live = (1 << n)-1
            # A spanning cycle rules out bridges and articulation vertices.
            edges = {(a,b) for a,b in combinations(range(n),2) if b==a+1 or (a,b)==(0,n-1)}
            if sample%4==0:
                # Both arcs branch internally and meet at just two cycle edges.
                edges.update([(0,2),(n//2,n//2+2)])
            else:
                edges.update(e for e in combinations(range(n),2) if rng.random()<0.2)
            graph = excluded_graph(n,edges)
            branching = sum(1 << v for v in range(n) if graph[v].bit_count()>2)
            endpoints = set()
            for first,second in combinations(edges,2):
                reduced = list(graph)
                for a,b in (first,second):
                    reduced[a] ^= 1 << b
                    reduced[b] ^= 1 << a
                reached = 1
                todo = [0]
                for v in todo:
                    new = reduced[v] & ~reached
                    reached |= new
                    todo.extend(rule.base.indices(new))
                if reached & branching and ~reached & branching:
                    endpoints.update(first+second)
            forest,pivot = rule.bridge_blocks(graph,live,Meter(),two_edge=True)
            self.assertIsNone(forest)
            if endpoints:
                self.assertIn(pivot,endpoints)
                with_cut += 1
            else:
                self.assertIsNone(pivot)
                without_cut += 1
        self.assertGreater(min(with_cut,without_cut),10)
