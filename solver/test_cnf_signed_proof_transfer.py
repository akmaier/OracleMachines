from itertools import combinations, product
from random import Random
import unittest

from experiments import cnf_signed_proof_transfer as op
from experiments import measure_cnf_signed_proof_transfer as run


def encoded_grid(height, width, seed):
    rng = Random(seed)
    names = rng.sample(range(11, 10000), height * width)
    signed = [n if rng.getrandbits(1) else -n for n in names]
    rows = [signed[i:i+width] for i in range(0,len(signed),width)]
    clauses = [r.copy() for r in rows]
    clauses.extend([-a,-b] for column in zip(*rows) for a,b in combinations(column,2))
    for row in clauses:
        rng.shuffle(row)
    rng.shuffle(clauses)
    return rows, clauses


class SignedTransferTests(unittest.TestCase):
    def test_signed_rectangles_and_both_verdicts(self):
        for height in (1,2,3,4,6,11):
            for width in (3,4,5,9):
                _, source = encoded_grid(height,width,100*height+width)
                m = run.packed.Meter()
                matrix = op.rectangle(source,m)
                self.assertEqual((len(matrix),len(matrix[0])),(height,width))
                proof = op.rectangle_evidence(matrix)
                self.assertEqual(op.check_evidence(source,proof,m),'unsat' if height>width else 'sat')
                # Permuting the variables and flipping their polarity transports
                # the entire signed source and both kinds of evidence.
                _, other = encoded_grid(height,width,7775+height+width)
                target = op.rectangle(other,m)
                mapping = op.rectangle_map(matrix,target)
                actual = {tuple(sorted(op.moved_literal(l,mapping) for l in c)) for c in source}
                self.assertEqual(actual,{tuple(sorted(c)) for c in other})
                if height>width:
                    moved = op.transport_core(proof,mapping)
                else:
                    moved = op.move_answer(op.prior.Answer('sat',proof),mapping)
                self.assertEqual(op.check_evidence(other,moved,m),op.check_evidence(source,proof,m))

    def test_one_missing_exclusion_creates_a_real_witness(self):
        rows, source = encoded_grid(4,3,17)
        m = run.packed.Meter()
        core = op.rectangle_evidence(op.rectangle(source,m))
        for i, clause in enumerate(source):
            if len(clause)!=2:
                continue
            edited = source[:i]+source[i+1:]
            self.assertIsNone(op.rectangle(edited,m))
            with self.assertRaises(ValueError):
                op.check_evidence(edited,core,m)
            # Both incident demands take this resource. Give the other two
            # demands the two remaining resources.
            chosen = {-l for l in clause}
            free = [j for j in range(3) if not any(row[j] in chosen for row in rows)]
            for row in rows:
                if chosen.isdisjoint(row):
                    chosen.add(row[free.pop()])
            values = {abs(l): ((l>0)==(l in chosen)) for row in rows for l in row}
            self.assertTrue(all(any(values[abs(l)]==(l>0) for l in c) for c in edited))
        for extra in ([rows[0][0]], [rows[0][0],rows[1][1]], [44444,-44444]):
            self.assertIsNone(op.rectangle(source+[extra],m))
        self.assertIsNotNone(op.rectangle(source+[source[0],[rows[0][0],-rows[0][0]]],m))

    def test_mixed_sources_require_checking_the_full_query(self):
        _, small = encoded_grid(2,3,99)
        _, full = encoded_grid(4,3,47)
        fresh = [[1000001,1000002],[-1000001,-1000002]]
        for source, expected in ((small+fresh,'sat'), (full+fresh,'unsat')):
            m = run.packed.Meter()
            self.assertIsNone(op.rectangle(source,m))
            mode, candidate, _ = run.route(source,'source-policy',None,m)
            self.assertEqual(mode,expected)
            self.assertEqual(run.verify_payload(source,candidate,m),expected)
        bad_model = op.rectangle_evidence(op.rectangle(small,run.packed.Meter()))
        with self.assertRaises(ValueError):
            op.check_evidence(small+fresh,bad_model,run.packed.Meter())

    def test_small_source_search_exhaustive_and_bounds(self):
        literals = (3,71)
        clauses = [tuple(n*s for n,s in zip(literals,signs) if s) for signs in product((-1,0,1),repeat=2)]
        worlds = [{a,b} for a in (3,-3) for b in (71,-71)]
        for mask in range(1<<len(clauses)):
            source = [c for i,c in enumerate(clauses) if mask & (1<<i)] + [(3,-3),(71,-71)]
            m = run.packed.Meter()
            engine = op.prior.CellSolver(source,m)
            for facts in clauses:
                known = any(set(facts)<=w and all(w.intersection(c) for c in source) for w in worlds)
                answer = op.solve_cell(engine,facts,2,m)
                self.assertEqual(answer.verdict,'sat' if known else 'unsat')
                run.check_conditional(source,answer,facts,m)
        m = run.packed.Meter()
        source = [[1,2],[1,-2],[-1,2],[-1,-2]]
        engine = op.prior.CellSolver(source,m)
        self.assertEqual(op.solve_cell(engine,[],0,m).verdict,'open')
        for facts,depth in (([42],1),([True],1),([1,-1],1),([],17)):
            with self.assertRaises(ValueError):
                op.solve_cell(engine,facts,depth,m)
        tiny = run.packed.Meter(limits=run.packed.Limits(work=20))
        with self.assertRaises(run.packed.LimitReached):
            op.rectangle(source,tiny)

    def test_transported_conflict_trees_recheck_on_every_image(self):
        blocks = [[101,222,339],[11,47,91],[1021,1899,6301],[7765,8777,9997]]
        source = [list(r) for r in blocks]
        source += [[-a,-b] for r in blocks for a,b in combinations(r,2)]
        source += [[-a,-b] for col in zip(*blocks) for a,b in combinations(col,2)]
        axes = blocks[0]
        m = run.packed.Meter()
        groups,actions = op.column_maps(source,axes,[1,2,4],m)
        self.assertEqual(groups,[[1,2,4]])
        engine = op.prior.CellSolver(source,m)
        answer = op.solve_cell(engine,op.cell_facts(axes,1),8,m)
        self.assertEqual(answer.verdict,'unsat')
        run.expand(source,answer,groups[0],actions,axes,m)
        with self.assertRaises(ValueError):
            run.expand(source,op.prior.Answer('unsat',[0]),groups[0],actions,axes,m)
        # The edit distinguishes one column and splits the verified orbit.
        marked = source + [[-blocks[1][0]]]
        groups,_ = op.column_maps(marked,axes,[1,2,4],m)
        self.assertEqual(groups,[[1],[2,4]])


if __name__ == '__main__':
    unittest.main()
