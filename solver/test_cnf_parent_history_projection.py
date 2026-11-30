from io import BytesIO
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments import measure_cnf_parent_history_projection as bench

op, history, blocks, packed = bench.projection, bench.history, bench.blocks, bench.packed


class ParentHistoryProjectionTests(unittest.TestCase):
    def test_split_memberships_late_parent_and_long_neutral(self):
        # Checked additive histories may assign a surviving row new worlds.
        root = {(1,2):1,(3,4,5,6):1,(-1,3):15,(-6,):4,
                (-7,):10,(1,2,7):2,(3,4,5,6,7):8,(-6,7):8}
        four = bench.ordinary.four
        size = four.payload(root)
        _,delta,_ = four.advance(four.State(root,0,size,size),7,packed.Limits())
        steps = [delta]
        meter = packed.Meter()
        view = history.HistoryView(root,steps,range(1,7),meter)
        rows = op.ProjectionRows(view,1,4)
        original = dict(view.items())
        emitted = list(rows.items())
        # The joined positive parent appears exactly once. The long neutral
        # row has two masks in the inherited stream and no layout witness.
        self.assertEqual([(c,m) for c,m in emitted if c&1],[(5,3)])
        long = sum(view.code[n] for n in range(3,7))
        self.assertFalse(any(c==long for c,_ in emitted))
        self.assertEqual(sorted(t for c,t in op.NeutralRows(rows).items() if c==long),[1,8])
        canonical = BytesIO()
        n = history.write_blocks(original,1,canonical,packed.Meter())
        target = BytesIO(b'prefix')
        target.seek(6)
        self.assertEqual(op.write_worlds(rows,1,target,meter),n)
        self.assertEqual(target.getvalue(),b'prefix'+canonical.getvalue())
        canonical.seek(0)
        result = op.replay(rows,canonical)
        self.assertIn(long,set(blocks.clauses(result,3)))
        self.assertNotIn(long,set(blocks.clauses(result,1)))
        self.assertEqual(op.cofactor_counts(result),blocks.cofactor_counts(result,4,meter))

    def test_exhaustive_subsets_and_two_following_restrictions(self):
        clauses = [(1,),(-1,),(1,2),(1,-2,3),(-1,-2),(-1,3),(-2,3),(2,3,4,5),()]
        boundaries = list(product((-2,2),(-3,3),(-4,4),(-5,5)))
        for subset in range(512):
            root = {c:sum(1<<w for w in blocks.WORLDS if subset >> ((i+w)%9) & 1)
                    for i,c in enumerate(clauses)}
            root = {c:t for c,t in root.items() if t}
            meter = packed.Meter()
            view = history.HistoryView(root,[],range(1,6),meter)
            rows = op.ProjectionRows(view,1,4)
            buf = BytesIO()
            n = op.write_worlds(rows,1,buf,meter)
            buf.seek(0)
            relation = op.replay(rows,buf)
            self.assertEqual(n,relation.pairs)
            self.assertEqual(op.cofactor_counts(relation),blocks.cofactor_counts(relation,4,meter))
            for w in blocks.WORLDS:
                projected = list(blocks.clauses(relation,w))
                for boundary in boundaries:
                    witness = any(all(any(lit in (*boundary,x) for lit in c)
                                      for c,m in root.items() if m & (1<<w)) for x in (-1,1))
                    assignment = sum(view.code[abs(lit)] << (lit<0) for lit in boundary)
                    self.assertEqual(all(c & assignment for c in projected),witness)

    def test_sparse_two_word_pivot_and_large_right_ordinals(self):
        names = [101*i for i in range(1,63)]
        pivot,following = names[-2:]
        root = {(pivot,following):15,(pivot,-following):10}
        for i in range(132):
            mask = 1 + (i % 15)
            tail = tuple(names[j] for j in range(8) if i & (1<<j))
            root[(-pivot,*tail)] = mask
        meter = packed.Meter()
        v = history.HistoryView(root,[],names,meter)
        rows = op.ProjectionRows(v,v.code[pivot],v.code[following])
        reference = BytesIO()
        n = history.write_blocks(dict(v.items()),v.code[pivot],reference,meter)
        buf = BytesIO()
        self.assertEqual(op.write_worlds(rows,v.code[pivot],buf,meter),n)
        self.assertEqual(buf.getvalue(),reference.getvalue())
        buf.seek(0)
        checked = op.replay(rows,buf)
        self.assertEqual(checked.data.words,3)
        self.assertEqual(op.cofactor_counts(checked),blocks.cofactor_counts(checked,v.code[following],meter))

    def test_long_neutral_edits_share_bytes_and_change_semantics(self):
        results = []
        for added in ({},{(2,3,4,5):6}):
            m = packed.Meter()
            raw = {(1,-2):15,(-1,3):15}|added
            rows = op.ProjectionRows(history.HistoryView(raw,[],range(1,6),m),1,4)
            resident = m.live
            partial = rows.items()
            next(partial)
            partial.close()
            self.assertEqual(m.live,resident)
            buf = BytesIO()
            op.write_worlds(rows,1,buf,m)
            buf.seek(0)
            decoded = op.replay(rows,buf)
            results.append((buf.getvalue(),set(blocks.clauses(decoded,1)),op.cofactor_counts(decoded)))
        before,after = results
        self.assertEqual(before[0],after[0])
        self.assertEqual(after[1]-before[1],{4|16|64|256})
        self.assertEqual(after[2][0]['neutral_memberships'],[0,1,1,0])
        self.assertEqual(after[2][1]['neutral_memberships'],before[2][1]['neutral_memberships'])

    def test_stop_edit_and_empty_sides(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)
            (out/'certificates').mkdir()
            root = {(1,2):15,(-1,3):15}
            meter = packed.Meter(limits=packed.Limits(pairs=0))
            v = history.HistoryView(root,[],range(1,4),meter)
            rows = op.ProjectionRows(v,1)
            resident = meter.live
            with self.assertRaises(packed.LimitReached):
                bench.persist(out,op.write_worlds,rows,1,meter,{})
            self.assertEqual(meter.live,resident)
            self.assertEqual(list(out.rglob('*')),[out/'certificates'])
            for source in (root,{},{(1,):2},{(-1,):4},{():9}):
                m = packed.Meter()
                rows = op.ProjectionRows(history.HistoryView(source,[],[1,2,3],m),1)
                buf = BytesIO()
                n = op.write_worlds(rows,1,buf,m)
                self.assertEqual(n,int(source==root))
                buf.seek(0)
                self.assertEqual(op.replay(rows,buf).pairs,n)
                with self.assertRaises(ValueError):
                    op.replay(rows,BytesIO(buf.getvalue()[:-1]))
                if source==root:
                    wrong = bytearray(buf.getvalue())
                    wrong[-1] ^= 1
                    with self.assertRaises(ValueError):
                        op.replay(rows,BytesIO(wrong))
            with self.assertRaises(ValueError):
                op.ProjectionRows(v,1,1)
