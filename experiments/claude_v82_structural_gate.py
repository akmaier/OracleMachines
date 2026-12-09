"""V82: a structural gate for the capacity step.

V80: V67's gate (fraction of pigeon variables with positive occurrences in
other pigeon-only clauses) measures noise, so cheap noise defeats it. Here the
gate is per component, applied before any proof attempt: a hole component is
tried only if its local clauses
  (a) contain a register: an auxiliary variable (outside the component's
      pigeon variables) whose support (V68.supports: the hole variables it
      counts, from the clauses defining it) has >= 2 variables, or
  (b) contain a complete subset family: for some length L >= 3 (capacity >= 2;
      capacity 1 is the Hall step's), all-negative
      clauses of length L over a set W of >= L + 1 pigeon variables, all
      C(|W|, L) of them present (W = the variables those clauses cover).
Otherwise the component is skipped. The step keeps V67's 2 s budget.
Soundness is untouched (the gate only skips searches).
Inputs: V38's 2,178 controls (cost); V62, V72, V69, V70-fresh, V74 and V80
panels (coverage). Comparators: V67's gated step and the ungated step.

Run from the repository root: python3 -m experiments.claude_v82_structural_gate
Written by Opus (Claude Opus 5.5) for todo.md task V82.
"""
from collections import Counter, defaultdict
from math import comb
import json
from pathlib import Path
import time

import experiments.claude_v67_step_costs as C
import experiments.claude_v68_direct_proofs as V68
import experiments.claude_v74_single_clause_holes as V74
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v82-structural-gate')


def structured(local, vs):
    V = set(vs)
    if any(abs(l) not in V for c in local for l in c):
        if any(len(sup) >= 2 for sup in V68.supports(local, vs).values()):
            return True                           # a register counting >= 2 hole variables
    by_len = defaultdict(set)
    for c in local:
        if len(c) >= 3 and all(l < 0 for l in c):
            by_len[len(c)].add(frozenset(-l for l in c))
    for L, cls in by_len.items():
        W = set().union(*cls)
        if len(W) >= L + 1 and len(cls) == comb(len(W), L):
            return True
    return False


def gated_capacity(local, vs, work):
    if not structured(local, vs):
        work['v82_component_skipped'] += 1
        return None
    return V68.capacity(local, vs, work)


def route(raw, work):
    saved_cap, saved_gate = V74.capacity, C.GATE
    V74.capacity, C.GATE = gated_capacity, 2.0          # component gate replaces the fraction gate
    try:
        return C.capacity_route(raw, work)
    finally:
        V74.capacity, C.GATE = saved_cap, saved_gate


def ungated(raw, work):
    saved = C.GATE
    C.GATE = 2.0
    try:
        return C.capacity_route(raw, work)
    finally:
        C.GATE = saved


def panels():
    import experiments.claude_v62_encoded_capacity as V62
    import experiments.claude_v69_timetabling as V69
    import experiments.claude_v70_robust_holes as V70
    import experiments.claude_v72_heldout_encodings as V72
    import experiments.claude_v80_gate_control as V80
    out = [('v62', f'{f}_{k}_{n}', raw, t) for f, k, n, raw, t in V62.instances()]
    out += [('v72', f'{f}_{k}_{n}', raw, t) for f, k, n, raw, t in V72.instances()]
    out += [('v69', f'a{a}_k{k}_n{nz}_{s}_{int(sat)}', raw, sat) for a, k, nz, s, sat, raw in V69.instances()]
    out += [('fresh', f'a{a}_k{k}_n{nz}_{s}_{int(sat)}', raw, sat) for a, k, nz, s, sat, raw in V70.fresh()]
    out += [('v74', f'a{a}_k{k}_n{nz}_{s}_{int(sat)}', raw, sat) for a, k, nz, s, sat, raw in V74.panel()]
    out += [('v80', f'{b}_{t}', raw, False) for b, t, raw in V80.instances()]
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    log = open(OUT / 'run.jsonl', 'w')

    def emit(row):
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
    for src, name, raw, truth in panels():
        row = dict(set=src, name=name, truth=truth)
        for tag, r in (('v82', route), ('gated', C.capacity_route), ('ungated', ungated)):
            t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
            row[tag] = t['answer'] is not None
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
        emit(row)
        print(json.dumps(row), flush=True)
    import experiments.claude_v38_cdcl_vs_union as V38
    for grp, panel, name, raw, truth, *_ in V38.items():
        t = trial([tuple(c) for c in raw], truth, route, cutoff=True)
        emit(dict(set='control', panel=panel, name=name, truth=truth, v82=t['answer'] is not None,
                  cpu=round(t['cpu_seconds'], 3)))
    log.close()
    s = {}
    for src in ('v62', 'v72', 'v69', 'fresh', 'v74', 'v80'):
        g = [r for r in rows if r['set'] == src and not r['truth']]
        s[src] = dict(unsat=len(g), **{t: sum(r[t] for r in g) for t in ('v82', 'gated', 'ungated')},
                      sat_certified=sum(r['v82'] for r in rows if r['set'] == src and r['truth']))
    c = sorted(r['cpu'] for r in rows if r['set'] == 'control')
    s['controls'] = dict(n=len(c), decided=sum(r['v82'] for r in rows if r['set'] == 'control'),
                         max=c[-1], over_1s=sum(x > 1 for x in c), total=round(sum(c), 1),
                         slow_panels=dict(Counter(r['panel'] for r in rows if r['set'] == 'control' and r['cpu'] > 1)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
