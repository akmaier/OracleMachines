"""V114: a CPU budget for the linear step (declining SAT inputs).

V113: `linear_modq` decides random 3-LIN UNSAT up to n = 1,000, but declining
a satisfiable input needs the whole elimination and reaches the 10 s budget
at the largest sizes. Here the step runs inside V93's nested-timer slice
(`run_slice`) with budget B in {1, 2, 4} s; UNSAT instances still exit as soon
as the elimination meets 0 = nonzero. Inputs: V113's sizes (q = 3: n = 200,
400, 1000; q = 5: n = 100, 200, 400; m / n = 1.5; one UNSAT and one planted
SAT each, seed 113 as V113).

Run from the repository root: python3 -m experiments.claude_v114_linear_budget
Written by Opus (Claude Opus 5.5) for todo.md task V114.
"""
import json
from pathlib import Path
import random

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v93_cdcl_slice as V93
import experiments.claude_v110_random_3lin as V110

OUT = Path('experiments/results/claude-v114-linear-budget')
BUDGETS = (1.0, 2.0, 4.0)


def budgeted(q, b):
    r = V110.route_for(q)

    def route(raw, work):
        res = V93.run_slice(lambda: r(raw, work), b)
        return res if res is not None else (None, None)
    return route


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(113)
    rows = []
    for q, ns in ((3, (200, 400, 1000)), (5, (100, 200, 400))):
        for n in ns:
            for planted in (False, True):
                raw, truth = V110.lin_instance(rng, n, round(1.5 * n), q, planted)
                row = dict(q=q, n=n, truth=truth)
                for b in BUDGETS:
                    t = V89.safe_trial([tuple(c) for c in raw], truth, budgeted(q, b))
                    row[f'b{b}'] = t['answer'] is not None
                    row[f'b{b}_cpu'] = round(t['cpu_seconds'], 3)
                rows.append(row)
                print(json.dumps(row), flush=True)
    s = {f'b{b}': dict(unsat_decided=sum(r[f'b{b}'] for r in rows if not r['truth']),
                       unsat=sum(not r['truth'] for r in rows),
                       max_decline_cpu=max(r[f'b{b}_cpu'] for r in rows if r['truth'])) for b in BUDGETS}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
