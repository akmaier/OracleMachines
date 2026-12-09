"""V90: V67's dispatch with V89's CDCL core on V67's slowest inputs.

V67 lost two of V56's inputs (CDCL decisions at 8.95 s and 9.76 s in V56).
V89's CDCL has the same algorithm as V36 and is 1.2-2.2x faster. Here V67's
dispatch is run with its CDCL step replaced by V89's (no re-freeze; this is a
check before V85) on V67's two lost inputs and every V67 input that was
decided in more than 8 s or ended on the budget.

Run from the repository root: python3 -m experiments.claude_v90_v67_fast_cdcl
Written by Opus (Claude Opus 5.5) for todo.md task V90.
"""
from collections import Counter
import json
from pathlib import Path

import experiments.claude_v67_ordered_certified as V67
import experiments.claude_v89_fast_cdcl as V89

OUT = Path('experiments/results/claude-v90-v67-fast-cdcl')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    steps = [(t, V89.route if t == 'cdcl' else r) for t, r in V67.STEPS]

    def route(raw, work):
        V67.V41.SEEDS = V67.SEEDS
        for _, r in steps:
            a, m = r(raw, work)
            if a is not None:
                return a, m
        return None, None
    run = json.loads((V67.OUT / 'run.json').read_text())['rows']
    xs = V67.items()
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (g, p, n, raw, truth), r in zip(xs, run):
            if not (r['cpu'] > 8 or (g, n) in (('v43', 'ordering_15'), ('v54', 'sat_200_4_1'))):
                continue
            t = V89.safe_trial([tuple(c) for c in raw], truth, route)
            row = dict(group=g, name=n, truth=truth, before=r['decided'], before_cpu=r['cpu'], before_step=r['step'],
                       after=t['answer'] is not None, after_cpu=round(t['cpu_seconds'], 3),
                       after_step=next((k[5:] for k in t['work'] if k.startswith('step_')), None))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = dict(n=len(rows), before=sum(r['before'] for r in rows), after=sum(r['after'] for r in rows),
             gained=[(r['group'], r['name']) for r in rows if r['after'] and not r['before']],
             lost=[(r['group'], r['name']) for r in rows if r['before'] and not r['after']],
             by_group=dict(Counter(r['group'] for r in rows if r['after'] and not r['before'])))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
