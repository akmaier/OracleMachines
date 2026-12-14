"""X197: a restart schedule for the 2 s probSAT slot on shaped-Hall SAT (rate 0.5, a = 400).

X188 left three a = 400 rate-0.5 shaped-Hall SAT sources uncertified within 10 s (sat_400_0.5_0 / 2 / 3), although
X186's adaptive probSAT finds rate-0.5 models in 1.2-23 s. Is the 2 s slot better used as one long run or as k
restarts (fresh seed, fresh initial assignment) of 2 / k s?
Inputs: X186's five rate-0.5 instances (regenerated, hashes compared with X186's run.jsonl) and X188's four a = 400
rate-0.5 SAT sources (its three residuals and sat_400_0.5_1), read from X188's work directory (hashes compared with
X188's run.jsonl).
Measured, each run in its own process (X160's adaptive wprobsat, all weights 1; CPU includes building the occurrence
lists, so every restart pays its set-up):
  ttm       time to model over 20 seeds per instance ('x197:ttm:<id>:<k>'), cap 30 s
  schedule  the 2 s slot as k = 1, 2, 4, 8 consecutive runs of 2 / k s (seeds 'x197:sched:<id>:<k>:<trial>:<run>'),
            20 trials per instance and k; success = a model within the slot
Every model is checked against every clause. Reported: per instance the empirical P(model within 2 s) of each schedule
and the ttm distribution (median, share <= 1 / 2 / 5 s).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x197_restarts run X188WORK WORK
  python3 -m experiments.claude_x197_restarts one CNF SEEDPREFIX K SLOT   (worker: K runs of SLOT / K s)
Written by Opus (Claude Opus 5.5) for todo.md task X197.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time

OUT = Path('experiments/results/x197-restarts')
KS = (1, 2, 4, 8)
SEEDS = 20


def one(path, prefix, k, slot):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (int(float(slot)) + 20, int(float(slot)) + 21))
    sys.path.insert(0, 'verifier')
    import experiments.claude_x160_weighted_probsat as X160
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    k, slot = int(k), float(slot)
    t0 = time.process_time()
    for r in range(k):
        model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'{prefix}:{r}'), t0 + slot * (r + 1) / k, True)
        if model is not None:
            ok = all(any(model.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
            print(json.dumps(dict(result='model' if ok else 'bad_model', cpu=round(time.process_time() - t0, 3), run=r)))
            return
    print(json.dumps(dict(result='none', cpu=round(time.process_time() - t0, 3))))


def run(x188work, work):
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    x186 = {r['id']: r for r in map(json.loads, open('experiments/results/x186-hall-sat-rates/run.jsonl'))}
    x188 = {r['id']: r for r in map(json.loads, open('experiments/results/x188-heldout/run.jsonl'))}
    items = []
    for i in range(5):
        rng = random.Random(f'x186:0.5:{i}')
        raw, var, model = V54.sat_instance(rng, 400)
        cnf = raw + V54.noise(rng, len(var), 200, model)
        p = d / f'sat400_r0.5_{i}.cnf'
        p.write_text(W6.dimacs([list(c) for c in cnf]))
        assert hashlib.sha256(p.read_bytes()).hexdigest() == x186[p.stem]['sha256']
        items.append(dict(id=f'x186_{p.stem}', path=str(p)))
    for i in range(4):
        sid = f'shaped_hall__sat_400_0.5_{i}'
        p = Path(x188work) / 'src' / f'{sid}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == x188[sid]['sha256']
        items.append(dict(id=f'x188_{sid}', path=str(p), x188=x188[sid]['v7k11tao']['result']))
    jobs = [(it, 'ttm', 1, 30.0, f"x197:ttm:{it['id']}:{s}") for it in items for s in range(SEEDS)]
    jobs += [(it, k, k, 2.0, f"x197:sched:{it['id']}:{k}:{s}") for it in items for k in KS for s in range(SEEDS)]

    def go(j):
        it, tag, k, slot, prefix = j
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x197_restarts', 'one', it['path'], prefix, str(k), str(slot)],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return dict(id=it['id'], tag=tag, **(ev[-1] if ev else dict(result='error')))
    rows = []
    with ThreadPoolExecutor(4) as ex, (OUT / 'run.jsonl').open('w') as f:
        for r in ex.map(go, jobs):
            rows.append(r)
            f.write(json.dumps(r) + '\n')
            f.flush()
    s = {}
    for it in items:
        t = sorted(r['cpu'] if r['result'] == 'model' else float('inf') for r in rows if r['id'] == it['id'] and r['tag'] == 'ttm')
        fin = [x for x in t if x != float('inf')]
        s[it['id']] = dict(x188=it.get('x188'), ttm_models=len(fin), ttm_median=statistics.median(t) if len(fin) > len(t) / 2 else None,
                           ttm_le={str(x): sum(v <= x for v in t) for x in (1, 2, 5, 10)},
                           schedule={str(k): sum(r['result'] == 'model' for r in rows if r['id'] == it['id'] and r['tag'] == k) for k in KS})
    s['total'] = {str(k): sum(v['schedule'][str(k)] for v in s.values()) for k in KS}
    s['trials_per_k'] = SEEDS * len(items)
    s['bad_models'] = sum(r['result'] == 'bad_model' for r in rows)
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], sys.argv[3])
    else:
        one(*sys.argv[2:6])
