from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_singleton_partner_tree as rule
from experiments import measure_cnf_singleton_partner_tree as measure
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid

Meter = measure.packed.Meter


def setup_source(shape, seed):
    width, height, holes = shape
    matrix, raw = encoded_grid(height,width,seed)
    return matrix, raw, delete_edges(raw,matrix,holes)


class SingletonPartnerTests(TestCase):
    def test_graph_search_against_raw_assignments_for_all_five_row_subgraphs(self):
        matrix, raw = encoded_grid(5,3,111747)
        edges = list(combinations(range(5),2))
        verdicts = set()
        for color in (lambda a,b: (a+b)%3, lambda a,b: (a*b)%3):
            cols = [color(a,b) for a,b in edges]
            viable = []
            for assignment in product(range(3),repeat=5):
                required = 0
                for i,(a,b) in enumerate(edges):
                    if assignment[a] == assignment[b]:
                        if assignment[a] != cols[i]:
                            break
                        required |= 1 << i
                else:
                    viable.append(required)
            for mask in range(1 << len(edges)):
                holes = [(cols[i],a,b) for i,(a,b) in enumerate(edges) if mask & (1 << i)]
                source = delete_edges(raw,matrix,holes)
                columns = [[(a,b) for j,a,b in holes if j==col] for col in range(3)]
                meter = Meter()
                graph = rule.forced.sharing_graph(columns,5,meter)
                if graph is None:
                    with self.assertRaisesRegex(ValueError,'triple occupancy'):
                        rule.check(source,dict(format=rule.FORMAT,matrix=matrix,pools=[]),Meter())
                    continue
                want = 'sat' if any(r & mask == r for r in viable) else 'unsat'
                _, proof = rule.solve_partners(matrix,*graph,source,meter)
                self.assertEqual(rule.check(source,proof,meter),want)
                verdicts.add(want)
                if mask % 47 == 0:
                    for reuse,learn in product((False,True),repeat=2):
                        _, proof = rule.solve_partners(matrix,*graph,source,Meter(),reuse,learn,False)
                        self.assertEqual(rule.check(source,proof,Meter()),want)
        self.assertEqual(verdicts,{'sat','unsat'})

    def test_joint_repair_requires_both_chords_and_shared_endpoint_only_once(self):
        for kind,used in [('joint-repair',[(1,6),(3,9)]),('shared-repair',[(1,7)])]:
            w,h,holes = measure.joint_shape(4,5,kind)
            matrix,raw,source = setup_source((w,h,holes),123456)
            mode,answer = rule.decide(source,Meter())
            self.assertEqual((mode,answer.verdict),('singleton-partner-model','sat'))
            values = dict(zip(answer.evidence['names'],answer.evidence['values']))
            def selected(row):
                return [j for j,v in enumerate(matrix[8+row]) if values[abs(v)] == (v>0)]
            for a,b in used:
                self.assertEqual(selected(a),selected(b))
                without = [(j,x,y) for j,x,y in holes if (x,y) != (8+a,8+b)]
                self.assertFalse(measure.old.old.old.reference_feasible(delete_edges(raw,matrix,without),matrix))
            if kind == 'shared-repair':
                self.assertNotEqual(selected(1),selected(5))

    def test_source_checked_shortages_and_stale_proofs(self):
        matrix,raw,source = setup_source(measure.joint_shape(4,5,'joint'),46675)
        mode,answer = rule.decide(source,Meter(),parity=False)
        self.assertEqual(mode,'singleton-partner-shortage')
        proof = answer.evidence
        with patch.object(rule,'solve_partners',side_effect=AssertionError), patch.object(rule.tree,'augment',side_effect=AssertionError):
            decorated = [r+r[:1] for r in source]+[[1000002,-1000002]]
            self.assertEqual(rule.check(decorated,proof,Meter()),'unsat')
            for invalid in ([],[[]],[[0,0]],[[True]],[[99]]):
                with self.assertRaises(ValueError):
                    rule.check(source,{**proof,'pools':invalid},Meter())
            repaired = delete_edges(raw,matrix,measure.joint_shape(4,5,'joint-repair')[2])
            with self.assertRaisesRegex(ValueError,'uncovered'):
                rule.check(repaired,proof,Meter())
            with self.assertRaisesRegex(ValueError,'Missing source demand'):
                rule.check([r for r in source if set(r)!=set(matrix[0])],proof,Meter())

    def test_separator_certifies_linked_squares_and_rejects_repair(self):
        for linked in (False,True):
            shape = measure.squares_shape(4,False,linked)
            matrix,raw,source = setup_source(shape,91234)
            mode,answer = rule.decide(source,Meter())
            self.assertEqual((mode,answer.verdict),('singleton-odd-pool','unsat'))
            proof = answer.evidence
            self.assertEqual(len(proof['removed']), 4 if linked else 0)
            with patch.object(rule,'find_separator',side_effect=AssertionError):
                self.assertEqual(rule.check(source,proof,Meter()),'unsat')
                for bad in ([False],[-1],[17],[0,0]):
                    with self.assertRaises(ValueError):
                        rule.check(source,{**proof,'removed':bad},Meter())
                if linked:
                    with self.assertRaisesRegex(ValueError,'Too few odd'):
                        rule.check(source,{**proof,'removed':[]},Meter())
                repair = delete_edges(raw,matrix,measure.squares_shape(4,True,linked)[2])
                with self.assertRaises(ValueError):
                    rule.check(repair,proof,Meter())

    def test_every_five_row_separator_bound_against_maximum_matching(self):
        edges = list(combinations(range(5),2))
        for mask in range(1 << len(edges)):
            graph = [0]*5
            for i,(a,b) in enumerate(edges):
                if mask & (1 << i):
                    graph[a] |= 1 << b
                    graph[b] |= 1 << a
            def optimum(live):
                if not live:
                    return 0
                bit = live & -live
                tail = live ^ bit
                best = optimum(tail)
                for other in rule.tree.indices(graph[bit.bit_length()-1] & tail):
                    best = max(best,1+optimum(tail ^ (1 << other)))
                return best
            unmatched = 5-2*optimum(31)
            for removed in range(32):
                for pool in (0,1):
                    if rule.odd_shortage(graph,pool,removed,Meter()):
                        self.assertGreater(unmatched,2*pool.bit_count()+1)

    def test_high_bit_separator_and_strict_inequality(self):
        matrix,raw = encoded_grid(69,35,691227)
        proof = dict(format=rule.FORMAT,matrix=matrix,odd_pool=list(range(33)),removed=[])
        self.assertEqual(rule.check(raw,proof,Meter()),'unsat')
        with self.assertRaisesRegex(ValueError,'Too few odd'):
            rule.check(raw,{**proof,'removed':[67]},Meter())
