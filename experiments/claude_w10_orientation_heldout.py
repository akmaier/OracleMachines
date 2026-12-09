"""W10: held-out test of canonical orientation on renamed weak PHP.

W5: signed-renamed encoded weak PHP UNSAT is open under every arm from n = 8.
V94 (part 2) orients non-canonical inputs and recovers 35 renamed decisions
on V62 / V72, but loses 15 originals that it misjudges as non-canonical.
Arms (one 10 CPU s trial() each):
  v67       V67's frozen dispatch (comparator)
  capacity  V81's capacity step alone, without orientation (comparator)
  guarded   V67's dispatch in a 2 s slice (V93's run_slice); if it declines
            or the slice expires: canonical inputs continue in V67's
            dispatch, non-canonical inputs go to V77's oriented route
            (V94 part 2's canonical test and orientation)
Held-out inputs (sizes never used by V62 / V72 / W5; frozen before any run):
weak PHP with k = 2, 3, 4 and n = 12, 24, 48 under Sinz, totalizer (V62's
encoders), bubble and commander (V72's), UNSAT (kn + 1 pigeons) and SAT
(kn), skipping inputs over 400,000 clauses; presentations original, signed
renamed (seed 'w10:'), renamed then clause-shuffled (seed 1010). Truth by
pigeon counting.

Run from the repository root:
  python3 -m experiments.claude_w10_orientation_heldout --freeze   (once; commit)
  python3 -m experiments.claude_w10_orientation_heldout
Written by Opus (Claude Opus 5.5) for todo.md task W10.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v77_orientation as V77
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v94_canonical_orientation as V94
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w10-orientation-heldout')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_w10_orientation_heldout.py', 'experiments/claude_v77_orientation.py',
               'experiments/claude_v94_canonical_orientation.py', 'experiments/claude_v93_cdcl_slice.py',
               'experiments/claude_v81_fast_capacity.py', 'experiments/claude_v74_single_clause_holes.py']


def guarded(raw, work):
    cnf = [tuple(c) for c in raw]
    res = V93.run_slice(lambda: V67.route(cnf, work), 2.0)
    if res is not None and res[0] is not None:
        work['w10_slice'] += 1
        return res
    if V94.canonical(cnf):
        work['w10_canonical'] += 1
        return V67.route(cnf, work)
    work['w10_oriented'] += 1
    return V77.oriented_route(cnf, work)


ARMS = (('v67', V67.route), ('capacity', V81.route), ('guarded', guarded))


def items():
    out = []
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp), ('commander', V72.wphp)):
        for k in (2, 3, 4):
            for n in (12, 24, 48):
                for sat in (False, True):
                    raw = [tuple(c) for c in gen(k, n, sat, e)]
                    if len(raw) > 400_000:
                        continue
                    ren = V88.rename(raw, f'w10:{e}:{k}:{n}:{sat}')
                    sh = list(ren)
                    random.Random(1010).shuffle(sh)
                    for p, cnf in (('original', raw), ('renamed', ren), ('renamed_shuffled', sh)):
                        out.append((e, k, n, sat, p, cnf))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    xs = items()
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, arms=[a for a, _ in ARMS],
        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(encoding=e, k=k, n=n, truth=sat, presentation=p, clauses=len(cnf),
                     sha256=source_hash(R.physical_normalize(cnf, Counter()))) for e, k, n, sat, p, cnf in xs]), indent=1))
    print(f'froze {len(xs)} inputs')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items()
    assert len(xs) == len(man['inputs'])
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (e, k, n, sat, p, cnf), m in zip(xs, man['inputs']):
            row = dict(encoding=e, k=k, n=n, truth=sat, presentation=p, sha256=m['sha256'])
            for tag, r in ARMS:
                if tag == 'capacity' and sat:
                    continue
                t = V89.safe_trial(cnf, sat, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                if tag == 'guarded':
                    row['guard_path'] = next((x[4:] for x in ('w10_slice', 'w10_canonical', 'w10_oriented')
                                              if t['work'].get(x)), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for sat in (False, True):
        for p in ('original', 'renamed', 'renamed_shuffled'):
            g = [r for r in rows if r['truth'] == sat and r['presentation'] == p]
            s[f'{"SAT" if sat else "UNSAT"}|{p}'] = dict(
                n=len(g), **{a: sum(r.get(a, False) for r in g) for a, _ in ARMS},
                by_encoding={e: {a: sum(r.get(a, False) for r in g if r['encoding'] == e) for a, _ in ARMS}
                             for e in ('sinz', 'totalizer', 'bubble', 'commander')},
                guard_paths=dict(Counter(r.get('guard_path') for r in g)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
