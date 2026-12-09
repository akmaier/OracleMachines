"""W14: held-out test of majority-polarity phases (W9).

Policy (frozen in W9's module): V89's CDCL whose initial phases are set by a
signed renaming so that a variable starts in the polarity it occurs in more
often (W9's 'majority'); comparator: V89's default (all false).
Held-out inputs (families / sizes not used in W9; frozen before any run):
  * random 3-SAT, n = 150, 200, 300, ratio 4.0 and 4.2, 3 seeds each (seed
    1414); truth by a 60 s V89 run, undetermined inputs dropped at freeze
  * planted 3-SAT, n = 300, 600, ratio 4.2 (clauses sampled until the planted
    assignment satisfies them; SAT by construction), 3 seeds each
  * V54's matching-with-noise SAT instances with a < 200 (W9 used a >= 200)
  * V72 SAT weak PHP at W10's sizes (bubble / commander, k = 2, 3, n = 12, 24)
each original and signed-renamed (seed 'w14:'); UNSAT controls: the
random 3-SAT UNSAT inputs above and V72 UNSAT siblings, original and renamed.
10 CPU s per arm per input, trial(); models and RUP proofs checked in-run.

Run from the repository root:
  python3 -m experiments.claude_w14_phase_heldout --freeze   (once; commit)
  python3 -m experiments.claude_w14_phase_heldout
Written by Opus (Claude Opus 5.5) for todo.md task W14.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_u1_union as U
import experiments.claude_v54_shaped_hall as V54
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w4_blind_modulus as W4
import experiments.claude_w9_phase_renaming as W9
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w14-phase-heldout')
MANIFEST = OUT / 'manifest.json'
ROUTE_FILES = ['experiments/claude_w9_phase_renaming.py', 'experiments/claude_v89_fast_cdcl.py',
               'experiments/claude_w14_phase_heldout.py']


def rand3(rng, n, m):
    return [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3)) for _ in range(m)]


def planted(rng, n, m):
    a = {v: rng.random() < 0.5 for v in range(1, n + 1)}
    out = []
    while len(out) < m:
        c = tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), 3))
        if any((l > 0) == a[abs(l)] for l in c):
            out.append(c)
    return out


def base_items(with_truth):
    rng = random.Random(1414)
    out = []
    for n in (150, 200, 300):
        for ratio in (4.0, 4.2):
            for s in range(3):
                raw = rand3(rng, n, int(ratio * n))
                out.append(('random3', f'r3_{n}_{ratio}_{s}', raw, W4.cdcl_truth(raw) if with_truth else None))
    for n in (300, 600):
        for s in range(3):
            out.append(('planted3', f'p3_{n}_{s}', planted(rng, n, int(4.2 * n)), True))
    for f, a, r, s, raw, t in V54.instances():
        if t and a < 200:
            out.append(('v54_sat', f'{a}_{r}_{s}', [tuple(c) for c in raw], True))
    for e in ('bubble', 'commander'):
        for k in (2, 3):
            for n in (12, 24):
                for sat in (True, False):
                    out.append((f'wphp_{e}', f'{e}_{k}_{n}_{int(sat)}', [tuple(c) for c in V72.wphp(k, n, sat, e)], sat))
    return out


def items(truths=None):
    base = base_items(truths is None)
    out = []
    for i, (fam, name, raw, t) in enumerate(base):
        if truths is not None:
            t = truths[i]
        if t is None:
            continue
        out.append((fam, name, 'original', raw, t))
        out.append((fam, name, 'renamed', V88.rename(raw, f'w14:{name}'), t))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    base = base_items(True)
    truths = [t for _, _, _, t in base]
    xs = items(truths)
    MANIFEST.write_text(json.dumps(dict(
        frozen_at=time.strftime('%Y-%m-%d %H:%M'), budget_cpu_seconds=10, truths=truths,
        route_files={p: U.file_hash(p) for p in ROUTE_FILES},
        inputs=[dict(family=f, name=n, presentation=p, truth=t,
                     sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
                for f, n, p, raw, t in xs]), indent=1))
    print(f'froze {len(xs)} inputs; dropped {sum(t is None for t in truths)} undetermined')


def run():
    man = json.loads(MANIFEST.read_text())
    for p, h in man['route_files'].items():
        assert U.file_hash(p) == h, f'{p} changed after freezing'
    xs = items(man['truths'])
    assert [(f, n, p) for f, n, p, _, _ in xs] == [(r['family'], r['name'], r['presentation']) for r in man['inputs']]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for f, n, p, raw, t in xs:
            row = dict(family=f, name=n, presentation=p, truth=t)
            for pol in ('default', 'majority'):
                tr = V89.safe_trial([tuple(c) for c in raw], t, W9.phase_route(pol))
                row[pol] = tr['answer'] is not None
                row[f'{pol}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for f in dict.fromkeys(r['family'] for r in rows):
        for t in (True, False):
            for p in ('original', 'renamed'):
                g = [r for r in rows if r['family'] == f and r['truth'] == t and r['presentation'] == p]
                if g:
                    s[f'{f}|{"SAT" if t else "UNSAT"}|{p}'] = dict(
                        n=len(g), default=sum(r['default'] for r in g), majority=sum(r['majority'] for r in g),
                        cpu_default=round(sum(r['default_cpu'] for r in g), 1),
                        cpu_majority=round(sum(r['majority_cpu'] for r in g), 1))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
