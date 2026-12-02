from dataclasses import replace
from itertools import combinations
from random import Random
import unittest

from experiments import measure_cnf_paired_columns as cases

rule = cases.rule


class PairedColumnTests(unittest.TestCase):
    def test_last_distinct_pair_and_duplicate_signed_exclusion(self):
        for motif in ('mixed-last','isolated-last'):
            for edit,raw,matrix in cases.variants(motif,8,4,813,small=True):
                stats = {}
                verdict,placement = rule.classify(raw,dict(format=rule.choices.PAIRED_FORMAT,matrix=matrix),
                                                 rule.packed.Meter(),stats)
                self.assertEqual((stats['method'],verdict),('paired-columns','unsat' if edit=='critical' else 'sat'))
                self.assertEqual(stats['viable_pairs'],1)
                if placement is not None:
                    cases.stars.old.parent.verify_model(raw,matrix,placement)
                else:
                    self.assertEqual((stats['blocked_pairs'],stats['residual_solves']),(1,0))

    def test_physical_pair_witness_across_word_boundary(self):
        left = (1<<62) | (1<<64)
        right = (1<<64) | (1<<65)
        blocked = [1<<j for j in range(66)]
        blocked[62] |= right
        self.assertEqual(rule.choices.legal_pair(left,right,blocked,2,rule.packed.Meter(),{'physical_mask_checks':0}),
                         (64,65))
        blocked[64] |= 1<<65
        self.assertIsNone(rule.choices.legal_pair(left,right,blocked,2,rule.packed.Meter(),{'physical_mask_checks':0}))

    def test_signed_random_pairs_agree_with_raw_enumeration(self):
        rng = Random(91825)
        w = 4
        # Two pairs leave two isolated rows at tight capacity. Three pairs
        # leave one, sufficient for a wide group and an isolated exception.
        for trial in range(240):
            nwide = trial % 3
            ngroups = 2 if nwide==0 else 3
            h = w+ngroups
            rows = [(2*i,2*i+1) for i in range(ngroups)]
            owner = [r//2 if r<2*ngroups else -1 for r in range(h)]
            wide = list(range(nwide))
            isolated = set(range(2*ngroups,2*ngroups+2-nwide))
            domains = [rng.sample(range(w),rng.randint(3,4) if i in wide else rng.randint(1,2))
                       for i in range(ngroups)]
            links = [((0,r),(1,0)) for r in sorted(isolated)]
            linked_rows = list(range(2*ngroups)) + sorted(isolated)
            for _ in range(24):
                a,b = rng.sample(linked_rows,2)
                j,k = rng.sample(range(w),2)
                links.append(((j,a),(k,b)))
            matrix = [[rng.choice((-1,1))*(1+r*w+j) for j in range(w)] for r in range(h)]
            permitted = {(j,*g) for g,domain in zip(rows,domains) for j in domain}
            raw = [r.copy() for r in matrix]
            raw += [[-matrix[a][j],-matrix[b][j]] for j in range(w) for a,b in combinations(range(h),2)
                    if (j,a,b) not in permitted]
            raw += [[-matrix[a][j],-matrix[b][k]] for (j,a),(k,b) in links]
            expected = cases.binary.reference(raw,matrix)['expected']
            for grouped in (False,True):
                verdict,placement = rule.choices.paired_placement(h,w,rows,domains,owner,links,wide,isolated,
                                                                 rule.packed.Meter(),{},grouped=grouped)
                self.assertEqual(verdict,expected)
                if placement is not None:
                    cases.stars.old.parent.verify_model(raw,matrix,placement)

    def test_interrupted_pair_exhaustion_and_older_format(self):
        _,raw,matrix = list(cases.variants('mixed-last',8,4,813,small=True))[1]
        stats,meter = {},rule.packed.Meter()
        proof = dict(format=rule.choices.PAIRED_FORMAT,matrix=matrix)
        self.assertEqual(rule.classify(raw,proof,meter,stats),('unsat',None))
        limited = rule.packed.Meter(limits=replace(rule.packed.Limits(),work=meter.work-1))
        with self.assertRaises(rule.packed.LimitReached):
            rule.classify(raw,proof,limited)
        stats = {}
        rule.classify(raw,dict(format=rule.choices.CONDITIONED_FORMAT,matrix=matrix),rule.packed.Meter(),stats)
        self.assertNotIn('physical_pairs',stats)
