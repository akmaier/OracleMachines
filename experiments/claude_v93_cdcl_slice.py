"""V93: a CDCL slice before the capacity step.

Inside V67's dispatch the capacity step decides 43 / 59 (V62) and 43 / 64
(V72), against 57 / 60 standalone (V81), and V67 lost two of V56's inputs
whose CDCL decisions were pushed past the 10 s limit by the steps in front
of CDCL. Orders compared (one 10 CPU s trial() budget each):
  v67      V67's order: counting -> GF(2) -> Hall -> lit counting -> capacity (gated, 2 s) -> CDCL (V36)
  fast     the same with V81's greedy start in capacity and V89's CDCL
  slice2   counting -> GF(2) -> Hall -> lit counting -> CDCL slice 2 s (V89)
           -> capacity (ungated, greedy start, 3 s) -> CDCL (V89, rest)
  slice4   as slice2 with a 4 s CDCL slice
The slice uses `run_slice`: an inner ITIMER_PROF inside trial()'s budget;
on expiry the inner computation is abandoned and the outer timer is restored
with exactly the CPU time that remains (TimeoutError if none remains, which
trial() reports as a budget stop).
Inputs: V62, V72, V69, V70-fresh, V74 panels; V67's 136 slowest inputs
(V90's set); 300 sampled V38 controls (cost).

Run from the repository root: python3 -m experiments.claude_v93_cdcl_slice
Written by Opus (Claude Opus 5.5) for todo.md task V93.
"""
from collections import Counter
import json
from pathlib import Path
import random
import signal
import time

import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v67_step_costs as C
import experiments.claude_v74_single_clause_holes as V74
import experiments.claude_v81_fast_capacity as V81
import experiments.claude_v89_fast_cdcl as V89

OUT = Path('experiments/results/claude-v93-cdcl-slice')


class Slice(Exception):
    pass


def run_slice(fn, seconds):
    """Run fn() for at most `seconds` CPU inside an enclosing ITIMER_PROF budget; None on expiry."""
    outer_handler = signal.getsignal(signal.SIGPROF)
    outer_left = signal.getitimer(signal.ITIMER_PROF)[0]
    cap = min(seconds, outer_left) if outer_left else seconds

    def expired(*_):
        raise Slice
    t0 = time.process_time()
    signal.signal(signal.SIGPROF, expired)
    signal.setitimer(signal.ITIMER_PROF, cap)
    try:
        return fn()
    except Slice:
        return None
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, outer_handler)
        if outer_left:
            left = outer_left - (time.process_time() - t0)
            if left <= 0.001:
                raise TimeoutError('CPU budget')
            signal.setitimer(signal.ITIMER_PROF, left)


def capacity_fast(raw, work, budget, gated):
    saved_cap, saved_gate, saved_budget = V74.capacity, C.GATE, C.CAP_BUDGET
    V74.capacity, C.CAP_BUDGET = V81.fast_capacity, budget
    if not gated:
        C.GATE = 2.0
    try:
        return C.capacity_route(raw, work)
    finally:
        V74.capacity, C.GATE, C.CAP_BUDGET = saved_cap, saved_gate, saved_budget


def make(order):
    head = [r for t, r in V67.STEPS if t in ('counting', 'gf2', 'hall', 'lit_counting')]

    def route(raw, work):
        V67.V41.SEEDS = V67.SEEDS
        for r in head:
            a, m = r(raw, work)
            if a is not None:
                return a, m
        if order == 'v67':
            for r in (C.capacity_route, V36.route):
                a, m = r(raw, work)
                if a is not None:
                    return a, m
            return None, None
        if order == 'fast':
            a, m = capacity_fast(raw, work, 2.0, True)
            return (a, m) if a is not None else V89.route(raw, work)
        s = 2.0 if order == 'slice2' else 4.0
        res = run_slice(lambda: V89.route(raw, work), s)
        if res is not None and res[0] is not None:
            return res
        a, m = capacity_fast(raw, work, 3.0, False)
        if a is not None:
            return a, m
        return V89.route(raw, work)
    return route


ORDERS = ('v67', 'fast', 'slice2', 'slice4')


def main():
    import experiments.claude_v38_cdcl_vs_union as V38
    import experiments.claude_v82_structural_gate as V82
    OUT.mkdir(parents=True, exist_ok=True)
    routes = [(o, make(o)) for o in ORDERS]
    items = [(src, n, raw, t) for src, n, raw, t in V82.panels() if src in ('v62', 'v72', 'v69', 'fresh', 'v74')]
    slow = {(r['group'], r['name']) for r in json.loads(Path('experiments/results/claude-v90-v67-fast-cdcl/run.json')
                                                        .read_text())['rows']}
    items += [('v67_slow', f'{g}:{n}', raw, t) for g, p, n, raw, t in V67.items() if (g, n) in slow]
    ctl = [(p, n, raw, t) for g, p, n, raw, t, *_ in V38.items()]
    items += [('control', f'{p}:{n}', raw, t) for p, n, raw, t in random.Random(93).sample(ctl, 300)]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for src, name, raw, truth in items:
            row = dict(set=src, name=name, truth=truth)
            for tag, r in routes:
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for src in ('v62', 'v72', 'v69', 'fresh', 'v74', 'v67_slow', 'control'):
        g = [r for r in rows if r['set'] == src]
        s[src] = dict(n=len(g), **{o: sum(r[o] for r in g) for o in ORDERS},
                      unsat={o: sum(r[o] for r in g if r['truth'] is False) for o in ORDERS},
                      total_cpu={o: round(sum(r[f'{o}_cpu'] for r in g), 1) for o in ORDERS})
    s['v67_losses'] = {r['name']: {o: r[o] for o in ORDERS} for r in rows
                       if r['name'] in ('v43:ordering_15', 'v54:sat_200_4_1')}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
