from dataclasses import replace
from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_resource_backdoors as rule
from experiments import measure_cnf_resource_backdoors as measure

Meter = rule.packed.Meter


class ResourceBackdoorTests(TestCase):
    def test_connected_mismatches_and_single_clause_repairs(self):
        for family,size in [('adjacent',1),('disjoint',2),('different',2),('triangle',2),('path',2),('three-disjoint',3)]:
            for repair in (False,True):
                rec = dict(family=family,owners=9,height=56,seed=6261,repair=repair)
                source = measure.control_source(rec)
                mode,answer = rule.decide(source,Meter())
                expected = 'sat' if repair else 'unsat'
                self.assertEqual((mode,answer.verdict),('resource-backdoor',expected))
                stats = {}
                with patch.object(rule.linked,'anchor_coordinates',side_effect=AssertionError):
                    verdict,placement = rule.classify(source,answer.evidence,Meter(),stats=stats)
                self.assertEqual((verdict,stats['covers']),(expected,[size]))
                self.assertEqual(stats['costs'],[9-(4 if family=='adjacent' else 5)-int(repair)])
                if repair:
                    model = {abs(v):(placement[r]==j)==(v>0) for r,line in enumerate(answer.evidence['matrix'])
                             for j,v in enumerate(line)}
                    self.assertTrue(all(any(model[abs(v)]==(v>0) for v in clause) for clause in source))

    def test_resource_alignment_matches_exhaustive_arbitrary_conflicts(self):
        rng = Random(765510)
        n,width = 7,2
        domains = {v:range(width+1) for v in range(n)}
        graph = {v:set(domains)-{v} for v in domains}
        for _ in range(24):
            colors = [rng.sample(range(width),width) for v in domains]
            forbidden = {(u,v):{(x,y) for x in range(width) for y in range(width) if colors[u][x]==colors[v][y]}
                         for u,v in combinations(domains,2)}
            for pair in rng.sample(list(forbidden),4):
                digit = (rng.randrange(width),rng.randrange(width))
                forbidden[pair].symmetric_difference_update({digit})
            allowed = lambda values: all((values[u],values[v]) not in bad for (u,v),bad in forbidden.items())
            optimum = min(values.count(width) for values in product(*domains.values()) if allowed(values))
            costs,digits = rule.component_costs(domains,graph,forbidden,Meter(),{},3,True,True)
            self.assertTrue(allowed(digits))
            self.assertEqual(sum(costs),optimum)
            self.assertEqual(sum(d==width for d in digits.values()),optimum)

    def test_one_residual_layout_replaces_repeated_reconstruction(self):
        rec = dict(family='three-disjoint',owners=9,height=56,seed=2026122618,repair=True)
        raw = measure.control_source(rec)
        _,answer = rule.decide(raw,Meter())
        stats = {}
        meter = Meter()
        expected = rule.classify(raw,answer.evidence,meter,stats=stats)
        self.assertEqual(stats['layouts'],1)
        self.assertGreater(stats['matchings'],1)
        slow = Meter()
        self.assertEqual(rule.classify(raw,answer.evidence,slow,reuse=False),expected)
        self.assertEqual(slow.counts['rebuild_cover_layout'],stats['matchings']-1)
        self.assertLess(meter.work,slow.work)

    def test_repeated_swaps_reuse_profiles_and_rings_pack_by_color(self):
        for family in ('four-disjoint','ring'):
            rec = dict(family=family,owners=9,height=56,seed=213972,repair=True)
            source = measure.control_source(rec)
            _,answer = rule.decide(source,Meter())
            stats = {}
            verdict,_ = rule.classify(source,answer.evidence,Meter(),stats=stats)
            self.assertEqual((verdict,stats['costs']),('sat',[3]))
            if family=='four-disjoint':
                self.assertGreater(stats['hits'],0)
                self.assertEqual(stats['built']+stats['hits'],stats['palette_blocks'])
            else:
                self.assertEqual(stats['color_packings'],1)

    def test_palette_methods_against_enumerated_signed_value_conflicts(self):
        rng = Random(541913)
        for n in (4,6):
            width = 3
            graph = {i:set(range(n))-{i} for i in range(n)}
            for _ in range(12):
                labels = {i:rng.sample(range(width),width) for i in graph}
                bad = {(i,j):{(x,y) for x,y in product(range(width),repeat=2) if rng.randrange(3)==0}
                       for i,j in combinations(graph,2)}
                def allowed(d):
                    return all((d[i],d[j]) not in pairs for (i,j),pairs in bad.items())
                optimum = min(d.count(width) for d in product(range(width+1),repeat=n) if allowed(d))
                refined = rule.palettes.refine_labels(labels,graph,bad,width,Meter())
                before = rule.palettes.exception_blocks(labels,bad,width,Meter())[1]
                after = rule.palettes.exception_blocks(refined,bad,width,Meter())[1]
                self.assertLessEqual(len(after),len(before))
                cost,choice = rule.palettes.palette_optimum(labels,graph,bad,Meter())
                self.assertTrue(allowed(choice))
                self.assertEqual(cost,optimum)
                self.assertEqual(sum(d==width for d in choice.values()),optimum)

    def test_five_color_ring_with_no_spare_place(self):
        for repair in (False,True):
            rec = dict(family='ring',owners=8,height=56,palette=5,seed=2026123711,repair=repair)
            source = measure.control_source(rec)
            _,answer = rule.decide(source,Meter())
            stats = {}
            verdict,_ = rule.classify(source,answer.evidence,Meter(),stats=stats)
            self.assertEqual(verdict,'sat' if repair else 'unsat')
            self.assertEqual(stats['slack'],0)
            self.assertEqual(stats['costs'],[int(not repair)])
            self.assertEqual(stats['color_packings'],1)

    def test_tight_sparse_wheels_keep_the_existing_fast_route(self):
        for blocks,height in [(12,56),(16,64)]:
            name = f'linked-color-{blocks}-{height}-links-first-short'
            generator = measure.old.old
            rec = next(r for r in generator.recipes() if generator.name_of(r)==name)
            _,answer = rule.decide(generator.control_source(rec),Meter())
            self.assertEqual(answer.verdict,'unsat')

    def test_singleton_lifting_and_raw_source_validation(self):
        h,w = 7,6
        matrix = [[1+r*w+j for j in range(w)] for r in range(h)]
        raw = matrix+[[-matrix[a][j],-matrix[b][j]] for j in range(w) for a,b in combinations(range(h),2)
                      if (a,b)!=((0,1) if j<3 else (2,3))]
        links = [[-matrix[4][k],-matrix[r][j]] for r,cols in [(0,range(3)),(2,range(3,6))]
                 for j in cols for k in range(w) if k!=j]
        proof = dict(format=rule.FORMAT,matrix=matrix)
        self.assertEqual(rule.check(raw+links,proof,Meter()),'unsat')
        self.assertEqual(rule.check(raw+links[:-1],proof,Meter()),'sat')
        for c in [[],[True,-2],[-1,999]]:
            with self.assertRaises(ValueError):
                rule.check(raw+[c],proof,Meter())
        for limits in (replace(rule.packed.Limits(),work=100),replace(rule.packed.Limits(),storage=600)):
            with self.assertRaises(rule.packed.LimitReached):
                rule.check(raw,proof,Meter(limits=limits))
