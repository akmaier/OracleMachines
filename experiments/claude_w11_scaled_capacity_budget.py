"""W11: a capacity budget scaled by recognized hole size.

W5: 32 of V67's 47 unresolved UNSAT sources are decided by the capacity
step alone in 4.8-9.6 s, after V67's dispatch gives it 2 s. Arms (V67's
frozen step order and gate; only the capacity step's budget differs; one
10 CPU s trial() each):
  fixed   CAP_BUDGET = 2 s (V67)
  scaled  CAP_BUDGET = min(8, 0.5 + 0.004 * H) s, H = the number of
          variables in the hole components V74's builder recognizes
          (W5's recorder; its CPU is charged inside the trial)
The constants were chosen before the run from W5's timings (largest
deciding hole sets ~1,500-2,000 variables at 6-9 s), not tuned on it.
Inputs: every V67 input whose capacity gate passes and that V67 decided by
capacity or CDCL or left undecided (the only inputs either arm can change),
one presentation per normalized hash.

Run from the repository root: python3 -m experiments.claude_w11_scaled_capacity_budget
Written by Opus (Claude Opus 5.5) for todo.md task W11.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v67_step_costs as C
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_w5_growing_family as W5
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/w11-scaled-capacity-budget')


def scaled_capacity(raw, work):
    cnf = [tuple(c) for c in raw]
    if not C.capacity_shaped(cnf):
        work['v67_capacity_gated'] += 1
        return None, None
    h = sum(len(v) for v, _ in W5.holes_of(cnf))
    work['w11_hole_vars'] += h
    saved = C.CAP_BUDGET
    C.CAP_BUDGET = min(8.0, 0.5 + 0.004 * h)
    try:
        return C.capacity_route(raw, work)
    finally:
        C.CAP_BUDGET = saved


def make(arm):
    steps = [(t, scaled_capacity if (t == 'capacity' and arm == 'scaled') else r) for t, r in V67.STEPS]

    def route(raw, work):
        V67.V41.SEEDS = V67.SEEDS
        for t, r in steps:
            a, m = r(raw, work)
            if a is not None:
                work[f'w11_step_{t}'] += 1
                return a, m
        return None, None
    return route


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    run = json.loads((V67.OUT / 'run.json').read_text())['rows']
    seen, rows = set(), []
    arms = (('fixed', make('fixed')), ('scaled', make('scaled')))
    with open(OUT / 'run.jsonl', 'w') as log:
        for (g, p, n, raw, truth), r in zip(V67.items(), run):
            if r['step'] not in (None, 'v74_capacity', 'v36_cdcl_sat', 'v36_cdcl_unsat'):
                continue
            cnf = [tuple(c) for c in raw]
            if not C.capacity_shaped(cnf):
                continue
            h = source_hash(R.physical_normalize(cnf, Counter()))
            if h in seen:
                continue
            seen.add(h)
            row = dict(group=g, panel=p, name=n, truth=truth, v67_step=r['step'])
            for tag, route in arms:
                t = V89.safe_trial(cnf, truth, route)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((k[10:] for k in t['work'] if k.startswith('w11_step_')), None)
                if tag == 'scaled':
                    row['hole_vars'] = t['work'].get('w11_hole_vars', 0)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for truth in (True, False):
        x = [r for r in rows if r['truth'] == truth]
        both = [r for r in x if r['fixed'] and r['scaled']]
        s['SAT' if truth else 'UNSAT'] = dict(
            n=len(x), fixed=sum(r['fixed'] for r in x), scaled=sum(r['scaled'] for r in x),
            gained=sum(r['scaled'] and not r['fixed'] for r in x), lost=sum(r['fixed'] and not r['scaled'] for r in x),
            cpu_on_both=dict(fixed=round(sum(r['fixed_cpu'] for r in both), 1),
                             scaled=round(sum(r['scaled_cpu'] for r in both), 1)))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
