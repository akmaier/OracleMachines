from io import BytesIO
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import cnf_streamed_parent_history as history
from experiments import measure_cnf_streamed_parent_history as panel

blocks = history.blocks
packed = history.packed


class StreamedParentTests(unittest.TestCase):
    def test_overlap_later_pivots_and_empty_clause(self):
        root = {(1,):3,(2,7):4,(7,):1,():1}
        steps = [dict(pivot=1,adds=[[2],[2,7],[8,-2,9]]),
                 dict(pivot=2,adds=[[4],[8,7],[4,9]])]
        for extra in ({},{(1,i):8 for i in range(10,25)}):
            # Exercise both a root driver and a delta driver, with the same live rows.
            first = [dict(steps[0],adds=steps[0]['adds']+[[1,2,i] for i in range(10,16)]),steps[1]]
            view = history.HistoryView(root|extra,first,[7,9],packed.Meter())
            self.assertEqual(view.driver,0 if extra else 1)
            expected = {():7,(7,):11,(9,):4}
            resident = view.meter.live
            for _ in range(2):
                self.assertEqual(panel.unpack(view,view.code),expected)
                self.assertEqual(view.meter.live,resident)
            reader = view.items()
            next(reader)
            reader.close()
            self.assertEqual(view.meter.live,resident)

    def test_sparse_dead_names_and_two_words(self):
        names = range(1,10001)
        view = history.HistoryView({(-9999,):7},[],names,packed.Meter())
        self.assertEqual(set(view.code),{1,9999})
        self.assertEqual(panel.unpack(view,view.code),{(-9999,):7})
        with self.assertRaises(packed.LimitReached):
            history.HistoryView({(n,):1 for n in range(1,64)},[],names,packed.Meter())
        with self.assertRaises(ValueError):
            history.HistoryView({(10001,):1},[],names,packed.Meter())
        wide = history.HistoryView({(61,62):15,(-61,):6,(61,):4},[],range(1,63),packed.Meter())
        bit = wide.code[61]
        self.assertEqual(wide.words,2)
        for check in (True,False):
            reduced = history.ParentSubclauses(wide,bit,checking=check)
            self.assertEqual(panel.unpack(reduced,wide.code),{(61,62):11,(-61,):6,(61,):4})
        # With no intermediate parent, a two-literal gap survives this filter.
        gap = history.HistoryView({(1,):3,(1,2,3):15},[],[1,2,3],packed.Meter())
        self.assertEqual(panel.unpack(history.ParentSubclauses(gap,1),gap.code),
                         {(1,):3,(1,2,3):15})

    def test_all_template_subsets_project_every_boundary_assignment(self):
        rows = [(1,),(-1,),(1,2),(1,2,3),(-1,-2),(-1,-2,3),(-3,),(2,3),()]
        for subset in range(1 << len(rows)):
            raw = {r:sum(1 << w for w in blocks.WORLDS if subset >> ((i+w)%len(rows)) & 1)
                   for i,r in enumerate(rows)}
            raw = {r:m for r,m in raw.items() if m}
            view = history.HistoryView(raw,[],[1,2,3],packed.Meter())
            parents = history.ParentSubclauses(view,1)
            stream = BytesIO()
            count = history.write_blocks(parents,1,stream,view.meter)
            stream.seek(0)
            with patch.object(blocks,'discovery_rows',side_effect=AssertionError):
                checked = blocks.project(history.ParentSubclauses(view,1,checking=True),1,3,
                                         view.meter,certificate=stream)
            self.assertEqual(checked.pairs,count)
            for w in blocks.WORLDS:
                projected = list(blocks.clauses(checked,w))
                for a,b in product((-2,2),(-3,3)):
                    truth = any(all(any(v in (x,a,b) for v in row)
                                    for row,mask in raw.items() if mask & (1 << w)) for x in (-1,1))
                    assignment = (4 << (a<0)) | (16 << (b<0))
                    self.assertEqual(all(c & assignment for c in projected),truth)

    def test_publication_stops_and_cold_edits(self):
        raw = {(1,2):15,(-1,3):15}
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out/'certificates').mkdir()
            meter = packed.Meter(limits=packed.Limits(pairs=0))
            bank = history.HistoryView(raw,[],[1,2,3],meter)
            resident = meter.live
            with self.assertRaises(packed.LimitReached):
                panel.acquire(out,bank,1,meter,'writer')
            self.assertEqual(meter.live,resident)
            self.assertEqual(list(out.rglob('*')),[out/'certificates'])
            meter = packed.Meter()
            bank = history.HistoryView(raw,[],[1,2,3],meter)
            first = panel.acquire(out,bank,1,meter,'writer')
            second = panel.acquire(out,bank,1,meter,'view')
            self.assertEqual(first,second)
            wire = Path(first[1]['path']).read_bytes()
            for damaged in (wire[:-1],wire+b'x',wire[:-1]+bytes([wire[-1]^1])):
                with self.assertRaises(ValueError):
                    blocks.project(bank,1,3,meter,certificate=BytesIO(damaged))
            edited = history.HistoryView({**raw,(2,3):2},[],[1,2,3],meter)
            with self.assertRaises(ValueError):
                blocks.project(edited,1,3,meter,certificate=BytesIO(wire))
