"""W9: CDCL phase sensitivity under signed renaming.

V89's CDCL starts every variable at phase 'false'. A signed renaming flips
which literal that means, so a SAT instance that is easy in its original
presentation can become hard (W5 pilot: SAT weak PHP n = 64, 0.4 s vs
> 10 s). Phase policies, applied by a signed renaming so that V89's
'false' start becomes the chosen phase (the model is mapped back and checked
on the original clauses by trial()):
  default   V89 unchanged
  majority  a variable starts in its more frequent polarity's opposite, i.e.
            'false' for the literal occurring more often negatively -- the
            sign-invariant version of the original presentations' default
  minority  the other way round (control)
  random    uniform random initial phases (seed 9)
Inputs: SAT weak PHP (Sinz / totalizer / bubble, k = 2, 3, n = 16, 32, 64)
original and signed-renamed; SAT controls from V54 (matching with noise)
and V62 / V72 SAT, original and renamed. 10 CPU s per arm per input.

Run from the repository root: python3 -m experiments.claude_w9_phase_renaming
Written by Opus (Claude Opus 5.5) for todo.md task W9.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_v54_shaped_hall as V54
import experiments.claude_v62_encoded_capacity as V62
import experiments.claude_v72_heldout_encodings as V72
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.cnf_two_center_router as R

OUT = Path('experiments/results/w9-phase-renaming')


def phase_route(policy):
    def route(raw, work):
        cnf = [tuple(c) for c in R.physical_normalize(raw, Counter())]
        occ = Counter(l for c in cnf for l in c)
        vs = sorted({abs(l) for l in occ})
        if policy == 'majority':
            start_true = {v for v in vs if occ[v] > occ[-v]}
        elif policy == 'minority':
            start_true = {v for v in vs if occ[v] < occ[-v]}
        elif policy == 'random':
            rng = random.Random(9)
            start_true = {v for v in vs if rng.random() < 0.5}
        else:
            start_true = set()
        ren = [tuple(-l if abs(l) in start_true else l for l in c) for c in cnf]
        st, out = V89.cdcl(ren, work)
        if st == 'SAT':
            model = {v: (not out.get(v, False)) if v in start_true else out.get(v, False) for v in vs}
            return True, {abs(l): model.get(abs(l), False) for c in raw for l in c}
        import experiments.claude_v18_fast_rup as V18
        if not V18.check(ren, out)[0]:
            return None, None
        return False, None
    return route


def inputs():
    out = []
    for e, gen in (('sinz', V62.wphp), ('totalizer', V62.wphp), ('bubble', V72.wphp)):
        for k in (2, 3):
            for n in (16, 32, 64):
                raw = [tuple(c) for c in gen(k, n, True, e)]
                out.append((f'wphp_{e}', f'{k}_{n}', raw))
    for f, a, r, s, raw, t in V54.instances():
        if t and a >= 200:
            out.append(('v54_sat', f'{a}_{r}_{s}', [tuple(c) for c in raw]))
    pres = []
    for fam, name, raw in out:
        pres.append((fam, name, 'original', raw))
        pres.append((fam, name, 'renamed', V88.rename(raw, f'w9:{fam}:{name}')))
    return pres


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, name, pres, raw in inputs():
            row = dict(family=fam, name=name, presentation=pres, clauses=len(raw))
            for pol in ('default', 'majority', 'minority', 'random'):
                t = V89.safe_trial(raw, True, phase_route(pol))
                row[pol] = t['answer'] is not None
                row[f'{pol}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        for pres in ('original', 'renamed'):
            g = [r for r in rows if r['family'] == fam and r['presentation'] == pres]
            s[f'{fam}|{pres}'] = {pol: sum(r[pol] for r in g) for pol in ('default', 'majority', 'minority', 'random')} | dict(n=len(g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
