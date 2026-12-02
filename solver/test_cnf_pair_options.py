from itertools import combinations, product
from random import Random
from unittest import TestCase
from unittest.mock import patch

from experiments import cnf_pair_options as rule
from experiments import measure_cnf_pair_options as measure

Meter = rule.packed.Meter


class PairOptionTests(TestCase):
    def test_coloring_bound_against_every_subset(self):
        rng = Random(251202)
        for n in range(1,12):
            for _ in range(7):
                neighbors = [0]*n
                for a,b in combinations(range(n),2):
                    if rng.randrange(3):
                        neighbors[a] |= 1 << b
                        neighbors[b] |= 1 << a
                best = rule.maximum_sharing(neighbors,Meter())
                def clique(mask):
                    return all(mask & ~(neighbors[i] | (1 << i)) == 0 for i in range(n) if mask & (1 << i))
                self.assertTrue(clique(best))
                self.assertEqual(best.bit_count(),max(m.bit_count() for m in range(1 << n) if clique(m)))
        # Every color occurs several times, including positions in a second word.
        neighbors = [sum(1 << j for j in range(80) if j%5!=i%5) for i in range(80)]
        self.assertEqual(rule.maximum_sharing(neighbors,Meter()).bit_count(),5)

    def test_both_ends_of_one_link_belong_to_two_pairs(self):
        lower = [[0,1,1,0,0,0],[0,0,0,0,8,8],[0]*6]
        link = [((0,0),(1,3))]
        stats = {}
        options,graph = rule.option_graph(lower,link,Meter(),stats)
        self.assertEqual(len(options),4)
        self.assertEqual(stats['largest_link_product'],4)
        self.assertEqual(graph,[0]*4)
        _,separate = rule.option_graph(lower,[],Meter())
        self.assertEqual(rule.maximum_sharing(separate,Meter()).bit_count(),2)

    def test_three_rows_in_a_column_use_general_packing(self):
        matrix = [[1+3*r+j for j in range(3)] for r in range(5)]
        holes = {(0,0,1),(0,0,2),(0,1,2)}
        raw = matrix+[[-c[a],-c[b]] for j,c in enumerate(zip(*matrix))
                      for a,b in combinations(range(5),2) if (j,a,b) not in holes]
        proof = dict(format=rule.FORMAT,matrix=matrix)
        lower,links = rule.slots.relations(raw,matrix,Meter())
        self.assertIsNone(rule.option_graph(lower,links,Meter()))
        verdict,placement = rule.classify(raw,proof,Meter())
        self.assertEqual(verdict,'sat')
        measure.verify_model(raw,matrix,placement)

    def test_signed_small_formulas_by_complete_placement_enumeration(self):
        rng = Random(20261202)
        for t in range(42):
            h,w = 5+(t%2),3
            matrix = [[(-1 if rng.randrange(2) else 1)*(1+r*w+j) for j in range(w)] for r in range(h)]
            raw = [row.copy() for row in matrix]
            for j,col in enumerate(zip(*matrix)):
                for a,b in combinations(range(h),2):
                    # Bipartite columns have no triangles but rows can have several partners.
                    if a%2==b%2 or rng.randrange(3)==0:
                        raw.append([-col[a],-col[b]])
            for _ in range(12):
                a,b = rng.sample(range(h),2)
                j,k = rng.sample(range(w),2)
                raw.append([-matrix[a][j],-matrix[b][k]])
            raw.extend([raw[-1][::-1],[-matrix[0][0],-matrix[0][1]],[10000,-10000]])
            rng.shuffle(raw)
            proof = dict(format=rule.FORMAT,matrix=matrix)
            def valid(cols):
                model = {v if cols[r]==j else -v for r,row in enumerate(matrix) for j,v in enumerate(row)}
                model.add(-10000)  # Assign the independent variable used in the tautology.
                return all(any(x in model for x in clause) for clause in raw)
            expected = any(valid(cols) for cols in product(range(w),repeat=h))
            verdict,placement = rule.classify(raw,proof,Meter())
            self.assertEqual(verdict,'sat' if expected else 'unsat')
            if placement is not None:
                self.assertTrue(valid(placement))

    def test_ambiguous_ballots_avoid_second_raw_anchor_scan(self):
        for h,edit in ((64,'neutral'),(66,'short')):
            rec=next(x for x in measure.parent.controls() if x['family']=='two-four' and x['topology']=='ring'
                     and x['height']==h and x['order']=='shuffled' and x['edit']==edit)
            raw=measure.parent.control_source(rec)
            with patch.object(rule.slots.linked,'anchor_coordinates',side_effect=AssertionError):
                row,proof=measure.trial(raw,'unsat',rule.packed.Limits())
            self.assertGreater(row['weak_ballot_work'],0)
            self.assertEqual((row['verdict'],rule.check(raw,proof,Meter())),('unsat','unsat'))

    def test_signed_reference_distinguishes_critical_and_neutral_deletions(self):
        for kind in ('row','link'):
            cases=[r for r in measure.controls() if r['kind']==kind and r['family']=='two-three'
                   and r['topology']=='ring' and r['height']==64 and r['order']=='column-major']
            for rec in cases:
                raw=measure.control_source(rec)
                matrix=measure.parent.positions.control_matrix(64,58,rec['seed'])
                ref=measure.reference(raw,matrix)
                expected='sat' if rec['edit']=='repair' else 'unsat'
                row,proof=measure.trial(raw,expected,rule.packed.Limits())
                stats={}
                verdict,placement=rule.classify(raw,proof,Meter(),stats=stats)
                self.assertEqual((row['verdict'],verdict),(expected,expected))
                self.assertEqual((stats['maximum'],stats['required']),(ref['maximum'],6))
                self.assertGreaterEqual(ref['without_row_capacity' if kind=='row' else 'single_link_target'],6)
                if placement is not None:
                    measure.verify_model(raw,proof['matrix'],placement)

    def test_failed_singleton_extension_falls_back_to_an_exact_model(self):
        matrix = [[1+3*r+j for j in range(3)] for r in range(4)]
        raw = matrix+[[-c[a],-c[b]] for j,c in enumerate(zip(*matrix))
                      for a,b in combinations(range(4),2) if (j,a,b)!=(0,0,1)]
        raw.extend([[-matrix[2][1],-matrix[0][2]],[-matrix[2][2],-matrix[0][1]]])
        proof = dict(format=rule.FORMAT,matrix=matrix)
        with patch.object(rule.slots.linked,'linked_packing',wraps=rule.slots.linked.linked_packing) as general:
            verdict,placement=rule.classify(raw,proof,Meter())
        general.assert_called_once()
        self.assertEqual(verdict,'sat')
        measure.verify_model(raw,matrix,placement)

    def test_retrieval_rechecks_source_and_skips_a_wrong_candidate(self):
        saved=measure.bank.CoordinateBank()
        h,w=4,3
        target=[[1+r*w+j for j in range(w)] for r in range(h)]
        wrong=[row.copy() for row in target]
        wrong[1][0]=-wrong[1][0]
        raw=target+[[-c[a],-c[b]] for c in zip(*target) for a,b in combinations(range(h),2)]
        key=measure.bank.row_key(target[0],Meter())
        saved.proofs=[dict(format=rule.FORMAT,matrix=matrix) for matrix in (wrong,target)]
        saved.rows[key]=[0,1]
        saved.words+=sum(map(rule.evidence_words,saved.proofs))+16
        hit,_=saved.probe(raw,rule.packed.Limits())
        self.assertEqual(hit,(1,'unsat',None))
        # Deleting one binary clause admits a shared row pair with the very same template.
        hit,_=saved.probe(raw[:-1],rule.packed.Limits())
        self.assertEqual(hit[:2],(1,'sat'))
        measure.verify_model(raw[:-1],target,hit[2])
        self.assertIsNone(saved.probe([[201,202,203]],rule.packed.Limits())[0])
