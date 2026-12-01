from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_singleton_cycle as rule
from experiments.measure_cnf_singleton_cycle import cycle_shape, packed
from solver.test_cnf_rectangle_matching import delete_edges
from solver.test_cnf_signed_proof_transfer import encoded_grid


def forced_edges(size, singleton):
    tail = [(singleton+i)%size for i in range(1,size)]
    return {tuple(sorted(pair)) for pair in zip(tail[::2],tail[1::2])}


class SingletonCycleTests(TestCase):
    def test_hall_coverage_across_wraparound_against_deleting_every_vertex(self):
        for size in (3,5,7,9,11,67):
            half = size//2
            branches = [forced_edges(size, 2*t % size) for t in range(size)]
            edges = [tuple(sorted((i,(i+1)%size))) for i in range(size)]
            active = edges[1::2]
            for t in range(size):
                self.assertEqual(set(active), branches[t])
                subsets = (range(half+1) if size < 12 else (0,1,half))
                for n in subsets:
                    for slots in combinations(range(half),n):
                        needed = {active[i] for i in slots}
                        expected = sum(1 << j for j, branch in enumerate(branches) if needed <= branch)
                        # Include one forced path pair alongside the selected cycle slots.
                        hall = [0]+[1+i for i in slots]
                        self.assertEqual(rule.covered_rotations(hall,1,t,half,packed.Meter()),expected)
                active[t%half] = edges[2*t % size]

    def test_all_16384_seven_cycle_domain_edits_against_raw_assignments(self):
        matrix,raw = encoded_grid(7,4,74401)
        edges = [tuple(sorted((i,(i+1)%7))) for i in range(7)]
        allowed = set(edges)
        viable = []
        for assignment in product(range(4), repeat=7):
            sharing = {(assignment[a],a,b) for a,b in combinations(range(7),2) if assignment[a]==assignment[b]}
            if all((a,b) in allowed for _,a,b in sharing):
                viable.append(sharing)
        verdicts = set()
        for index, choices in enumerate(product(((0,), (1,), (2,), (0,3)), repeat=7)):
            holes = {(j,a,b) for (a,b),domain in zip(edges,choices) for j in domain}
            source = delete_edges(raw,matrix,holes)
            columns = [[(a,b) for j,a,b in sorted(holes) if col==j] for col in range(4)]
            expected = 'sat' if any(r <= holes for r in viable) else 'unsat'
            meter = packed.Meter()
            _, proof = rule.singleton_evidence(matrix,columns,source,meter)
            self.assertEqual(rule.check(source,proof,meter),expected)
            verdicts.add(expected)
            if index % 167 == 0:
                for reuse,skip in ((True,True),(False,True),(True,False),(False,False)):
                    _, proof = rule.singleton_evidence(matrix,columns,source,packed.Meter(),reuse,skip,False)
                    self.assertEqual(rule.check(source,proof,packed.Meter()),expected)
                self.assertEqual(rule.decide(source,packed.Meter())[1].verdict, expected)
        self.assertEqual(verdicts, {'sat','unsat'})

    def test_source_checked_repairs_and_chords(self):
        w,h,holes = cycle_shape(6,5,'conflict')
        matrix,raw = encoded_grid(h,w,12345)
        source = delete_edges(raw,matrix,holes)
        mode,answer = rule.decide(source,packed.Meter())
        self.assertEqual((mode,answer.verdict), ('singleton-cycle-shortage','unsat'))
        proof = answer.evidence
        self.assertEqual(len(proof['halls']), 3)
        with patch.object(rule,'covered_rotations',side_effect=AssertionError), \
             patch.object(rule.tree,'augment',side_effect=AssertionError):
            decorated = [r+r[:1] for r in source]+[[12,-12]]
            self.assertEqual(rule.check(decorated,proof,packed.Meter()),'unsat')
            for invalid in [[],proof['halls'][:-1],proof['halls']*2,[[[True,1]]],[[[0,0]]]]:
                with self.assertRaises(ValueError):
                    rule.check(source,{**proof,'halls':invalid},packed.Meter())
            for kind in ('repair','chord-repair','chord-conflict'):
                with self.assertRaises(ValueError):
                    rule.check(delete_edges(raw,matrix,cycle_shape(6,5,kind)[2]),proof,packed.Meter())
        fixed = delete_edges(raw,matrix,cycle_shape(6,5,'repair')[2])
        self.assertEqual(rule.decide(fixed,packed.Meter())[1].verdict,'sat')

    def test_pool_bound_against_every_subset_of_two_fixed_pairs(self):
        fixed = [(0,1),(2,3)]
        edges = [(4,5),(5,6),(6,7),(7,8),(4,8)]
        subsets = [(), (fixed[0],), (fixed[1],), tuple(fixed)]
        domains = [[j for j in range(5) if mask & (1 << j)] for mask in range(32)]
        for pool_size in range(1,6):
            pool = set(range(pool_size))
            for a,b in product(domains,repeat=2):
                allowed = {**dict.fromkeys(edges,sorted(pool)),fixed[0]:a,fixed[1]:b}
                deficient = [s for s in subsets if len(pool.union(*(allowed[p] for p in s))) < 2+len(s)]
                witness = rule.pool_shortage(fixed,edges,allowed,2,5,packed.Meter())
                self.assertEqual(witness is not None, bool(deficient))
                if witness is not None:
                    self.assertIn(tuple(map(tuple,witness)), deficient)

    def test_pooled_shortage_includes_only_competing_fixed_pairs(self):
        w,h,holes = cycle_shape(8,5,'pool')
        matrix,raw = encoded_grid(h,w,12068)
        source = delete_edges(raw,matrix,holes)
        mode,answer = rule.decide(source,packed.Meter())
        self.assertEqual(mode,'singleton-cycle-pool-shortage')
        proof = answer.evidence
        self.assertEqual(len(proof['pool_pairs']),7)
        with patch.object(rule,'pool_shortage',side_effect=AssertionError):
            for subset in ([],proof['pool_pairs'][1:],proof['pool_pairs']*2,[[True,1]]):
                with self.assertRaises(ValueError):
                    rule.check(source,{**proof,'pool_pairs':subset},packed.Meter())
        repaired = delete_edges(raw,matrix,cycle_shape(8,5,'pool-repair')[2])
        with self.assertRaises(ValueError):
            rule.check(repaired,proof,packed.Meter())
        meter = packed.Meter()
        mode,rotations = rule.decide(source,meter,pool_bound=False)
        self.assertEqual((mode,rotations.verdict), ('singleton-cycle-shortage','unsat'))
        self.assertEqual(len(rotations.evidence['halls']),11)

    def test_high_bit_singleton_must_be_covered_and_source_edges_must_bind(self):
        matrix,raw = encoded_grid(69,35,691227)
        cycle = list(range(4,69))
        proof = dict(format=rule.FORMAT,matrix=matrix,paths=[[0,1],[2,3]],cycle=cycle,
                     halls=[[[66,67]],[[67,68]],[[4,68]]])
        self.assertEqual(rule.check(raw,proof,packed.Meter()),'unsat')
        with self.assertRaisesRegex(ValueError,'Missing singleton'):
            rule.check(raw,{**proof,'halls':proof['halls'][:2]},packed.Meter())
        for new_edge in [(3,4,68),(2,64,67)]:
            with self.assertRaises(ValueError):
                rule.check(delete_edges(raw,matrix,[new_edge]),proof,packed.Meter())

    def test_three_cycle_requires_per_column_triangle_bound(self):
        matrix,raw = encoded_grid(7,4,7134)
        holes = [(0,0,1),(0,2,3),(1,4,5),(2,4,6),(3,5,6)]
        proof = dict(format=rule.FORMAT,matrix=matrix,paths=[[0,1],[2,3]],cycle=[4,5,6],halls=[[[0,1],[2,3]]])
        source = delete_edges(raw,matrix,holes)
        self.assertEqual(rule.check(source,proof,packed.Meter()),'unsat')
        with self.assertRaisesRegex(ValueError,'Three demands'):
            rule.check(delete_edges(source,matrix,[(1,4,6),(1,5,6)]),proof,packed.Meter())
        for bad in ([4,5,5],[4,5],[4,5,7],[],[0,4,5]):
            with self.assertRaises(ValueError):
                rule.check(source,{**proof,'cycle':bad},packed.Meter())
