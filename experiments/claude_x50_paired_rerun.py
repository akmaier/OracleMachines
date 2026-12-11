"""X50: paired rerun of X44's cheap-decline losses.

X44 lost 23 sources that X1 w6order had certified although X44's construct
step declined them (12 in < 0.1 s, the rest in up to 1.5 s; the decline
CPU is reported per source). Here each of them is run 5 times per arm,
X1 w6order (X1.one) and X44 (X44.one), interleaved (arm order alternates by
repeat), 3 sources in parallel; both arms are the unchanged frozen workers
(cold, RLIMIT_CPU 10 s). Per source: certify rate per arm; overall: an
exact two-sided sign test on the per-source differences.

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x50_paired_rerun W6DIR
Written by Opus (Claude Opus 5.5) for todo.md task X50.
"""
from concurrent.futures import ThreadPoolExecutor
from math import comb
import json
from pathlib import Path
import sys

import experiments.claude_x1_one_clock as X1
import experiments.claude_x44_construct_policy as X44

OUT = Path('experiments/results/x50-paired-rerun')
REPS = 5
DECL = {}


def targets(w6dir):
    x1 = {r['id']: r for r in map(json.loads, open('experiments/results/x1-one-clock/run.jsonl')) if r['policy'] == 'w6order'}
    x44 = [json.loads(l) for l in open('experiments/results/x44-construct-policy/run.jsonl')]
    ids = {r['id'] for r in x44 if r['result'] != 'certified' and x1[r['id']]['result'] == 'certified'
           and r['attempts'] and r['attempts'][0]['attempt'] == 'construct' and r['attempts'][0]['result'] == 'declined'}
    DECL.update({r['id']: r['attempts'][0]['route_cpu'] for r in x44 if r['id'] in ids})
    return [(g, r) for g, r in X1.inputs(w6dir, full=True) if r['id'] in ids]


def per_source(w6dir, g, r):
    out = dict(id=r['id'], group=g, x1=[], x44=[], x44_decline_cpu=DECL.get(r['id']))
    for i in range(REPS):
        arms = ('x1', 'x44') if i % 2 == 0 else ('x44', 'x1')
        for a in arms:
            res = X1.one(w6dir, g, r, 'w6order') if a == 'x1' else X44.one(w6dir, g, r)
            out[a].append(dict(result=res['result'], cpu=res.get('cpu'), route=res.get('route')))
    out['x1_rate'] = sum(x['result'] == 'certified' for x in out['x1']) / REPS
    out['x44_rate'] = sum(x['result'] == 'certified' for x in out['x44']) / REPS
    print(json.dumps(dict(id=r['id'], group=g, x1_rate=out['x1_rate'], x44_rate=out['x44_rate'])), flush=True)
    return out


def main(w6dir):
    OUT.mkdir(parents=True, exist_ok=True)
    items = targets(w6dir)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(lambda t: per_source(w6dir, *t), items))
    plus = sum(r['x1_rate'] > r['x44_rate'] for r in rows)
    minus = sum(r['x1_rate'] < r['x44_rate'] for r in rows)
    n = plus + minus
    p = min(1.0, 2 * sum(comb(n, i) for i in range(0, min(plus, minus) + 1)) / 2 ** n) if n else 1.0
    s = dict(n=len(rows), reps=REPS, x1_certified=sum(r['x1_rate'] * REPS for r in rows),
             x44_certified=sum(r['x44_rate'] * REPS for r in rows), x1_better=plus, x44_better=minus, ties=len(rows) - n,
             sign_test_p=round(p, 4), both_always=sum(r['x1_rate'] == r['x44_rate'] == 1 for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])
