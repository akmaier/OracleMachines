from dataclasses import replace
from itertools import combinations
from random import Random
import unittest

from experiments import cnf_anchored_sharing as rule
from experiments import measure_cnf_anchored_sharing as experiment


class AnchoredSharingTests(unittest.TestCase):
    def test_graph_edges_agree_with_pairwise_definition(self):
        rng = Random(84063)
        for _ in range(150):
            h, w = 6, 3
            lower = [[rng.randrange(1 << r) for r in range(h)] for _ in range(w)]
            links = set()
            for _ in range(8):
                j,k = sorted(rng.sample(range(w),2))
                a,b = rng.sample(range(h),2)
                links.add(((j,a),(k,b)))
            vertices, graph = rule.sharing_graph(lower, links, rule.packed.Meter(), {})
            for i, (j, a, b) in enumerate(vertices):
                self.assertFalse(graph[i] & (1 << i))
                for k, (col, c, d) in enumerate(vertices[:i]):
                    if col == j:
                        ok = a == c and bool(lower[j][max(b,d)] & (1 << min(b,d)))
                    else:
                        cells = {(j,a),(j,b),(col,c),(col,d)}
                        ok = len({a,b,c,d}) == 4 and not any(x in cells and y in cells for x,y in links)
                    self.assertEqual(bool(graph[i] & (1 << k)), ok)
                    self.assertEqual(bool(graph[k] & (1 << i)), ok)

    def test_all_permission_graphs_on_five_rows_have_the_exact_single_column_gain(self):
        pairs = list(combinations(range(5), 2))
        for mask in range(1 << len(pairs)):
            allowed = {e for i,e in enumerate(pairs) if mask & (1 << i)}
            column = [0]*5
            for a,b in allowed:
                column[b] |= 1 << a
            optimum = max(size-1 for size in range(1,6) for group in combinations(range(5),size)
                          if all(e in allowed for e in combinations(group,2)))
            graph = rule.sharing_graph([column], [], rule.packed.Meter(), {})[1]
            self.assertEqual(rule.options.maximum_sharing(graph, rule.packed.Meter()).bit_count(), optimum)

    def test_proper_subgroups_raw_edits_and_singleton_boundary(self):
        for motif, sizes in [('proper-pair',[2,4]),('proper-triple',[3,4]),('singleton',None)]:
            h, w = experiment.SAVINGS[motif]+3, 3
            for edit, raw, matrix in experiment.variants(motif,h,w,781):
                stats = {}
                verdict, placement = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),
                                                   rule.packed.Meter(),stats)
                self.assertEqual(stats['maximum'], experiment.previous.source_bound(raw,matrix))
                if motif == 'singleton' and edit == 'last-link':
                    self.assertEqual((verdict,stats['boundary']),('open','singleton-extension'))
                    experiment.singleton_witness(raw,matrix)
                else:
                    self.assertEqual(verdict == 'sat', bool(experiment.previous.model_count(raw,matrix)))
                if placement is not None:
                    experiment.stars.old.parent.verify_model(raw,matrix,placement)
                    if sizes:
                        self.assertEqual(sorted([placement.count(0),placement.count(1)]),sizes)

    def test_vertex_limit_includes_128_and_declines_129(self):
        graph = rule.sharing_graph([[0,1]]*128, [], rule.packed.Meter(), {})
        self.assertEqual(len(graph[1]),128)
        stats = {}
        self.assertIsNone(rule.sharing_graph([[0,1]]*129, [], rule.packed.Meter(), stats))
        self.assertEqual(stats,dict(boundary='vertex-limit',minimum_vertices=129))

    def test_limits_and_source_validation(self):
        _, raw, matrix = next(experiment.variants('proper-triple',8,3,916))
        catalog = rule.stars.Catalog()
        catalog.learn_size(raw, matrix, rule.packed.Meter())
        for limits, resource in ((replace(rule.packed.Limits(),work=20),'work'),
                                 (replace(rule.packed.Limits(),storage=catalog.words+5),'storage')):
            run, cert = rule.probe(catalog,raw,limits)
            self.assertEqual((run['stop'],cert),(resource,None))
        run,cert = rule.probe(catalog,raw + [[0,0]],rule.packed.Limits())
        self.assertEqual((run['verdict'],cert),('open',None))
        with self.assertRaises(ValueError):
            rule.classify(raw,dict(format='other',matrix=matrix),rule.packed.Meter())
