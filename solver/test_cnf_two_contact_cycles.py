from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_two_contact_cycles as rule
from experiments import measure_cnf_two_contact_cycles as measure

Meter = measure.packed.Meter


class TwoContactTests(TestCase):
    def test_detachment_preserves_optimum_on_all_five_vertex_graphs(self):
        rows = [0,6,63,69,72]
        pairs = list(combinations(rows,2))
        accepted = 0
        for code in range(1 << len(pairs)):
            graph = [0]*73
            for i,(a,b) in enumerate(pairs):
                if code & (1 << i):
                    graph[a] |= 1 << b
                    graph[b] |= 1 << a
            (relaxed,), rings = rule.detach([graph],[rows],Meter())
            if not any(second is not None for _,_,second in rings):
                continue
            accepted += 1
            contacts = {ring[0] for _,ring,_ in rings}
            contacts.update(ring[second] for _,ring,second in rings if second is not None)
            original = upper = avoiding = 0
            for size in range(1,6):
                for group in combinations(rows,size):
                    feasible = all(not (graph[u] & (1 << v)) for u,v in combinations(group,2))
                    if feasible:
                        original = size
                    if all(not (relaxed[u] & (1 << v)) for u,v in combinations(group,2)):
                        upper = size
                        if contacts.isdisjoint(group):
                            self.assertTrue(feasible)
                            avoiding = size
            self.assertEqual((upper,avoiding),(original,original))
        self.assertGreater(accepted,0)

    def test_every_contact_distance_and_maximum_placement(self):
        for n in (3,5,7,9,13):
            ring = list(range(n))
            width = n+1
            matrix = [[(-1)**(r+j)*(1+r*width+j) for j in range(width)] for r in ring]
            names = list(range(1,n*width+1))
            for second in range(1,n):
                for shift in range(n):
                    seated = {(i+shift)%n for i in range(1,n,2)}
                    assigned = [0 if r in seated else r+1 for r in ring]
                    values = [(lit>0)==(assigned[r]==j) for r,row in enumerate(matrix) for j,lit in enumerate(row)]
                    rule.restore_model(matrix,[(0,ring,second)],dict(names=names,values=values),Meter())
                    result = [[j for j,lit in enumerate(row) if values[abs(lit)-1]==(lit>0)] for row in matrix]
                    self.assertTrue(all(len(columns)==1 for columns in result))
                    self.assertEqual(sorted(c[0] for c in result),sorted(assigned))
                    chosen = {r for r in ring if result[r]==[0]}
                    self.assertTrue(chosen.isdisjoint((0,second)))
                    self.assertFalse(any((r+1)%n in chosen for r in chosen))

    def test_independent_replay_and_one_edge_repair(self):
        for kind in ('spaced','mesh','chain'):
            sources = []
            for variant in ('short','repair'):
                w,h,holes = measure.shape(kind,7,variant)
                raw = measure.rectangles.generated(w,h,holes,1321)
                sources.append([r+r[:1] for r in raw]+[[1000005,-1000005]])
            short,repaired = sources
            meter = Meter()
            mode,proof = rule.propose(short,meter)
            self.assertEqual(mode,'contact-cycle-deficit')
            self.assertEqual(meter.counts['two_contact_cycle'],2 if kind=='chain' else 1)
            with patch.object(rule.base,'layout',side_effect=AssertionError), patch.object(rule,'detach',side_effect=AssertionError):
                self.assertEqual(rule.check(short,proof,Meter()),'unsat')
                with self.assertRaises(ValueError):
                    rule.check(repaired,proof,Meter())
            self.assertEqual(rule.decide(repaired,Meter())[1].verdict,'sat')

    def test_three_contact_placement_can_lose_one(self):
        n = 7
        for kind,loss in [('triple-free',0),('triple-blocked',1)]:
            w,h,holes = measure.shape(kind,n,'enough')
            matrix = measure.old.control_matrix(h,w,1331)
            raw = measure.rectangles.generated(w,h,holes,1331)
            actual = measure.old.reference_capacity(matrix,raw)
            self.assertEqual(actual-w,2*(n//2)-loss-1+4)
            meter = Meter()
            self.assertEqual(rule.decide(raw,meter)[1].verdict,'sat')
            self.assertEqual(meter.counts['two_contact_cycle'],0)
