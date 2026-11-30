from io import BytesIO
from itertools import product
import unittest
from unittest.mock import patch

from experiments import measure_cnf_parent_containment as panel

engine, history, blocks, packed = panel.containment,panel.history,panel.blocks,panel.packed


def ordinary_filter(raw, pivot, gap):
    result = {}
    for row,original in raw.items():
        sign = next((lit for lit in row if abs(lit)==pivot),None)
        mask = original
        if sign:
            for shorter,tag in raw.items():
                if sign in shorter and (gap is None or len(row)-len(shorter)<=gap) and set(shorter)<set(row):
                    mask &= ~tag
        if mask:
            result[row] = mask
    return result


class ParentContainmentTests(unittest.TestCase):
    def test_exhaustive_parent_subsets_and_boundary_truth(self):
        rows = [(1,),(-1,),(1,2,3),(1,2,3,4),(-1,-3),(-1,-3,4),(-2,),(2,3),()]
        boundaries = list(product((-2,2),(-3,3),(-4,4)))
        for subset in range(1 << len(rows)):
            masks = {r:sum(1 << w for w in blocks.WORLDS if subset >> ((i+w)%len(rows)) & 1)
                     for i,r in enumerate(rows)}
            raw = {r:m for r,m in masks.items() if m}
            for gap in (2,None):
                meter = packed.Meter()
                view = history.HistoryView(raw,[],[1,2,3,4],meter)
                bank = engine.ContainedParents(view,1,gap)
                cold = engine.ContainedParents(view,1,gap,checking=True)
                expected = {tuple(sorted(r)):m for r,m in ordinary_filter(raw,1,gap).items()}
                for inputs in (bank,cold):
                    self.assertEqual(panel.prior.unpack(inputs,view.code),expected)
                stream = BytesIO()
                count = history.write_blocks(bank,1,stream,meter)
                stream.seek(0)
                with patch.object(blocks,'discovery_rows',side_effect=AssertionError):
                    result = blocks.project(cold,1,3,meter,certificate=stream)
                self.assertEqual(result.pairs,count)
                for w in blocks.WORLDS:
                    clauses = list(blocks.clauses(result,w))
                    for lits in boundaries:
                        truth = any(all(any(v in (*lits,x) for v in row) for row,m in raw.items()
                                        if m & (1 << w)) for x in (1,-1))
                        boundary = sum(view.code[abs(v)] << (v<0) for v in lits)
                        self.assertEqual(all(c & boundary for c in clauses),truth)

    def test_distant_witnesses_and_suppressed_intermediate(self):
        raw = {(1,):1,(1,2,3):3,(1,2,3,4,5):15,(1,6,7,8):15,(-1,6,7,8):15,():2}
        view = history.HistoryView(raw,[],range(1,9),packed.Meter())
        for checking in (False,True):
            narrow = panel.prior.unpack(engine.ContainedParents(view,1,2,checking=checking),view.code)
            full = panel.prior.unpack(engine.ContainedParents(view,1,checking=checking),view.code)
            self.assertEqual(narrow[(1,2,3)],2)
            self.assertEqual(narrow[(1,2,3,4,5)],12)
            self.assertEqual((narrow[(1,6,7,8)],full[(1,6,7,8)]),(15,14))
            self.assertEqual(full[(-1,6,7,8)],15)
            self.assertEqual(full[()],2)

    def test_ordinal_word_boundaries_sparse_high_pivot_and_cancel(self):
        names = [i*101 for i in range(1,63)]
        pivot = names[-1]
        raw = {tuple([pivot]+[names[j] for j in range(8) if i & (1<<j)]):1+(i%15)
               for i in range(1,132)}
        raw[(-pivot,)] = 13
        for gap in (2,None):
            expected = {tuple(sorted(r)):m for r,m in ordinary_filter(raw,pivot,gap).items()}
            for checking in (False,True):
                meter = packed.Meter()
                view = history.HistoryView(raw,[],names,meter)
                bank = engine.ContainedParents(view,view.code[pivot],gap,checking=checking)
                baseline = meter.live
                rows = bank.items()
                next(rows)
                rows.close()
                self.assertEqual(meter.live,baseline)
                self.assertEqual(panel.prior.unpack(bank,view.code),expected)
                self.assertEqual(meter.live,baseline)

    def test_edited_masks_budget_and_deterministic_choice(self):
        self.assertEqual([panel.method('budgeted',w,100) for w in (49,50,99)],['minimal','one','one'])
        with self.assertRaises(ValueError):
            panel.method('invalid',1,100)
        raw = {(1,2):15,(1,2,3,4):5,(-1,3):15}
        for gap in (2,None):
            meter = packed.Meter()
            view = history.HistoryView(raw,[],[1,2,3,4],meter)
            stream = BytesIO()
            history.write_blocks(engine.ContainedParents(view,1,gap),1,stream,meter)
            for body in (stream.getvalue()[:-1],stream.getvalue()+b'x',
                         stream.getvalue()[:6]+b'\xff'+stream.getvalue()[7:]):
                with self.assertRaises(ValueError):
                    blocks.project(engine.ContainedParents(view,1,gap,checking=True),1,3,meter,
                                   certificate=BytesIO(body))
            changed = history.HistoryView({**raw,(1,2):3},[],[1,2,3,4],meter)
            with self.assertRaises(ValueError):
                blocks.project(engine.ContainedParents(changed,1,gap,checking=True),1,3,meter,
                               certificate=BytesIO(stream.getvalue()))
            for checking in (False,True):
                low = packed.Meter(limits=packed.Limits(pairs=0))
                bad = history.HistoryView(raw,[],[1,2,3,4],low)
                bank = engine.ContainedParents(bad,1,gap,checking=checking)
                resident = low.live
                with self.assertRaises(packed.LimitReached):
                    if checking:
                        blocks.project(bank,1,3,low,certificate=BytesIO(stream.getvalue()))
                    else:
                        history.write_blocks(bank,1,BytesIO(),low)
                self.assertEqual(low.live,resident)
