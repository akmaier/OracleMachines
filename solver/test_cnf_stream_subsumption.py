from collections import Counter
from copy import deepcopy
from itertools import product
import unittest

from experiments import cnf_stream_subsumption as stream


def bucket(source, pivot=1):
    rows = [tuple(sorted(c)) for c in source]
    parts, error = stream.inputs(0, pivot, [rows], [[]], [], 100_000)
    assert error is None
    return parts


def audit():
    counts = Counter()
    small = [[i*s for i, s in enumerate(signs, 1) if s] for signs in product((-1, 0, 1), repeat=2)]
    wide = [[2, 3], [-2, 4], [1, 2, 3], [-1, 4, 5], [2, 3, 4, 5],
            [1, -3, 5], [-1, 3, -5], [1], [-1]]
    for universe, width in ((small, 2), (wide, 5)):
        for mask in range(1 << len(universe)):
            source = [c for i,c in enumerate(universe) if mask & (1 << i)]
            parts = bucket(source)
            data, peak, error = stream.build(parts, 1, 100_000, Counter(), stream.LOOKUP_LIMIT)
            assert error is None
            scope = list(range(2, width+1))
            assert stream.verify_message(parts, 1, data, scope, peak, Counter(), stream.LOOKUP_LIMIT) == peak
            if data:
                truncated, _, reason = stream.build(parts, 1, peak-1, Counter(), stream.LOOKUP_LIMIT)
                assert truncated is None and reason == 'output-space'
            for tail in product((False,True), repeat=len(scope)):
                def satisfied(cnf, bit):
                    values = (bit,) + tail
                    return all(any(values[abs(v)-1] == (v>0) for v in c) for c in cnf)
                assert satisfied(data, False) == any(satisfied(source, bit) for bit in (False, True))
                counts['assignments'] += 1
            counts['buckets'] += 1
    return counts


class StreamSubsumptionTests(unittest.TestCase):
    def test_exhaustive_projection(self):
        self.assertEqual(audit()['buckets'], 1024)

    def test_omission_extra_clause_and_witness_tampering(self):
        parts = bucket([[2,3], [1,2,3], [-1,4,5], [-3,4]])
        data, _, error = stream.build(parts, 1, 2000, Counter(), 1000)
        self.assertIsNone(error)
        self.assertEqual(data, [[-3,4], [2,3]])
        for bad in (data[:1], data[1:], sorted(data+[[2]]), sorted(data+[[5,5]]), list(reversed(data))):
            with self.assertRaises(ValueError):
                stream.verify_message(parts, 1, bad, [2,3,4,5], 2000, Counter(), 1000)
        self.assertEqual(stream.build(parts, 1, 2000, Counter(), 0)[2], 'lookup-limit')

    def test_complete_proofs_reconstruct_sat_and_unsat(self):
        for source, expected in (([[1,2],[-1,2]], True), ([[1],[-1]], False)):
            order = sorted({abs(v) for c in source for v in c})
            clauses, graph = stream.base.boolean.layout(source, Counter())
            seps, children, buckets = stream.base.boolean.prepare(clauses, graph, order, Counter())
            prefix = dict(format=stream.base.mixed.FORMAT, empty=False, order=order, messages=[])
            proof = dict(format=stream.FORMAT, prefix=prefix, suffix=[])
            msgs = []
            for i, v in enumerate(order):
                parts, error = stream.inputs(i,v,buckets,children,msgs,3000)
                self.assertIsNone(error)
                rows, _, error = stream.build(parts,v,3000,Counter(),1000)
                self.assertIsNone(error)
                proof['suffix'].append(rows)
                msgs.append(dict(kind='clause',data=rows))
                if [] in rows:
                    break
            self.assertEqual(stream.check(source,proof)['answer'],expected)
            corrupt = deepcopy(proof)
            corrupt['prefix']['order'][0] = 0
            with self.assertRaises(ValueError):
                stream.check(source,corrupt)

    def test_refuse_table_interface_or_insufficient_partition_space(self):
        for available, msg, expected in ((1024, dict(kind='table',data=[]),'table-interface'),
                                         (1, dict(kind='clause',data=[]),'index-space')):
            self.assertEqual(stream.inputs(1,1,[[],[]],[[],[0]],[msg],available)[1],expected)
