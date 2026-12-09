"""W57: fixed larger capacity slice.

V85 lost 11 capacity-type inputs that V67 decided in 1.4-7.9 s (W55: the
hole size does not predict the time). Variants of V85's route (only the
capacity step's slice / position changes; 10 CPU s, trial()):
  cap3       capacity slice 3 s
  cap4       capacity slice 4 s
  cap_first  capacity (2 s) before the 2 s CDCL slice
Inputs: every V85 input whose capacity gate passes, plus 500 others
sampled (seed 57) for cost. Comparator: V85's recorded run.

Run from the repository root: python3 -m experiments.claude_w57_capacity_slice
Written by Opus (Claude Opus 5.5) for todo.md task W57.
"""
import json
from pathlib import Path
import random

import experiments.claude_v67_step_costs as C
import experiments.claude_v85_freeze as V85
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93

OUT = Path('experiments/results/w57-capacity-slice')


def make(variant):
    def steps():
        s = list(V85.steps())
        if variant in ('cap3', 'cap4'):
            s = [(n, r, (3.0 if variant == 'cap3' else 4.0) if n == 'capacity' else b) for n, r, b in s]
        elif variant == 'cap_first':
            i, j = [n for n, _, _ in s].index('cdcl_slice'), [n for n, _, _ in s].index('capacity')
            s[i], s[j] = s[j], s[i]
        return s

    def route(raw, work):
        from experiments.claude_safe_patch import patched
        import experiments.claude_v105_tseitin_mod3 as V105
        import experiments.claude_v118_fast_local as V118
        V85.V67.V41.SEEDS = V85.V67.SEEDS
        with patched(V105, 'allowed_tuples', V118.fast_allowed):
            try:
                for name, r, budget in steps():
                    if budget is None:
                        a, m = r(raw, work)
                    else:
                        res = V93.run_slice(lambda: r(raw, work), budget)
                        a, m = res if res is not None else (None, None)
                    if a is not None:
                        work[f'step_w57_{name}'] += 1
                        return a, m
            except V93.Slice:
                return None, None
        return None, None
    return route


VARIANTS = ('cap3', 'cap4', 'cap_first')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v85 = json.loads((V85.OUT / 'run.json').read_text())['rows']
    xs = V85.items()
    gated, rest = [], []
    for (s, p, n, raw, t), r in zip(xs, v85):
        cnf = [tuple(c) for c in raw]
        (gated if C.capacity_shaped(cnf) else rest).append((s, p, n, cnf, t, r))
    sample = gated + random.Random(57).sample(rest, min(500, len(rest)))
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for s, p, n, cnf, t, r in sample:
            row = dict(source=s, panel=p, name=n, truth=t, gated=C.capacity_shaped(cnf),
                       v85=r['v85'], v85_cpu=r['v85_cpu'])
            for v in VARIANTS:
                tr = V89.safe_trial(cnf, t if t is not None else False, make(v))
                row[v] = tr['answer'] is not None
                row[f'{v}_cpu'] = round(tr['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
    s = {}
    for gflag in (True, False):
        x = [r for r in rows if r['gated'] == gflag]
        s['gated' if gflag else 'sample'] = dict(
            n=len(x), v85=sum(r['v85'] for r in x), **{v: sum(r[v] for r in x) for v in VARIANTS},
            gained={v: sum(r[v] and not r['v85'] for r in x) for v in VARIANTS},
            lost={v: sum(r['v85'] and not r[v] for r in x) for v in VARIANTS},
            cpu={a: round(sum(r[f'{a}_cpu'] for r in x), 1) for a in ('v85',) + VARIANTS})
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
