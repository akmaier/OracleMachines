from collections import Counter
from io import BytesIO
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import cnf_packed_branch_projection as packed
from experiments import measure_cnf_packed_branch_projection as experiment


def minimal(rows):
    return {c for c in rows if not any(d < c for d in rows)}


class PackedProjectionTests(unittest.TestCase):
    def test_all_two_variable_cnfs_in_each_world_and_truth_table(self):
        x, y = 173, 8041
        rows = [tuple(lit for lit in (a,b) if lit)
                for a,b in product((0,x,-x), (0,y,-y))]
        alphabet = packed.Alphabet(rows, packed.Meter())
        for subset in range(1 << len(rows)):
            # Each world sees all 512 CNFs, offsetting the bits across worlds.
            bank = {c: sum(1 << w for w in range(4) if subset >> ((i+w) % 9) & 1)
                    for i,c in enumerate(rows)}
            bank = {c:m for c,m in bank.items() if m}
            # Classify pairs directly as a cross-check on the block audit.
            counts = Counter()
            for left, left_mask in bank.items():
                for right, right_mask in bank.items():
                    mask = left_mask & right_mask
                    if x not in left or -x not in right or not mask:
                        continue
                    counts['compatible'] += 1
                    row = (set(left) | set(right)) - {x,-x}
                    if any(-lit in row for lit in row):
                        counts['tautological'] += 1
                        continue
                    missing = mask
                    for neutral, tag in bank.items():
                        if set(neutral) <= row:
                            missing &= ~tag
                    key = 'uncovered' if missing == mask else 'partially_covered' if missing else 'fully_covered'
                    counts[key] += 1
            actual = experiment.neutral_pair_audit(bank,x)
            self.assertEqual(counts, Counter({k:n for k,n in actual.items()
                                              if k != 'neutral_records_examined'}))
            meter = packed.Meter()
            ready = packed.construct(packed.pack_rows(bank, alphabet, meter), meter)
            bit = alphabet.code[x]
            projected = packed.construct(packed.candidates(ready, bit, meter, {}), meter)
            packed.verify(packed.candidates(ready, bit, meter, {}), projected, meter)
            for w in range(4):
                active = {frozenset(c) for c,m in bank.items() if m & (1 << w)}
                kept = minimal(active)
                self.assertEqual({alphabet.pack(c) for c in kept},
                                 {c for c,m in ready.items() if m & (1 << w)})
                expected = {c for c in kept if x not in c and -x not in c}
                for a in kept:
                    for b in kept:
                        if x in a and -x in b:
                            tail = (a-{x}) | (b-{-x})
                            if not any(-v in tail for v in tail):
                                expected.add(tail)
                output = {c for c,m in projected.items() if m & (1 << w)}
                self.assertEqual(output, {alphabet.pack(c) for c in minimal(expected)})
                for ylit in (y, -y):
                    satisfiable = any(all(c & {xlit, ylit} for c in active) for xlit in (x,-x))
                    self.assertEqual(all(c & alphabet.pack([ylit]) for c in output), satisfiable)

    def test_late_shorter_witness_and_disjoint_membership(self):
        x, y, z = 1, 4, 16
        # Span several blocks, mixing equal rows, masks, empty clauses and late witnesses.
        arrivals = [(x|y|z,15)] * 132 + [(x|y,3),(x,1),(x,4),(0,8)]
        meter = packed.Meter()
        expected = {0:8, x:5, x|y:2}
        self.assertEqual(packed.construct(iter(arrivals),meter), expected)
        packed.verify(iter(arrivals),expected,meter)
        for bad in ({0:8, x:7}, {x:5,x|y:2}, {**expected, x|y|z:2}, {**expected, z:1}):
            with self.assertRaises(ValueError), meter.attempt():
                packed.verify(iter(arrivals),bad,meter)

    def test_normalization_sparse_names_and_codec_rejections(self):
        raw = {(9007,9007):1, (-9007,9007):15, (9007,):6}
        meter = packed.Meter()
        alpha = packed.Alphabet(raw,meter)
        bank = packed.construct(packed.pack_rows(raw,alpha,meter),meter)
        self.assertEqual(bank, {alpha.code[9007]:7})
        file = BytesIO()
        packed.write_snapshot(file,bank,meter)
        file.seek(0)
        self.assertEqual(packed.load_snapshot(file,alpha,meter),bank)
        for words in ([1], [2,17,18], [1,0], [1,49], [1,65]):
            wire = BytesIO(b''.join(packed.WORD.pack(i) for i in words))
            with self.assertRaises(ValueError), meter.attempt():
                packed.load_snapshot(wire,alpha,meter)
        with self.assertRaises(packed.LimitReached):
            packed.Alphabet([(i,) for i in range(1,32)],meter)
        alpha = packed.Alphabet([tuple(range(1,31))],meter)
        bank = {alpha.pack([-30]):15}
        file = BytesIO()
        packed.write_snapshot(file,bank,meter)
        file.seek(0)
        self.assertEqual(packed.load_snapshot(file,alpha,meter),bank)

    def test_failed_attempt_keeps_input_and_charges_spent_work(self):
        for limits,resource in ((packed.Limits(pairs=0),'pairs'),
                                (packed.Limits(storage=630),'storage'),
                                (packed.Limits(work=3),'work')):
            source = {1:7,2:4,4:15}
            meter = packed.Meter(limits=limits)
            with self.assertRaises(packed.LimitReached) as error, meter.attempt():
                packed.construct(packed.candidates(source,1,meter,{}),meter)
            self.assertEqual(error.exception.resource, resource)
            self.assertEqual(meter.live,512)
            self.assertLessEqual(meter.peak,limits.storage)
            self.assertEqual(source, {1:7,2:4,4:15})
            self.assertLessEqual(meter.work,limits.work)

    def test_e009_cold_replay_and_independent_control(self):
        spec = {k:experiment.io.binding(experiment.PARENT/f) for k,f in
                [('previous_protocol','protocol.json'), ('offline_measure','measure.json')]}
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            experiment.trial(path,spec,False)
            with patch.object(packed,'construct',side_effect=AssertionError('Cold constructor call')):
                experiment.trial(path,spec,True)
            experiment.controls(path,spec)
            for filename in ('measure.json', 'replay.json'):
                data = experiment.io.load(path/filename)
                self.assertEqual([r['rows'] for r in data['stages']], [2205,4355])
                self.assertEqual(data['next_original']['required'],154407)
                self.assertEqual(data['retained'],137263)
                self.assertLessEqual(data['peak'],200000)
                self.assertLessEqual(data['work'],2000000)
