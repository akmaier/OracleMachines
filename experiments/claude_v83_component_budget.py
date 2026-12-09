"""V83: per-component budget with greedy start for the capacity step.

V82: no form-based gate separates F114's group sources (counter-like
components with genuine registers) from capacity families; V80: V67's
fraction gate is defeated by cheap noise. Alternative: no gate; every
component's capacity search (V81: greedy UP start, then V68's upward search)
runs under its own CPU budget PER_COMPONENT, and the whole step keeps V67's
2 s cap; if no certificate is found, the step is retried once with V68's
upward search (greedy capacities can be loose, V81), under the same budgets. Budgets compared: 0.1, 0.2, 0.5 s.
Inputs: V38's 2,178 controls and V54's 40 SAT controls (cost); V62, V72,
V69, V70-fresh, V74, V80 panels (coverage). Comparators: V67's gated step
(claude_v67_step_costs.capacity_route) and its ungated variant.

Run from the repository root: python3 -m experiments.claude_v83_component_budget
Written by Opus (Claude Opus 5.5) for todo.md task V83.
"""
from collections import Counter
import json
from pathlib import Path
import time

import experiments.claude_v67_step_costs as C
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v82_structural_gate as V82
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v83-component-budget')
BUDGETS = (0.1, 0.2, 0.5)


class ComponentBudget(Exception):
    pass


def make_route(per_component):
    import experiments.claude_v68_direct_proofs as V68

    def capacity(local, vs, work, search=None):
        deadline = time.process_time() + per_component
        orig = V68.direct_proof

        def bounded(*a, **k):
            if time.process_time() > deadline:
                raise ComponentBudget
            return orig(*a, **k)
        V68.direct_proof = bounded
        try:
            return (search or V81.fast_capacity)(local, vs, work)
        except ComponentBudget:
            work['v83_component_budget'] += 1
            return None
        finally:
            V68.direct_proof = orig

    def route(raw, work):
        saved_cap, saved_gate = V74.capacity, C.GATE
        try:
            C.GATE = 2.0
            V74.capacity = capacity
            a, m = C.capacity_route(raw, work)
            if a is None:                        # greedy capacities may be loose (V81): upward search
                V74.capacity = lambda l, v, w: capacity(l, v, w, V68.capacity)
                a, m = C.capacity_route(raw, work)
            return a, m
        finally:
            V74.capacity, C.GATE = saved_cap, saved_gate
    return route


def safe_trial(raw, truth, r):
    """trial() whose CPU timer can fire during its own cleanup when a route returns at the limit."""
    try:
        return trial(raw, truth, r, cutoff=True)
    except TimeoutError:
        return dict(answer=None, status='budget', cpu_seconds=10.0, work=Counter())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    routes = [(f'b{b}', make_route(b)) for b in BUDGETS] + [('gated', C.capacity_route)]
    rows = []
    log = open(OUT / 'run.jsonl', 'w')

    def emit(row):
        rows.append(row)
        log.write(json.dumps(row) + '\n')
        log.flush()
    for src, name, raw, truth in V82.panels():
        row = dict(set=src, name=name, truth=truth)
        for tag, r in routes:
            t = safe_trial([tuple(c) for c in raw], truth, r)
            row[tag] = t['answer'] is not None
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
        emit(row)
        print(json.dumps(row), flush=True)
    import experiments.claude_v38_cdcl_vs_union as V38
    import experiments.claude_v54_shaped_hall as V54
    ctl = [(p, n, raw, t) for g, p, n, raw, t, *_ in V38.items()]
    ctl += [('v54_sat', f'{f}_{a}_{r}_{s}', raw, t) for f, a, r, s, raw, t in V54.instances() if t]
    for panel, name, raw, truth in ctl:
        row = dict(set='control', panel=panel, name=name, truth=truth)
        for tag, r in routes[:-1]:
            t = safe_trial([tuple(c) for c in raw], truth, r)
            row[tag] = t['answer'] is not None
            row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
        emit(row)
    log.close()
    s = {}
    tags = [t for t, _ in routes]
    for src in ('v62', 'v72', 'v69', 'fresh', 'v74', 'v80'):
        g = [r for r in rows if r['set'] == src and not r['truth']]
        s[src] = dict(unsat=len(g), **{t: sum(r[t] for r in g) for t in tags},
                      sat_certified={t: sum(r[t] for r in rows if r['set'] == src and r['truth']) for t in tags})
    c = [r for r in rows if r['set'] == 'control']
    s['controls'] = {t: dict(decided=sum(r[t] for r in c), max=max(r[f'{t}_cpu'] for r in c),
                             over_1s=sum(r[f'{t}_cpu'] > 1 for r in c), total=round(sum(r[f'{t}_cpu'] for r in c), 1))
                     for t in tags[:-1]}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
