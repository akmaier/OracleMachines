"""V88: dispatch-wide negative control -- random signed renaming.

V44 (counting) and V73 (capacity) found polarity premises in certificate
searches. Here every structured panel of V67's frozen inputs is given a random
signed renaming (each variable flipped with probability 1/2, seed 88 per
input name) and V67's dispatch runs on the renamed input; satisfiability, and
so the truth, is unchanged. Compared with V67's run on the originals: decided
per panel, and which step decides before / after.
Groups: v3, v8, v31, v43, v45, v46, v47, v52, v57, v58, v61, v62, v69, v72, v74.

Run from the repository root: python3 -m experiments.claude_v88_signed_dispatch
Written by Opus (Claude Opus 5.5) for todo.md task V88.
"""
from collections import Counter
import json
from pathlib import Path
import random

import experiments.claude_v67_ordered_certified as V67
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v88-signed-dispatch')
GROUPS = ('v3', 'v8', 'v31', 'v43', 'v45', 'v46', 'v47', 'v52', 'v57', 'v58', 'v61', 'v62', 'v69', 'v72', 'v74')


def rename(raw, key):
    rng = random.Random(f'88:{key}')
    vs = sorted({abs(l) for c in raw for l in c})
    flip = {v for v in vs if rng.random() < 0.5}
    return [tuple(-l if abs(l) in flip else l for l in c) for c in raw]


def safe_trial(raw, truth, r):
    try:
        return trial(raw, truth, r, cutoff=True)
    except TimeoutError:
        return dict(answer=None, status='budget', cpu_seconds=10.0, work=Counter())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    run = json.loads((V67.OUT / 'run.json').read_text())['rows']
    xs = V67.items()
    assert [(g, n) for g, _, n, _, _ in xs] == [(r['group'], r['name']) for r in run]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for i, ((g, p, n, raw, truth), r0) in enumerate(zip(xs, run)):
            if g not in GROUPS:
                continue
            t = safe_trial(rename([tuple(c) for c in raw], f'{i}:{g}:{n}'), truth, V67.route)
            row = dict(group=g, panel=p, name=n, truth=truth, before=r0['decided'], before_step=r0['step'],
                       after=t['answer'] is not None,
                       after_step=next((k[5:] for k in t['work'] if k.startswith('step_')), None),
                       cpu=round(t['cpu_seconds'], 3))
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = dict(groups={g: dict(n=sum(r['group'] == g for r in rows),
                             before=sum(r['before'] for r in rows if r['group'] == g),
                             after=sum(r['after'] for r in rows if r['group'] == g)) for g in GROUPS},
             steps_before=dict(Counter(r['before_step'] for r in rows if r['before'])),
             steps_after=dict(Counter(r['after_step'] for r in rows if r['after'])),
             transitions=dict(Counter(f"{r['before_step']} -> {r['after_step']}" for r in rows
                                      if r['before_step'] != r['after_step']).most_common(25)),
             lost=sum(r['before'] and not r['after'] for r in rows), gained=sum(r['after'] and not r['before'] for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
