from dataclasses import replace
from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_pair_deficits as rule
from experiments import measure_cnf_pair_deficits as measure

Meter = rule.packed.Meter


class PairDeficitTests(TestCase):
    def test_archived_obstruction_and_repair_share_a_signed_matrix(self):
        opts = dict(family='slack',height=56,blocks=12,order='shuffled',seed=2026120912)
        raw = measure.old.control_source(dict(opts,repair=False))
        repaired = measure.old.control_source(dict(opts,repair=True))
        mode,answer = rule.decide(raw,Meter())
        self.assertEqual((mode,answer.verdict),('pair-deficits','unsat'))
        for source,expected,costs in [(raw,'unsat',[1,1]),(repaired,'sat',[0,1])]:
            with patch.object(rule.prior,'anchor_coordinates',side_effect=AssertionError):
                stats = {}
                verdict,p = rule.classify(source,answer.evidence,Meter(),stats=stats)
            self.assertEqual(verdict,expected)
            self.assertEqual(sorted(stats['root_costs']),costs)
            self.assertEqual(stats['slack'],1)
            if p is not None:
                matrix = answer.evidence['matrix']
                true = {v if p[r]==j else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
                self.assertTrue(all(any(v in true for v in c) for c in source))

    def test_random_cost_networks_match_exhaustive_assignments(self):
        rng = Random(213444)
        for n in range(1,7):
            for _ in range(18):
                domains = {v:range(rng.randrange(2,5)) for v in range(n)}
                graph = {v:set() for v in domains}
                constraints = {}
                for i,j in combinations(domains,2):
                    conflicts = {(a,b) for a in list(domains[i])[:-1] for b in list(domains[j])[:-1]
                                 if rng.randrange(5)==0}
                    if conflicts:
                        graph[i].add(j)
                        graph[j].add(i)
                        constraints[i,j] = conflicts
                def valid(d):
                    return all((d[i],d[j]) not in forbidden for (i,j),forbidden in constraints.items())
                def cost(d):
                    return sum(d[v]==len(domains[v])-1 for v in domains)
                best = min(cost(d) for d in product(*domains.values()) if valid(d))
                for reuse in (True,False):
                    roots,digits = rule.minimum_deficit(domains,graph,constraints,Meter(),reuse=reuse)
                    self.assertTrue(valid(digits))
                    self.assertEqual((sum(roots),cost(digits)),(best,best))

    def test_identical_disconnected_cost_tables_are_reused(self):
        domains = {i:range(3) for i in range(6)}
        edges = [*combinations(range(3),2),*combinations(range(3,6),2)]
        graph = {i:set() for i in domains}
        for a,b in edges:
            graph[a].add(b)
            graph[b].add(a)
        conflicts = {e:{(0,0),(1,1)} for e in edges}
        cached,fresh = Meter(),Meter()
        fast = rule.minimum_deficit(domains,graph,conflicts,cached)
        self.assertEqual(fast,rule.minimum_deficit(domains,graph,conflicts,fresh,reuse=False))
        self.assertEqual(fast[0],[1,1])
        self.assertEqual(cached.counts['reuse_deficit_table'],3)
        self.assertLess(cached.counts['build_deficit_table'],fresh.counts['build_deficit_table'])

    def test_connecting_an_edge_or_sharing_a_vertex_changes_what_can_be_added(self):
        for kind,n_roots,minimum in [('bridge',1,2),('overlap',2,2),('three',3,3),('mixed',2,2)]:
            rec = dict(kind=kind,height=56,seed=931,repair=False)
            source = measure.control_source(rec)
            w,h,_,_,parts = measure.geometry(rec)
            matrix = measure.old.old.old.control_matrix(h,w,rec['seed'])
            stats = {}
            verdict,_ = rule.classify(source,dict(format=rule.FORMAT,matrix=matrix),Meter(),stats=stats)
            self.assertEqual(verdict,'unsat')
            self.assertEqual((len(stats['root_costs']),sum(stats['root_costs'])),(n_roots,minimum))
            self.assertEqual(measure.reference(source,matrix,parts)['minimum'],minimum)

    def test_large_bag_streams_digits_and_recovers_raw_model(self):
        rec = dict(kind='six-clique',height=48,seed=543,repair=True)
        raw = measure.control_source(rec)
        mode,answer = rule.decide(raw,Meter())
        stats = {}
        self.assertEqual(mode,'pair-deficits')
        self.assertEqual(rule.classify(raw,answer.evidence,Meter(),resources=False,stats=stats)[0],'sat')
        self.assertEqual((stats['streamed'],stats['max_separator_states']),(True,1024))
        self.assertEqual(sorted(stats['root_costs']),[2,3])

    def test_partial_matchings_against_exhaustive_assignments(self):
        rng = Random(73125)
        for n in range(3,8):
            for _ in range(12):
                palette = {i:rng.sample(range(3),rng.randint(1,3)) for i in range(n)}
                domains = {i:range(len(p)+1) for i,p in palette.items()}
                graph = {i:set() for i in domains}
                constraints = {}
                for color in range(3):
                    owners = [i for i in palette if color in palette[i]]
                    pairs = list(combinations(owners,2))
                    if pairs and rng.randrange(2):
                        pairs.pop(rng.randrange(len(pairs)))
                    for i,j in pairs:
                        constraints.setdefault((i,j),set()).add((palette[i].index(color),palette[j].index(color)))
                        graph[i].add(j)
                        graph[j].add(i)
                expected = min(sum(d[i]==len(palette[i]) for i in domains) for d in product(*domains.values())
                               if all((d[i],d[j]) not in bad for (i,j),bad in constraints.items()))
                roots,d = rule.match_deficit(domains,graph,constraints,Meter())
                self.assertEqual(sum(roots),expected)
                self.assertEqual(sum(d[i]==len(palette[i]) for i in domains),expected)
                self.assertTrue(all((d[i],d[j]) not in bad for (i,j),bad in constraints.items()))

    def test_swapping_one_edge_destroys_global_color_alignment(self):
        for kind,n_resources in [('seven-clique',6),('twisted',None)]:
            rec = dict(kind=kind,height=50,seed=625,repair=True)
            raw = measure.control_source(rec)
            w,h,_,_,_ = measure.geometry(rec)
            matrix = measure.old.old.old.control_matrix(h,w,rec['seed'])
            meter = Meter()
            lower,links = rule.prior.relations(raw,matrix,meter)
            blocks = rule.prior.prior.components(lower,meter)
            domains,_,graph,bad = rule.private_choices(lower,links,blocks,meter)
            result = rule.match_deficit(domains,graph,bad,meter)
            if n_resources is None:
                self.assertIsNone(result)
            else:
                self.assertEqual(meter.counts['exclusive_resources'],n_resources)
                self.assertEqual(sorted(result[0]),[3,4])

    def test_pivot_omission_and_filtered_double_resources_match_the_global_optimum(self):
        for repair,expected in [(False,[3,3]),(True,[2,3])]:
            rec = dict(kind='twice-twisted',height=52,seed=7863,repair=repair)
            raw = measure.control_source(rec)
            _,answer = rule.decide(raw,Meter())
            stats = {}
            verdict,_ = rule.classify(raw,answer.evidence,Meter(),stats=stats)
            self.assertEqual(verdict,'sat' if repair else 'unsat')
            self.assertEqual(sorted(stats['root_costs']),expected)
            self.assertEqual((stats['pivots'],stats['pivot_values']),(2,8))
            w,h,_,_,parts = measure.geometry(rec)
            ref = measure.reference(raw,measure.old.old.old.control_matrix(h,w,rec['seed']),parts)
            self.assertEqual(ref['minimum'],sum(expected))
            self.assertEqual('placement' in ref,repair)

    def test_missing_singleton_placement_never_proves_sat(self):
        w,h = 6,7
        matrix = [[1+r*w+j for j in range(w)] for r in range(h)]
        raw = matrix+[
            [-matrix[a][j],-matrix[b][j]] for j in range(w) for a,b in combinations(range(h),2)
            if (a,b)!=((0,1) if j<3 else (2,3))]
        links = [[-matrix[4][k],-matrix[r][j]] for r,cols in [(0,range(3)),(2,range(3,6))]
                 for j in cols for k in range(w) if k!=j]
        proof = dict(format=rule.FORMAT,matrix=matrix)
        meter,stats = Meter(),{}
        self.assertEqual(rule.classify(raw+links,proof,meter,stats=stats),('unsat',None))
        self.assertEqual(sum(stats['root_costs']),0)
        self.assertEqual(meter.counts['deficit_lift_fallback'],1)
        self.assertEqual(rule.check(raw+links[:-1],proof,Meter()),'sat')

    def test_source_and_resource_limits(self):
        rec = dict(kind='separate',height=32,seed=804,repair=True)
        source = measure.control_source(rec)
        _,answer = rule.decide(source,Meter())
        for clause in [[],[True,1],[0,2],[999999,2]]:
            with self.assertRaises(ValueError):
                rule.check(source+[clause],answer.evidence,Meter())
        with self.assertRaises(ValueError):
            rule.check(source,dict(answer.evidence,minimum=0),Meter())
        for limits in [replace(rule.packed.Limits(),work=100),replace(rule.packed.Limits(),storage=600)]:
            with self.assertRaises(rule.packed.LimitReached):
                rule.check(source,answer.evidence,Meter(limits=limits))
