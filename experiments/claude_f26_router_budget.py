"""F26: does more budget reach the 21 router-bound unknowns? (no route change)

F24 found 21 of the remaining unknowns stop at the ten-second budget inside
the cycle-repair router (17 B4 holdout, 4 historical). Here: F23's frozen
dispatcher on exactly those 21 inputs (F24's rows with stop ==
'cycle_repair_router'), with the CPU limit raised to 60 s. Answers and
models are checked by trial() against the recorded truth.

Run from the repository root: python3 -m experiments.claude_f26_router_budget
Written by Opus (Claude Opus 5.5) for todo.md task F26.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_f22_union as F22
import experiments.claude_f23_union as F23
import experiments.measure_cnf_one_type_repair as T

OUT = Path('experiments/results/claude-f26-router-budget')
LIMIT = 60


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    T.CPU_BUDGET = LIMIT
    f24 = json.loads(Path('experiments/results/claude-f24-unknown-steps/run.json').read_text())['rows']
    want = {r['name']: r for r in f24 if r['stop'] == 'cycle_repair_router'}
    assert len(want) == 21
    rows = []
    for x in F22.inputs():
        if x['name'] not in want or x['panel'] != want[x['name']]['panel']:
            continue
        p = want[x['name']]
        res = T.trial(x['raw'], p['truth'], F23.new_route, cutoff=True)
        step = next((k[5:] for k in res['work'] if k.startswith('step_') and not k.startswith('step_detail')), None)
        row = dict(panel=x['panel'], name=x['name'], truth=p['truth'], status=res['status'],
                   cpu=round(res['cpu_seconds'], 3), step=step if res['answer'] is not None else None)
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = Counter()
    for r in rows:
        v = 'SAT' if r['truth'] else 'UNSAT'
        s[f'{r["panel"]}|{v}|{r["status"]}'] += 1
        s['decided_under_20s'] += r['status'] == 'decided' and r['cpu'] < 20
    summary = dict(sorted(s.items()))
    (OUT / 'run.json').write_text(json.dumps(dict(limit_cpu_seconds=LIMIT, summary=summary, rows=rows), indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
