from itertools import combinations
import unittest

from experiments import measure_cnf_mandatory_pairs as cases

rule = cases.rule


class MandatoryPairTests(unittest.TestCase):
    def test_shared_dfs_matches_separate_deletions(self):
        # All simple graphs and all barriers on four vertices, including cycles,
        # odd components, and bridges with either subtree parity.
        n = 4
        edges = list(combinations(range(n),2))
        for mask in range(1<<len(edges)):
            allowed = [e for i,e in enumerate(edges) if mask & (1<<i)]
            graph = rule.matching.demand_graph(n,allowed)
            for subset in range(1<<n):
                barrier = [v for v in range(n) if subset & (1<<v)]
                meter = rule.packed.Meter()
                bound = rule.matching.matching_bound(graph,barrier,meter)
                expected = set()
                for e in allowed:
                    reduced = rule.matching.demand_graph(n,[p for p in allowed if p!=e])
                    if rule.matching.matching_bound(reduced,barrier,meter) < bound:
                        expected.add(e)
                self.assertEqual(rule.mandatory_pairs.parity_bridges(graph,barrier,bound,meter),expected)

    def test_certificates_are_necessary_for_all_size_k_matchings(self):
        n = 5
        edges = list(combinations(range(n),2))
        for mask in range(1<<len(edges)):
            allowed = [e for i,e in enumerate(edges) if mask & (1<<i)]
            graph = rule.matching.demand_graph(n,allowed)
            for k in (1,2):
                matchings = [set(m) for m in combinations(allowed,k) if len({v for e in m for v in e})==2*k]
                if matchings:
                    selected = sorted(matchings[0])
                    forced = rule.mandatory_pairs.certified_pairs(graph,selected,rule.packed.Meter(),{})
                    self.assertTrue(set(forced) <= set.intersection(*matchings))

    def test_speculative_failure_preserves_satisfiable_alternatives(self):
        for key,raw,matrix,witness in cases.panel({'seed':878021},small=True):
            meter,stats = rule.packed.Meter(),{}
            lower,links = rule.options.slots.relations(raw,matrix,meter)
            result,placement = rule.slack_placement(lower,links,range(len(lower)),meter,stats,mandatory=True)
            count = cases.previous.weighted.model_count(raw,matrix)
            self.assertEqual(bool(count), witness is not None, key)
            if count:
                self.assertIn(result,('sat','open'),key)
            else:
                self.assertEqual(result,'unsat',key)
            if placement is not None:
                cases.stars.old.parent.verify_model(raw,matrix,placement)
