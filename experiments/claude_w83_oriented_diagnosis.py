"""W83: why renamed mixed-encoding PHP stalls in W34's oriented capacity.

W79: W34 orients W76's n = 16..64 signed renamings (w34_oriented = 1) but
does not decide them. For each renamed input (n = 8 .. 64, 4 seeds) and,
for comparison, the original:
  * orientation: W52's combined rule under W34's patch (as in
    W34.oriented_capacity); the flipped copy;
  * pigeons: how many of the original pigeon clauses become all-positive
    in the flipped copy (n + 1 expected);
  * holes: V74.find_pass on the flipped copy (count), CPU;
  * capacity on the flipped copy alone (W34.capacity, which is V81 with
    W26's guard), as a trial at 10 CPU s, and inside V93 slices of 1.5,
    4 and 8 s (W34 uses 1.5 s).
Read-only use of W34's frozen functions (hashes checked).

Run from the repository root: python3 -m experiments.claude_w83_oriented_diagnosis
Written by Opus (Claude Opus 5.5) for todo.md task W83.
"""
from collections import Counter
import json
from pathlib import Path
import time

import experiments.claude_u1_union as U
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v77_orientation as V77
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v94_canonical_orientation as V94
import experiments.claude_w34_freeze as W34
import experiments.claude_w52_combined_rule as W52
import experiments.claude_w76_mixed_holes as W76
import experiments.claude_w79_full_route_families as W79
from experiments.claude_safe_patch import patched

OUT = Path('experiments/results/w83-oriented-diagnosis')


def oriented(cnf):
    with patched(V77, 'orientation', W52.combined):
        canonical = V94.canonical(cnf)
        flip = None if canonical else W52.combined(cnf, True, False)
    if not flip:
        return canonical, None, None
    return canonical, flip, [tuple(-l if abs(l) in flip else l for l in c) for c in cnf]


def sliced(cnf, seconds):
    def r(raw, work):
        res = V93.run_slice(lambda: W34.capacity(raw, work), seconds)
        return res if res is not None else (None, None)
    try:
        return V89.safe_trial(cnf, False, r)
    except V93.Slice:
        return dict(answer=None, cpu_seconds=10.0, status='race', work=Counter())


def main():
    man = json.loads(W34.MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for n in (8, 16, 32, 64):
        raw = W76.instance(n)[0]
        npig = n + 1
        for p, cnf in W79.presentations(f'w79:{n}', raw, 4):
            if p == 'shuffled':
                continue
            row = dict(n=n, presentation=p)
            t0 = time.process_time()
            canonical, flip, ocnf = oriented(cnf)
            row.update(orient_cpu=round(time.process_time() - t0, 3), canonical=canonical,
                       flipped=len(flip) if flip else 0)
            target = ocnf if ocnf is not None else cnf
            row['positive_pigeons'] = sum(len(c) == n and all(l > 0 for l in c) for c in target[:npig])
            t0 = time.process_time()
            wk = Counter()
            res = V74.find_pass(target, wk)            # returns None also when holes exist but Hall fails
            row.update(find_pass_cpu=round(time.process_time() - t0, 3), holes=wk.get('v74_holes', 0),
                       hall_certificate=res is not None)
            for sl in (1.5, 4.0, 8.0):
                t = sliced(target, sl)
                row[f'cap_{sl}'] = t['answer'] is not None
                row[f'cap_{sl}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'cap_{sl}_wrong'] = t['answer'] is True
            rows.append(row)
            print(json.dumps(row), flush=True)
    s = {}
    for kind in ('original', 'renamed'):
        g = [r for r in rows if r['presentation'].startswith(kind)]
        s[kind] = dict(n=len(g), oriented=sum(r['flipped'] > 0 for r in g),
                       all_pigeons_positive=sum(r['positive_pigeons'] == r['n'] + 1 for r in g),
                       holes_found=sum(r['holes'] == r['n'] for r in g),
                       **{f'decided_{sl}': sum(r[f'cap_{sl}'] for r in g) for sl in (1.5, 4.0, 8.0)})
    s['wrong'] = sum(r[f'cap_{sl}_wrong'] for r in rows for sl in (1.5, 4.0, 8.0))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
