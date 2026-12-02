from itertools import combinations, product
from random import Random
import unittest

from experiments import cnf_palette_cover as cover
from experiments import measure_cnf_palette_correspondence as bench


class PaletteCoverTests(unittest.TestCase):
    def test_cover_is_valid_and_at_most_twice_optimum(self):
        edges = list(combinations(range(5), 2))
        subsets = sorted((set(i for i in range(5) if mask & (1<<i))
                               for mask in range(32)), key=len)
        for mask in range(1<<len(edges)):
            graph = [set() for _ in range(5)]
            selected = [e for i,e in enumerate(edges) if mask & (1<<i)]
            for u,v in selected:
                graph[u].add(v)
                graph[v].add(u)
            answer = set(cover.find_cover(graph, bench.rule.packed.Meter()))
            self.assertTrue(all(u in answer or v in answer for u,v in selected))
            optimum = next(s for s in subsets if all(u in s or v in s for u,v in selected))
            self.assertLessEqual(len(answer), 2*len(optimum))

    def test_all_assignments_survive_exactly_when_representatives_extend(self):
        rng = Random(16351)
        for k in (1,2,3,4):
            for mode in ('full','partial','mixed'):
                n, conflicts = k+10, set()
                for v in range(k,n):
                    for u in rng.sample(range(k),rng.randint(1,k)):
                        if mode == 'full' or (mode == 'mixed' and v%2):
                            edges = enumerate(rng.sample(range(3),3))
                        else:
                            edges = [(c,d) for c,d in product(range(3),repeat=2) if rng.random()<0.45]
                        conflicts.update((u,c,v,d) for c,d in edges)
                choices, graph, denied = bench.projected(n,conflicts)
                for parity in (True,False):
                    reps = cover.representatives(tuple(range(k)),range(k,n),choices,graph,denied,
                                                 bench.rule.packed.Meter(),{},parity=parity)
                    for values in product(range(3),repeat=k):
                        def extends(v):
                            return any(all((u,values[u],v,d) not in conflicts for u in range(k))
                                       for d in range(3))
                        self.assertEqual(all(extends(v) for v in reps),
                                         all(extends(v) for v in range(k,n)))

    def test_arbitrary_internal_edges_and_unseen_assignments(self):
        rng = Random(900160)
        for n in (3,5,6):
            for _ in range(32):
                bad = {(u,c,v,d) for u,v in combinations(range(n),2)
                       for c,d in product(range(3),repeat=2) if rng.random()<0.31}
                choices, graph, denied = bench.projected(n,bad)
                indices = cover.find_cover(graph,bench.rule.packed.Meter())
                expected = bench.reference(n,bad,None)
                for policy in ('cover-scan','cover-cubes','cover-rank'):
                    answer = cover.decide(indices,choices,graph,denied,bench.rule.packed.Meter(),{},policy)
                    self.assertEqual(answer is None, expected is None)
                    if answer is not None:
                        self.assertTrue(all((answer[u],answer[v]) not in denied
                                            for u,v in combinations(range(n),2)))

    def test_cover_after_peeling_restores_a_tail_for_the_raw_repair(self):
        full, _ = bench.six_vertex_cover()
        # The tail has low load and is removed before the cover is found.
        full |= bench.rectangle_edges([(0,9),(9,10)])
        full, names = bench.rename(11,full,4091)
        raw, matrix = bench.prior.colors.from_conflicts(11,3,sorted(full),4131)
        pair = {-matrix[0][1+names[0][0]], -matrix[6][10+names[3][0]]}
        repair = [clause for clause in raw if set(clause) != pair]
        self.assertEqual(len(repair)+1, len(raw))
        for scheme in ('cover-cubes','cover-rank'):
            for source, expected in ((raw,'unsat'),(repair,'sat')):
                row = bench.rule.solve(source,bench.prior.SCALING,scheme=scheme)
                self.assertEqual((row['verdict'],row['method'],row['cover_size']), (expected,scheme,3))
                if expected == 'sat':
                    self.assertIn('restore',row['stages'])
