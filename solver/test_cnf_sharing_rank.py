from dataclasses import replace
from itertools import combinations
from random import Random
import unittest

from experiments import cnf_sharing_rank as rule
from experiments import measure_cnf_sharing_rank as cases


class SharingRankTests(unittest.TestCase):
    def test_components_across_columns_count_each_row_once(self):
        # The two disjoint pairs in column 0 stay separate until column 2
        # supplies a bridge. Repeating column 0 cannot increase the rank.
        pairs = [0,1,0,4,0,0]
        for bridge, expected, groups in ((0,2,2),(2,3,1)):
            lower = [pairs, pairs, [0,0,bridge,0,0,0]]
            parts, active, edges, rank = rule.partition(lower,rule.packed.Meter())
            self.assertEqual((rank,len(parts),edges),(expected,groups,4+bool(bridge)))
            self.assertEqual(active,[0,1,2] if bridge else [0,1])

    def test_rank_and_verdict_against_raw_assignments(self):
        rng = Random(76538)
        for _ in range(250):
            h,w = 6,4
            matrix = [[(r*w+j+1)*rng.choice([-1,1]) for j in range(w)] for r in range(h)]
            raw = [r.copy() for r in matrix]
            for j in range(w):
                for a,b in combinations(range(h),2):
                    if rng.random()<0.83:
                        raw.append([-matrix[a][j],-matrix[b][j]])
            for _ in range(10):
                a,b = rng.sample(range(h),2)
                j,k = rng.sample(range(w),2)
                raw.append([-matrix[a][j],-matrix[b][k]])
            stats = {}
            verdict, placement = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),rule.packed.Meter(),stats)
            self.assertEqual(stats['rank'],cases.raw_rank(raw,matrix))
            if verdict != 'open':
                self.assertEqual(verdict=='sat',bool(cases.previous.previous.model_count(raw,matrix)))
            if placement is not None:
                cases.stars.old.parent.verify_model(raw,matrix,placement)

    def test_equal_rank_can_fail_on_an_empty_domain_or_hall_shortage(self):
        for motif, edit, method in [('bridge','base','empty-domain'),('column-shortage','critical','column-shortage')]:
            for action,raw,matrix,_ in cases.variants(motif,8,3,755,True):
                if action != edit:
                    continue
                stats = {}
                result = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),rule.packed.Meter(),stats)
                self.assertEqual(result,('unsat',None))
                self.assertEqual((stats['rank'],stats['method']),(stats['required'],method))
                self.assertNotIn('vertices',stats)

    def test_failed_first_matching_is_inconclusive(self):
        for edit,raw,matrix,_ in cases.variants('two-domains',8,4,622,True):
            stats = {}
            verdict,placement = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),rule.packed.Meter(),stats)
            self.assertTrue(stats['matching_conflict'])
            self.assertEqual((stats['method'],verdict),('clique','unsat' if edit=='critical' else 'sat'))
            if placement is not None:
                cases.stars.old.parent.verify_model(raw,matrix,placement)

    def test_forced_domain_filters_a_real_link_before_clique_search(self):
        for edit,raw,matrix,_ in cases.variants('linked',8,4,622,True):
            stats = {}
            verdict,placement = rule.classify(raw,dict(format=rule.FORMAT,matrix=matrix),rule.packed.Meter(),stats)
            self.assertTrue(stats['matching_conflict'])
            self.assertGreater(stats['pruned_columns'],0)
            self.assertNotIn('vertices',stats)
            if edit=='critical':
                self.assertEqual((stats['method'],verdict),('forced-exclusion','unsat'))
            else:
                self.assertEqual(verdict,'sat')
                cases.stars.old.parent.verify_model(raw,matrix,placement)

    def test_cap_uses_the_bound_before_building_vertices(self):
        pair = [0,1,0,0,0,0]
        # Six rows, four columns: a single connected pair cannot save two.
        self.assertEqual(rule.packing([pair]*4,[],rule.packed.Meter(),{}),('unsat',None))
        lower = [[0,1,3,7]+[0]*22 for _ in range(22)]
        stats = {}
        self.assertEqual(rule.packing(lower,[],rule.packed.Meter(),stats),('unsat',None))
        self.assertEqual((stats['pairs'],stats['method']),(132,'component-bound'))
        self.assertNotIn('vertices',stats)

    def test_limits_and_invalid_certificate(self):
        _,raw,matrix,_ = next(cases.variants('last-pair',7,3,544,True))
        catalog = rule.prior.stars.Catalog()
        catalog.learn_size(raw,matrix,rule.packed.Meter())
        for limits,resource in ((replace(rule.packed.Limits(),work=15),'work'),
                                (replace(rule.packed.Limits(),storage=catalog.words+3),'storage')):
            run,cert = rule.probe(catalog,raw,limits)
            self.assertEqual((run['stop'],cert),(resource,None))
        with self.assertRaises(ValueError):
            rule.classify(raw,dict(format='other',matrix=matrix),rule.packed.Meter())
        self.assertIsNone(rule.probe(catalog,raw+[[0,0]],rule.packed.Limits())[1])
