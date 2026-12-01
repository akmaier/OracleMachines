from dataclasses import replace
from itertools import combinations, product
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_incident_positions as rule
from experiments import cnf_located_capacity as located
from experiments import measure_cnf_incident_positions as measure

Meter = rule.packed.Meter


class IncidentPositionTests(TestCase):
    def test_peeling_shrinks_the_certificate_and_the_repair_rejects_it(self):
        w,h,holes,_ = measure.old.old.geometry('edge',2,'short')
        source = measure.rectangles.generated(w,h,holes,197)
        meter = Meter()
        mode,answer = rule.decide(source,meter)
        self.assertEqual((mode,answer.verdict),('positions-peeled-private-deficit','unsat'))
        proof = answer.evidence
        self.assertEqual(len(proof['demands']),h-5)
        self.assertEqual(len(proof['groups']),h-6)
        self.assertEqual(sum(map(len,proof['demands'])),sum(map(len,proof['groups'])))
        self.assertEqual(rule.check(source,proof,Meter()),'unsat')
        w,h,holes,_ = measure.old.old.geometry('edge',2,'edit')
        repaired = measure.rectangles.generated(w,h,holes,197)
        with self.assertRaises(ValueError):
            rule.check(repaired,proof,Meter())
        self.assertEqual(rule.decide(repaired,Meter())[1].verdict,'sat')

    def test_signed_positions_and_anchor_recovery(self):
        raw = measure.rectangles.generated(3,5,[(1,0,1),(1,3,4)],919)
        matrix = measure.control_matrix(5,3,919)
        raw.append([80000001,-80000001])
        meter = Meter()
        demands,occurrences = rule.source_index(raw,meter)
        self.assertEqual(set(demands),{tuple(sorted(row)) for row in matrix})
        for demand,pos in demands.items():
            self.assertEqual(demand,tuple(sorted(raw[pos])))
        for v,positions in occurrences.items():
            self.assertTrue(all(-v in raw[i] for i in positions))
            self.assertEqual(list(rule.neighbors(raw,occurrences,v,meter)),
                             [-(c[0]+c[1]+v) for c in raw if len(c)==2 and -v in c])
        _,cols = rule.recover_columns(raw,sorted(demands),occurrences,meter)
        self.assertEqual({frozenset(c) for c in cols},{frozenset(c) for c in zip(*matrix)})

    def test_alias_proposal_needs_actual_signed_exclusions(self):
        rec = dict(family='alias',scale=2,variant='crossed',seed=801)
        w,h,holes,_ = measure.geometry(rec)
        raw = measure.rectangles.generated(w,h,holes,rec['seed'])
        self.assertEqual(measure.alias_capacity(measure.control_matrix(h,w,rec['seed']),raw),h-1)
        mode,proposal = rule.candidate(raw,Meter())
        self.assertEqual(mode,'indexed-pair-model')
        with self.assertRaises(ValueError):
            rule.check(raw,proposal,Meter())
        self.assertIsNone(rule.candidate(raw,Meter(),reuse=False))
        self.assertEqual(rule.decide(raw,Meter())[1].verdict,'unsat')
        # Exercise the live selection and rejection path on the larger alias.
        w,h,holes,_ = measure.geometry(dict(rec,scale=3))
        raw = measure.rectangles.generated(w,h,holes,rec['seed'])
        meter = Meter()
        try:
            self.assertNotEqual(rule.decide(raw,meter)[1].verdict,'sat')
        except rule.packed.LimitReached:
            pass
        self.assertEqual(meter.counts['rejected_position_candidate'],1)

    def test_refutations_against_all_two_column_missing_matching_patterns(self):
        kinds = [[],[(0,1)],[(0,1),(2,3)],[(0,2),(1,3)],[(0,3),(1,2)]]
        for a,b in product(kinds,repeat=2):
            h,w = 5,3
            holes = [(0,*p) for p in a]+[(1,*p) for p in b]
            raw = measure.rectangles.generated(w,h,holes,861)
            allowed = set(holes)
            sat = any(all(c!=d or (c,i,j) in allowed for (i,c),(j,d) in combinations(enumerate(assignment),2))
                      for assignment in product(range(w),repeat=h))
            for reuse in (True,False):
                prop = rule.candidate(raw,Meter(),reuse=reuse)
                if prop:
                    try:
                        actual = rule.check(raw,prop[1],Meter())
                    except ValueError:
                        continue
                    self.assertEqual(actual,'sat' if sat else 'unsat')

    def test_source_locators_reject_edits_positions_and_malformed_unused_clauses(self):
        raw = measure.rectangles.generated(3,4,[],51)
        _,core = rule.candidate(raw,Meter())
        locs = located.locate(raw,core,rule.source_index(raw,Meter()),Meter())
        with patch.object(rule,'candidate',side_effect=AssertionError):
            self.assertEqual(located.check(raw,core,locs,Meter()),'unsat')
            self.assertEqual(rule.check(raw,core,Meter()),'unsat')
        for bad in [locs[:-1],locs+[0],[True,*locs[1:]],[-1,*locs[1:]],
                    [len(raw),*locs[1:]],[locs[1],locs[0],*locs[2:]]]:
            with self.assertRaises(ValueError):
                located.check(raw,core,bad,Meter())
        edited = list(raw)
        edited[locs[-1]] = [-12345678,12345678]
        with self.assertRaises(ValueError):
            located.check(edited,core,locs,Meter())
        with self.assertRaises(ValueError):
            rule.check(edited,core,Meter())
        with self.assertRaises(ValueError):
            located.check([*raw,[False]],core,locs,Meter())
        duplicated = [list(c)+c[:1] for c in raw]
        self.assertEqual(located.check(duplicated,core,locs,Meter()),'unsat')

    def test_position_obligations_handle_complements_without_source_edges(self):
        core = dict(format=located.FORMAT,demands=[[-1],[1]],groups=[[-1,1]])
        raw = [[1],[-1]]
        self.assertEqual(located.check(raw,core,[1,0],Meter()),'unsat')
        for bad in [dict(core,groups=[[-2,1]]),dict(core,demands=[[1],[1]]),dict(core,groups=[[1],[-1]])]:
            with self.assertRaises(ValueError):
                located.check(raw,bad,[1,0],Meter())

    def test_index_storage_and_work_are_bounded(self):
        source = measure.rectangles.generated(5,8,[],35)
        self.assertIsNone(rule.source_index(source,Meter(limits=replace(rule.packed.Limits(),storage=513))))
        with self.assertRaises(rule.packed.LimitReached):
            rule.source_index(source,Meter(limits=replace(rule.packed.Limits(),work=15)))
        with self.assertRaises(ValueError):
            rule.source_index([[0,1]],Meter())
