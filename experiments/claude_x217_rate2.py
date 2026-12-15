"""X217: shaped-Hall SAT at noise rate 2, a = 250-350: time to model of adaptive probSAT (SAT near-miss).

X202 / X211: every rate-2 shaped-Hall SAT at a = 250 / 350 is in the residual; X212's tight-gated 5 s slot gains only
rate <= 0.5 there; X186: at a = 400 adaptive probSAT finds 1 / 5 rate-2 models within 120 s.
Inputs: X202's six sat_250_2_* and X211's six sat_350_2_* (bytes from their work directories, hashes checked), and fresh
V54 instances a = 250, 300, 350 at rate 2 (3 seeds each, 'x217:<a>:<i>').
Method: X197's worker (X160's adaptive wprobsat, one run per seed in its own process, CPU incl. set-up), 10 seeds per
instance ('x217:ttm:<id>:<s>'), cap 60 s; every model checked against every clause.
Reported per instance: models of 10, median / quartiles of the time to model (censored at 60 s), and per a the CPU a slot
would need to certify half of the instances' runs.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x217_rate2 run X202WORK X211WORK WORK
Written by Opus (Claude Opus 5.5) for todo.md task X217.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys

OUT = Path('experiments/results/x217-rate2')
SEEDS = 10
CAP = 60.0


def run(x202work, x211work, work):
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for tag, wd, res, pre in (('x202', x202work, 'experiments/results/x202-heldout3/run.jsonl', 'shaped_hall__sat_250_2_'),
                              ('x211', x211work, 'experiments/results/x211-heldout4/run.jsonl', 'shaped_hall__sat_350_2_')):
        for r in map(json.loads, open(res)):
            if r['id'].startswith(pre):
                p = Path(wd) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                items.append(dict(id=f"{tag}_{r['id']}", a=int(pre.split('_')[-3]), path=str(p)))
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    for a in (250, 300, 350):
        for i in range(3):
            rng = random.Random(f'x217:{a}:{i}')
            raw, var, model = V54.sat_instance(rng, a)
            cnf = raw + V54.noise(rng, len(var), 2 * a, model)
            p = d / f'sat_{a}_2_{i}.cnf'
            p.write_text(W6.dimacs([list(c) for c in cnf]))
            items.append(dict(id=f'fresh_{p.stem}', a=a, path=str(p)))
    jobs = [(it, s) for it in items for s in range(SEEDS)]

    def go(j):
        it, s = j
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x197_restarts', 'one', it['path'], f"x217:ttm:{it['id']}:{s}", '1', str(CAP)],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return dict(id=it['id'], a=it['a'], seed=s, **(ev[-1] if ev else dict(result='error')))
    rows = []
    with ThreadPoolExecutor(4) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(go, jobs):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    per = {}
    for it in items:
        t = sorted(r['cpu'] if r['result'] == 'model' else float('inf') for r in rows if r['id'] == it['id'])
        fin = [x for x in t if x != float('inf')]
        per[it['id']] = dict(a=it['a'], models=len(fin), median=statistics.median(t) if len(fin) > len(t) / 2 else None,
                             q1=t[len(t) // 4] if t[len(t) // 4] != float('inf') else None, fastest=fin[0] if fin else None)
    by_a = {}
    for a in (250, 300, 350):
        t = sorted(r['cpu'] if r['result'] == 'model' else float('inf') for r in rows if r['a'] == a)
        by_a[a] = dict(runs=len(t), models=sum(x != float('inf') for x in t), half_slot=t[len(t) // 2] if t[len(t) // 2] != float('inf') else None,
                       le_5=sum(x <= 5 for x in t), le_10=sum(x <= 10 for x in t), le_30=sum(x <= 30 for x in t))
    s = dict(per_instance=per, by_a=by_a, bad_models=sum(r['result'] == 'bad_model' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    run(*sys.argv[2:5])
