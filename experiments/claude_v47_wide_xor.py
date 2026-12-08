"""V47: wider XOR detection.

V40 detects k-XORs only for k <= 6, so 8-regular Tseitin encoded directly
(128 clauses per vertex) is missed (V45). detect_wide(cnf, kmax) is V40's
detector with the width limit raised to kmax (a k-set must still carry all
2^(k-1) same-parity clauses); solving and checking are V40's (the checker
recomputes every certified equation's 2^(k-1) clauses).
Inputs: Tseitin on random d-regular graphs (networkx), d = 8, 10, 12,
v = 20 / 40 / 60, direct and split into 3-XOR chains (V45's encoder);
V38's 2,178 inputs as false-positive controls (kmax = 12).

Run from the repository root: python3 -m experiments.claude_v47_wide_xor
Written by Opus (Claude Opus 5.5) for todo.md task V47.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import time

import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v45_encoding_robustness as V45
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v47-wide-xor')
KMAX = 12


def detect_wide(cnf, kmax=KMAX):
    by = defaultdict(set)
    for c in cnf:
        vs = tuple(sorted({abs(l) for l in c}))
        if 2 <= len(vs) <= kmax and len(vs) == len(c):
            by[vs].add(frozenset(c))
    eqs = []
    for vs, cls in by.items():
        k = len(vs)
        if len(cls) != 1 << (k - 1):
            continue
        par = {sum(l < 0 for l in c) % 2 for c in cls}
        if len(par) == 1:
            eqs.append((vs, 1 - par.pop()))
    return eqs


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    eqs = detect_wide(cnf)
    work['v47_equations'] += len(eqs)
    if not eqs:
        return None, None
    cert = V40.solve(eqs)
    if cert is None or not V40.check(cnf, eqs, cert):
        return None, None
    work['step_v47_xor'] += 1
    return False, None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(47)
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for d in (8, 10, 12):
            for v in (20, 40, 60):
                for split in (False, True):
                    raw = V45.tseitin_d(rng, v, d, split)
                    t6 = trial(raw, False, V40.route, cutoff=True)
                    tw = trial(raw, False, route, cutoff=True)
                    row = dict(set='tseitin', d=d, v=v, split=split, clauses=len(raw),
                               v40=t6['answer'] is not None, v40_cpu=round(t6['cpu_seconds'], 3),
                               wide=tw['answer'] is not None, wide_cpu=round(tw['cpu_seconds'], 3))
                    rows.append(row)
                    log.write(json.dumps(row) + '\n')
                    log.flush()
                    print(json.dumps(row), flush=True)
        import experiments.claude_v38_cdcl_vs_union as V38
        for grp, panel, name, raw, truth, union, ucpu in V38.items():
            t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
            row = dict(set='control', group=grp, panel=panel, name=name, truth=truth,
                       wide=t['answer'] is not None, cpu=round(t['cpu_seconds'], 3),
                       equations=t['work']['v47_equations'])
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    tz = [r for r in rows if r['set'] == 'tseitin']
    cz = [r for r in rows if r['set'] == 'control']
    s = dict(tseitin={f"d{d}_{'split' if sp else 'direct'}": dict(
        v40=sum(r['v40'] for r in tz if r['d'] == d and r['split'] == sp),
        wide=sum(r['wide'] for r in tz if r['d'] == d and r['split'] == sp),
        n=sum(1 for r in tz if r['d'] == d and r['split'] == sp),
        max_wide_cpu=max(r['wide_cpu'] for r in tz if r['d'] == d and r['split'] == sp))
        for d in (8, 10, 12) for sp in (False, True)},
        controls=dict(inputs=len(cz), decided=sum(r['wide'] for r in cz),
                      decided_sat=sum(r['wide'] and r['truth'] for r in cz),
                      decided_panels=dict(Counter(f"{r['group']}/{r['panel']}" for r in cz if r['wide'])),
                      max_cpu=max(r['cpu'] for r in cz)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
