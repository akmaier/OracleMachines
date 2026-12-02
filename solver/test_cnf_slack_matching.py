from itertools import combinations
from random import Random
import unittest

from experiments import measure_cnf_slack_matching as cases

rule = cases.rule


class SlackMatchingTests(unittest.TestCase):
    def check_reduction(self, raw, matrix):
        meter, stats = rule.packed.Meter(), {}
        lower, links = rule.options.slots.relations(raw, matrix, meter)
        verdict, placement = rule.slack_placement(lower, links, range(len(lower)), meter, stats)
        count = cases.weighted.model_count(raw, matrix)
        if verdict != 'open':
            self.assertEqual(verdict, 'sat' if count else 'unsat')
        if placement is not None:
            cases.stars.old.parent.verify_model(raw, matrix, placement)
        return verdict, count, stats

    def test_one_failed_matching_can_hide_a_model(self):
        for groups, links, boundary in (
            ([(0,(0,1)), (0,(2,3)), (1,(0,4))], [], 'selected-pair-columns'),
            ([(0,(0,1)), (2,(0,1)), (1,(2,3))], [((0,0),(1,2))], 'selected-pair-links'),
        ):
            _,raw,matrix = next(cases.binary.shuffled_edits(6,4,103,groups,links,{}))
            verdict, count, stats = self.check_reduction(raw,matrix)
            self.assertEqual((verdict, stats['boundary']), ('open', boundary))
            self.assertGreater(count, 0)

    def test_triangle_requires_more_than_one_saving(self):
        groups = [(0,(0,1,2))]
        _,raw,matrix = next(cases.binary.shuffled_edits(5,3,431,groups,[],{}))
        verdict, count, stats = self.check_reduction(raw,matrix)
        self.assertEqual((verdict, stats['boundary']), ('open','column-triangle'))
        self.assertGreater(count, 0)

    def test_union_triangle_and_checked_odd_component_bound(self):
        # A triangle spread across columns is compatible with pair-only occupancy.
        groups = [(0,(0,2)),(1,(1,2)),(2,(0,1)),(2,(0,3)),(0,(0,4))]
        _,raw,matrix = next(cases.binary.shuffled_edits(5,3,121,groups,[],{}))
        verdict, _, _ = self.check_reduction(raw,matrix)
        self.assertEqual(verdict,'sat')
        groups = [(j,(0,r)) for j in range(3) for r in (1,2,3,4)]
        _,raw,matrix = next(cases.binary.shuffled_edits(5,3,121,groups,[],{}))
        verdict, _, stats = self.check_reduction(raw,matrix)
        self.assertEqual((verdict,stats['row_bound'],stats['barrier']), ('unsat',1,[0]))

    def test_random_pairs_and_signed_links_against_all_placements(self):
        rng = Random(48539)
        outcomes = set()
        for trial in range(140):
            h,w = 5+trial%2,3
            groups = [(j,(a,b)) for j in range(w) for a,b in combinations(range(h),2) if rng.random()<0.17]
            links = []
            for _ in range(trial%6):
                j,k = rng.sample(range(w),2)
                a,b = rng.sample(range(h),2)
                links.append(((j,a),(k,b)))
            _,raw,matrix = next(cases.binary.shuffled_edits(h,w,trial,groups,links,{}))
            verdict, _, _ = self.check_reduction(raw,matrix)
            outcomes.add(verdict)
        self.assertEqual(outcomes,{'open','sat','unsat'})
