from dataclasses import replace
from itertools import combinations
from random import Random
import unittest

from experiments import cnf_weighted_sharing as rule
from experiments import measure_cnf_weighted_sharing as experiment


class WeightedSharingTests(unittest.TestCase):
    def decide(self, raw, rows):
        meter = rule.packed.Meter()
        lower, links = rule.options.slots.relations(raw, rows, meter)
        stats = {}
        verdict, placement = rule.decide_matrix(lower, links, rows, meter, stats)
        if placement is not None:
            experiment.previous.old.parent.verify_model(raw, rows, placement)
        return stats, verdict

    def test_exact_weight_against_column_enumeration_and_raw_models(self):
        rng = Random(29107)
        h, w = 6, 4
        for _ in range(120):
            matrix = [[(r*w+j+1)*rng.choice((-1,1)) for j in range(w)] for r in range(h)]
            raw = [r.copy() for r in matrix]
            for j in range(w):
                for a, b in combinations(range(h), 2):
                    if rng.random() < 0.76:
                        raw.append([-matrix[a][j], -matrix[b][j]])
            for _ in range(8):
                j, k = rng.sample(range(w), 2)
                a, b = rng.sample(range(h), 2)
                raw.append([-matrix[a][j], -matrix[b][k]])
            stats, verdict = self.decide(raw, matrix)
            if 'maximum' in stats:
                self.assertEqual(stats['maximum'], experiment.source_bound(raw, matrix))
            if verdict != 'open':
                self.assertEqual(verdict == 'sat', bool(experiment.model_count(raw, matrix)))

    def test_equal_size_edits_change_which_triples_can_coexist(self):
        base, critical, neutral = experiment.variants('cross', 8, 4, 883)
        for (_, raw, matrix), count in ((critical, 0), (neutral, 2)):
            self.assertEqual(len(raw), len(base[1]) + 1)
            self.assertEqual(experiment.model_count(raw, matrix), count)
            proof = dict(format=rule.FORMAT, matrix=matrix)
            verdict, placement = rule.classify(raw, proof, rule.packed.Meter())
            self.assertEqual(verdict, 'sat' if count else 'unsat')
            if placement is not None:
                experiment.previous.old.parent.verify_model(raw, matrix, placement)

    def test_pair_strictly_inside_triangle_is_needed(self):
        for edit, raw, matrix in experiment.variants('overlap', 7, 4, 702):
            stats, verdict = self.decide(raw, matrix)
            self.assertEqual((stats['maximum'], verdict), (3, 'sat') if edit == 'base' else (2, 'unsat'))

    def test_cliques_above_capacity_and_vertex_cap_remain_open(self):
        _, raw, matrix = next(experiment.variants('four', 7, 4, 78))
        stats, verdict = self.decide(raw, matrix)
        self.assertEqual((verdict, stats['boundary']), ('open', 'four-row-clique'))
        lower = [[0, 0, 3, 3] for _ in range(33)]
        stats = {}
        self.assertIsNone(rule.sharing_graph(lower, [], rule.packed.Meter(), stats))
        self.assertEqual(stats['boundary'], 'vertex-limit')

    def test_failed_conservative_singleton_extension_stays_open(self):
        # The fifth row touches every spare column, but the other endpoints
        # can all be avoided. The raw formula is satisfiable.
        _, raw, matrix = next(experiment.variants('triangle', 6, 4, 955))
        for j in range(1, 4):
            raw.append([-matrix[4][j], -matrix[0][(j % 3) + 1]])
        stats, verdict = self.decide(raw, matrix)
        self.assertTrue(experiment.model_count(raw, matrix))
        self.assertEqual((verdict, stats['maximum'], stats['boundary']), ('open', 2, 'singleton-extension'))

    def test_probe_charges_limits_and_rejects_malformed_sources(self):
        _, raw, matrix = next(experiment.variants('triangle', 6, 4, 455))
        catalog = rule.stars.Catalog()
        catalog.learn_size(raw, matrix, rule.packed.Meter())
        for limits, resource in ((replace(rule.packed.Limits(),work=20),'work'),
                                 (replace(rule.packed.Limits(),storage=catalog.words+5),'storage')):
            run, cert = rule.probe(catalog, raw, limits)
            self.assertEqual((run['stop'],cert), (resource,None))
        for invalid in ([], raw + [[0, 0]], raw + [[-matrix[0][0], 991]]):
            run, cert = rule.probe(catalog, invalid, rule.packed.Limits())
            self.assertEqual((run['verdict'],cert), ('open',None))
