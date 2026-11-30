from io import BytesIO
from itertools import product
import unittest
from unittest.mock import patch

from experiments import cnf_parent_blocks as blocks
from experiments import cnf_packed_branch_projection as packed


def wire(relation):
    stream = BytesIO()
    relation.write(stream,packed.Meter())
    return stream.getvalue()


def satisfies(clauses, assignment):
    return all(c & assignment for c in clauses)


class ParentBlockTests(unittest.TestCase):
    def test_all_two_variable_cnfs_in_four_worlds(self):
        possible = [a|b for a,b in product((0,1,2),(0,4,8))]
        for subset in range(512):
            bank = {c:sum(1 << w for w in range(4) if subset >> ((i+w) % 9) & 1)
                    for i,c in enumerate(possible)}
            bank = {c:m for c,m in bank.items() if m}
            measured = blocks.project(bank,1,3,packed.Meter())
            stream = BytesIO(wire(measured))
            with patch.object(blocks,'discovery_rows',side_effect=AssertionError):
                checked = blocks.project(bank,1,3,packed.Meter(),certificate=stream)
            self.assertEqual(measured.body,checked.body)
            census = blocks.cofactor_counts(checked,4,packed.Meter())
            for w in blocks.WORLDS:
                source = [c for c,m in bank.items() if m & (1 << w)]
                full = list(blocks.clauses(checked,w))
                for j,lit in enumerate((8,4)):
                    expected = any(satisfies(source,lit|pivot) for pivot in (1,2))
                    self.assertEqual(satisfies(full,lit),expected)
                    residual = list(blocks.clauses(checked,w,lit))
                    self.assertEqual(satisfies(residual,0),expected)
                    self.assertEqual(len(residual),census[j]['branch_pairs'][w]
                                     +census[j]['neutral_memberships'][w])

    def test_short_witness_partial_worlds_and_shared_conflicts(self):
        x,a,b,c,y = (1 << (2*i) for i in range(5))
        source = {x|a:15, 2*x|b|c:15, a|b|c:5, x|2*c:15, 2*x|y:10}
        r2 = blocks.project(source,x,2,packed.Meter())
        r3 = blocks.project(source,x,3,packed.Meter())
        masks = dict(r3.rows())[a]
        ordinal = r3.data.right.index(((b|c)<<4)|15)
        self.assertEqual([bool(m & (1 << ordinal)) for m in masks],[False,True,False,True])
        self.assertTrue(all(m & (1 << ordinal) for m in dict(r2.rows())[a]))
        self.assertFalse(any(m & (1 << ordinal) for m in dict(r3.rows())[2*c]))
        self.assertEqual(wire(r3),wire(blocks.project(dict(reversed(list(source.items()))),x,3,packed.Meter())))
        for w in blocks.WORLDS:
            active = [u for u,m in source.items() if m & (1 << w)]
            cofactor = list(blocks.clauses(r3,w,y))
            for lits in product((a,2*a),(b,2*b),(c,2*c)):
                boundary = sum(lits)
                self.assertEqual(satisfies(cofactor,boundary),any(
                    satisfies(active,boundary|y|pivot) for pivot in (x,2*x)))

    def test_right_parent_ids_cross_word_boundaries(self):
        x,y = 1,4
        # Seven other positive literals give 128 distinct negative-parent tails.
        bank = {x|y:15}
        for i in range(128):
            tail = sum(1 << (4+2*j) for j in range(7) if i & (1 << j))
            bank[(x << 1)|tail] = 1 << (i % 4)
        result = blocks.project(bank,x,3,packed.Meter())
        self.assertEqual((result.data.words,result.pairs),(2,128))
        decoded = blocks.project(bank,x,3,packed.Meter(),certificate=BytesIO(wire(result)))
        for w in blocks.WORLDS:
            expected = {y|(c ^ 2) for c,m in bank.items() if c & 2 and m & (1 << w)}
            self.assertEqual(set(blocks.clauses(decoded,w)),expected)

    def test_two_word_partial_coverage_and_signed_conflict(self):
        x = 1 << 120
        high = 1 << 122
        bank = {x|high:15, (x << 1)|(high << 1):15, (x << 1)|4:15, high|4:1}
        rel = blocks.project(bank,x,3,packed.Meter())
        self.assertEqual((rel.data.limbs, rel.pairs), (2,1))
        checked = blocks.project(bank,x,3,packed.Meter(),certificate=BytesIO(wire(rel)))
        self.assertEqual(set(blocks.clauses(checked,2)),{high|4})
        self.assertEqual(list(blocks.clauses(checked,0,high)),[])
        self.assertEqual(list(blocks.clauses(checked,0,high<<1)),[4])
        variables = {(10**5+17*i,):15 for i in range(62)}
        encoded,ids = blocks.encode_frontier(variables,packed.Meter(),2)
        self.assertEqual(len(encoded),len(ids))
        with self.assertRaises(packed.LimitReached):
            blocks.encode_frontier(variables,packed.Meter(),1)
        with self.assertRaises(packed.LimitReached):
            blocks.encode_frontier({**variables,(2,):15},packed.Meter(),2)

    def test_certificate_edits_stops_and_invalid_inputs(self):
        source = {1|4:3,2|16:3}
        encoded = wire(blocks.project(source,1,3,packed.Meter()))
        for wrong in (encoded[:-1], encoded+b'x', encoded[:6]+bytes(16),
                      encoded[:6]+b'\x80'+encoded[7:], encoded[:4]+b'\x02'+encoded[5:]):
            with self.assertRaises(ValueError):
                blocks.project(source,1,3,packed.Meter(),certificate=BytesIO(wrong))
        with self.assertRaises(ValueError):
            blocks.project({**source,4:2},1,3,packed.Meter(),certificate=BytesIO(encoded))
        for limits in (packed.Limits(pairs=0),packed.Limits(storage=530),packed.Limits(work=8)):
            meter = packed.Meter(limits=limits)
            with self.assertRaises(packed.LimitReached):
                blocks.project(source,1,3,meter)
            self.assertEqual(meter.live,512)
            self.assertLessEqual(meter.peak,limits.storage)
        for invalid in ({-1:1},{3:1},{0:16},{0:False},{1 << 124:1}):
            with self.assertRaises(ValueError):
                blocks.project(invalid,1,3,packed.Meter())
        for bank in ({}, {1:1},{2:1},{4:15}):
            r = blocks.project(bank,1,3,packed.Meter())
            self.assertEqual(r.pairs,0)
            self.assertEqual(wire(r),wire(blocks.project(bank,1,3,packed.Meter(),certificate=BytesIO(wire(r)))))
