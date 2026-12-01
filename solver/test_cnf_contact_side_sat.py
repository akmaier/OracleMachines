from copy import deepcopy
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_contact_side_sat as rule
from experiments import measure_cnf_contact_side_sat as measure

Meter = measure.packed.Meter


def excluded_graph(size, edges):
    graph = [0]*size
    for a,b in edges:
        graph[a] |= 1 << b
        graph[b] |= 1 << a
    return graph


def path_degrees(graph, live):
    return all((graph[v] & live).bit_count()<=2 for v in rule.base.indices(live))


class ContactSideSatTests(TestCase):
    def test_reduction_equivalence_on_all_five_row_graphs(self):
        edges = list(combinations(range(5),2))
        live = 31
        for code in range(1 << len(edges)):
            graph = excluded_graph(5,[edge for i,edge in enumerate(edges) if code & (1 << i)])
            hubs = rule.crossing.branching(graph,live,Meter())
            if not hubs:
                continue
            scopes = rule.side_constraints(graph,live,hubs,Meter())
            models = []
            for left in range(32):
                if left & ~hubs:
                    continue
                right = hubs ^ left
                valid = path_degrees(graph,live ^ left) and path_degrees(graph,live ^ right)
                represented = scopes is not None and all(scope & left and scope & right for scope in scopes)
                self.assertEqual(represented,valid)
                if valid:
                    models.append((left,right))
                    a,b = rule.tighten_sides(graph,live,left,right,Meter())
                    self.assertEqual((a|b,a&b),(hubs,0))
                    self.assertTrue(path_degrees(graph,live ^ a) and path_degrees(graph,live ^ b))
                    self.assertLessEqual(min(a.bit_count(),b.bit_count()),min(left.bit_count(),right.bit_count()))
            found = None if scopes is None else rule.solve_sides(scopes,hubs,Meter())
            if models:
                self.assertIn(found,models)
            else:
                self.assertIsNone(found)

    def test_reduced_unsat_and_sparse_row_indices(self):
        # K7 cannot be split into two cliques of at most three vertices each.
        rows = [0,5,21,49,65,68,71]
        live = sum(1 << r for r in rows)
        graph = excluded_graph(72,combinations(rows,2))
        self.assertTrue(rule.seven_excluded_contacts(graph,live,Meter()))
        scopes = rule.side_constraints(graph,live,live,Meter())
        self.assertIsNone(rule.solve_sides(scopes,live,Meter()))
        smaller = live ^ (1 << rows[-1])
        self.assertFalse(rule.seven_excluded_contacts(graph,smaller,Meter()))
        scopes = rule.side_constraints(graph,smaller,smaller,Meter())
        left,right = rule.solve_sides(scopes,smaller,Meter())
        self.assertEqual((left.bit_count(),right.bit_count()),(3,3))

    def test_independent_replay_and_single_clause_repair(self):
        def source(variant):
            w,h,holes = measure.old.shape('loop',13,variant)
            raw = measure.rectangles.generated(w,h,holes,473)
            return [r+r[:1] for r in raw]+[[1000005,-1000005]]
        short,repair = source('short'),source('repair')
        mode,proof = rule.propose(short,Meter())
        self.assertEqual(mode,'side-sat-deficit')
        with patch.object(rule.base,'layout',side_effect=AssertionError), patch.object(rule,'solve_sides',side_effect=AssertionError):
            self.assertEqual(rule.check(short,proof,Meter()),'unsat')
            with self.assertRaises(ValueError):
                rule.check(repair,proof,Meter())
        self.assertEqual(rule.decide(repair,Meter())[1].verdict,'sat')

    def test_failed_side_search_can_leave_a_satisfiable_source(self):
        w,h,holes = measure.shape('three',9,'enough')
        source = measure.rectangles.generated(w,h,holes,317)
        meter = Meter()
        _,proof = rule.propose(source,meter,factor=False)
        self.assertEqual(rule.check(source,proof,Meter()),'sat')
        self.assertEqual(meter.counts['infeasible_side_instance'],1)

    def test_three_groups_replay_rejects_lost_exclusions(self):
        def source(variant):
            w,h,holes = measure.shape('three',13,variant)
            return measure.rectangles.generated(w,h,holes,921)
        short = source('short')
        mode,proof = rule.propose(short,Meter())
        self.assertEqual(mode,'component-side-deficit')
        (column,groups), = proof['components']
        self.assertEqual(sorted(map(len,groups)),[5,5,5])
        with patch.object(rule.base,'layout',side_effect=AssertionError), patch.object(rule,'component_pack',side_effect=AssertionError):
            self.assertEqual(rule.check_components(short,proof,Meter()),44)
            self.assertEqual(rule.check(short,proof,Meter()),'unsat')
            with self.assertRaises(ValueError):
                rule.check(source('repair'),proof,Meter())
            matrix = proof['matrix']
            pair = {-matrix[g[0]][column] for g in groups[:2]}
            missing = [row for row in short if set(row)!=pair]
            self.assertEqual(len(missing),len(short)-1)
            with self.assertRaisesRegex(ValueError,'different groups'):
                rule.check(missing,proof,Meter())
            overlap = deepcopy(proof)
            overlap['components'][0][1][1].append(groups[0][0])
            with self.assertRaises(ValueError):
                rule.check(short,overlap,Meter())

    def test_components_and_boolean_sides_in_distinct_columns(self):
        holes = [(0,a,b) for j,a,b in measure.old.shape('loop',9,'short')[2] if j==0]
        holes += [(1,18+a,18+b) for j,a,b in measure.shape('three',7,'short')[2] if j==0]
        holes += [(2,a,b) for a,b in combinations(range(39,42),2)]
        source = measure.rectangles.generated(30,42,holes,861)
        meter = Meter()
        mode,proof = rule.propose(source,meter)
        self.assertEqual(mode,'component-side-deficit')
        self.assertEqual((len(proof['components']),len(proof['crossings'])),(1,1))
        self.assertEqual(rule.check(source,proof,meter),'unsat')
        self.assertEqual(rule.check_components(source,proof,Meter()),41)
