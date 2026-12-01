from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_singleton_chord as rule
from experiments.measure_cnf_singleton_chord import chord_shape, packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


class SingletonChordTests(TestCase):
    def test_graph_pairings_against_direct_enumeration(self):
        def match(live):
            if not live:
                yield frozenset()
                return
            a = min(live)
            for b in sorted(live-{a}):
                if (a,b) in edges:
                    for rest in match(live-{a,b}):
                        yield rest | {(a,b)}

        for size in (5,7,9,11):
            cycle = list(range(size))
            ring = {rule.edge(cycle[i-1], i) for i in cycle}
            for chord in sorted(set(combinations(cycle, 2)) - ring):
                edges = ring | {chord}
                expected = {p for singleton in cycle for p in match(set(cycle)-{singleton})}
                for take in (False, True):
                    actual = list(rule.pairings(cycle, chord, take, packed.Meter()))
                    selected = {frozenset(pairs) for pairs in actual}
                    self.assertEqual(len(selected), len(actual))
                    self.assertEqual(selected, {p for p in expected if (chord in p) == take})

    def test_raw_assignments_for_all_2187_domain_choices(self):
        matrix, raw = encoded_grid(7,4,70014)
        edges = sorted({rule.edge((i+1)%7,i) for i in range(7)} | {(0,3)})
        viable = []
        for assignment in product(range(4), repeat=7):
            sharing = {(assignment[a],a,b) for a,b in combinations(range(7),2)
                       if assignment[a] == assignment[b]}
            if all((a,b) in edges for _,a,b in sharing):
                viable.append(sharing)
        verdicts = set()
        for index, choices in enumerate(product(((0,), (1,), (2,3)), repeat=7)):
            holes = {(j,a,b) for (a,b),domain in zip(edges, (*choices,(0,3))) for j in domain}
            source = delete_edges(raw,matrix,holes)
            columns = [[(a,b) for j,a,b in sorted(holes) if j==col] for col in range(4)]
            expected = 'sat' if any(r <= holes for r in viable) else 'unsat'
            meter = packed.Meter()
            _, proof = rule.singleton_evidence(matrix,columns,source,meter)
            self.assertEqual(rule.check(source,proof,meter),expected)
            verdicts.add(expected)
            if index % 151 == 0:
                for reuse,skip in product((False,True),repeat=2):
                    answer = rule.decide(source,packed.Meter(),reuse=reuse,skip=skip,pool_bound=False)[1]
                    self.assertEqual(answer.verdict,expected)
        self.assertEqual(verdicts, {'sat','unsat'})

    def test_both_branches_bind_to_source_and_resist_edits(self):
        k, half = 4, 4
        w,h,holes = chord_shape(k, half, 'blocked')
        matrix,raw = encoded_grid(h,w,12345)
        def source(kind):
            return delete_edges(raw,matrix,chord_shape(k,half,kind)[2])
        cnf = delete_edges(raw,matrix,holes)
        _, answer = rule.decide(cnf,packed.Meter())
        proof = answer.evidence
        self.assertEqual(proof['format'],rule.FORMAT)
        with patch.object(rule,'pairings',side_effect=AssertionError), patch.object(rule.tree,'augment',side_effect=AssertionError):
            decorated = [r+r[:1] for r in cnf]+[[1000001,-1000001]]
            self.assertEqual(rule.check(decorated,proof,packed.Meter()),'unsat')
            for invalid in [[],proof['halls'][:-1],[[[True,1]]],[[[0,0]]],[None]]:
                with self.assertRaises(ValueError):
                    rule.check(cnf,{**proof,'halls':invalid},packed.Meter())
            for chord in ([],proof['chord'][::-1],[0,0],[False,3],proof['cycle'][:2]):
                with self.assertRaises(ValueError):
                    rule.check(cnf,{**proof,'chord':chord},packed.Meter())
            for edit in ('take','omit','two-conflict','two-repair'):
                with self.assertRaises(ValueError):
                    rule.check(source(edit),proof,packed.Meter())
        for edit, uses in [('take',True),('omit',False),('split-triangle',True)]:
            meter = packed.Meter()
            mode, answer = rule.decide(source(edit),meter)
            self.assertEqual((mode,answer.verdict), ('chord-model','sat'))
            self.assertEqual(meter.counts['used_chord_model'], int(uses))

    def test_chord_support_in_global_shortage_and_triangle(self):
        w,h,holes = chord_shape(5,4,'pool')
        matrix,raw = encoded_grid(h,w,41234)
        cnf = delete_edges(raw,matrix,holes)
        mode, answer = rule.decide(cnf,packed.Meter())
        self.assertEqual(mode, 'chord-pool-shortage')
        proof = answer.evidence
        with self.assertRaises(ValueError):
            rule.check(delete_edges(raw,matrix,chord_shape(5,4,'pool-repair')[2]),proof,packed.Meter())
        for invalid in ([],proof['pool_pairs']*2,[[True,1]]):
            with self.assertRaises(ValueError):
                rule.check(cnf,{**proof,'pool_pairs':invalid},packed.Meter())
        # A distance-two chord permits a triple only when all three edges
        # are available in the same column.
        cycle = list(range(10,h))
        manual = dict(format=rule.FORMAT,matrix=matrix,paths=[[i,i+1] for i in range(0,10,2)],
                      cycle=cycle,chord=[10,12],halls=[])
        triangle = delete_edges(raw,matrix,chord_shape(5,4,'triangle')[2])
        with self.assertRaisesRegex(ValueError,'Three demands'):
            rule.check(triangle,manual,packed.Meter())

    def test_occupied_columns_can_rule_out_pool_refutations(self):
        fixed = [(0,1),(2,3),(4,5)]
        internals = [(6,7),(7,8),(8,9),(9,10),(6,10),(6,8)]
        for size in range(1,7):
            pool = list(range(size))
            domains = {pair: pool for pair in internals}
            for cols in product(range(6),repeat=3):
                domains.update({p:[j] for p,j in zip(fixed,cols)})
                owner = [-1]*6
                for i,j in enumerate(cols):
                    if owner[j] < 0:
                        owner[j] = i
                if rule.pool_has_capacity(fixed,internals,domains,2,owner,packed.Meter()):
                    for count in range(4):
                        for subset in combinations(fixed,count):
                            touched = set(pool).union(*(domains[p] for p in subset))
                            self.assertGreaterEqual(len(touched), 2+count)

    def test_high_bit_chord_and_endpoint_coverage(self):
        matrix,raw = encoded_grid(69,35,691227)
        cycle = list(range(4,69))
        proof = dict(format=rule.FORMAT,matrix=matrix,paths=[[0,1],[2,3]],cycle=cycle,
                     chord=[8,67],halls=[[[66,67]],[[67,68]],[[4,68]],[[8,67]]])
        self.assertEqual(rule.check(raw,proof,packed.Meter()),'unsat')
        with self.assertRaisesRegex(ValueError,'Uncovered pairing'):
            rule.check(raw,{**proof,'halls':proof['halls'][:3]},packed.Meter())
