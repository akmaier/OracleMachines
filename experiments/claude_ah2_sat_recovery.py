"""AH2: AG1's offline-only SAT sources (z3 models in 0.2-12 s) -- does a checked route find them within 10 s?

Sources: W6 03116 exact4_sat_renamed_84, 03171 random_sat_120, 03189 random_sat_renamed_120 (sha256 checked against
AG1's ledger). Routes, each alone in its own process under one 10 s CPU clock (RLIMIT before reading), 5 seeds where
randomised; every model checked by verify_model on the original bytes:
  probsat       X160's probSAT, plain weights, 9.5 s slice
  probsat_adapt X160's adaptive clause weights, 9.5 s slice
  cdcl          V89 CDCL on the clauses as parsed (deterministic)
  cdcl_shuffle  V89 CDCL on a seeded clause / literal shuffle (seed varies the search)
Reported: per source and route the seeds solved and their CPU. A portfolio change would still need a paired W6 run;
this row reports isolated routes only.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ah2_sat_recovery W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AH2.
"""
import hashlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ah2-sat-recovery')
IDS = ('03116', '03171', '03189')
ROUTES = ('probsat', 'probsat_adapt', 'cdcl', 'cdcl_shuffle')


def child(route, path, seed, work, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    from collections import Counter
    import experiments.claude_v89_fast_cdcl as V89
    import experiments.claude_x160_weighted_probsat as X160
    import verify_model as VM
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    model = None
    if route.startswith('probsat'):
        m, flips = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'ah2:{name}:{route}:{seed}'), time.process_time() + 9.5, route == 'probsat_adapt')
        model = m
    else:
        cl = [list(c) for c in cnf]
        if route == 'cdcl_shuffle':
            rng = random.Random(f'ah2:{name}:{seed}')
            rng.shuffle(cl)
            for c in cl:
                rng.shuffle(c)
        st, out = V89.cdcl(cl, Counter())
        if st == 'SAT':
            model = out
        elif st == 'UNSAT':
            print(json.dumps(dict(result='UNSAT claimed', cpu=round(time.process_time(), 3))))
            return
    if model is None:
        print(json.dumps(dict(result='none', cpu=round(time.process_time(), 3))))
        return
    h = hashlib.sha256(raw).hexdigest()
    d = Path(work)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.model.json'
    true = sorted(v for v in {abs(l) for c in cnf for l in c} if model.get(v, False))
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=true)))
    ok, why = VM.verify(p)
    print(json.dumps(dict(result='model' if ok else f'rejected {why}', cpu=round(time.process_time(), 3))))


def one(item):
    route, sid, path, seed, work = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ah2_sat_recovery', 'child', route, path, str(seed), work, f'{sid}_{route}_{seed}'],
                        capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    r = ev[-1] if ev else dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-120:]}', cpu=10.0)
    return dict(id=sid, route=route, seed=seed, **r)


def main(w6, work):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    items = []
    for i in IDS:
        p = Path(w6) / 'src' / f'{i}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256'], i
        for r in ROUTES:
            for s in (range(1) if r == 'cdcl' else range(5)):
                items.append((r, i, str(p), s, work))
    load0 = os.getloadavg()
    with Pool(3) as pool:
        rows = pool.map(one, items)
    s = dict(load=[load0, os.getloadavg()], per={})
    for i in IDS:
        for r in ROUTES:
            rs = [x for x in rows if x['id'] == i and x['route'] == r]
            s['per'][f'{i}:{r}'] = dict(name=led[i]['name'], solved=sum(x['result'] == 'model' for x in rs), runs=len(rs),
                                       cpu_solved=sorted(x['cpu'] for x in rs if x['result'] == 'model'),
                                       other=sorted({x['result'] for x in rs} - {'model'}))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:7])
    else:
        main(*sys.argv[1:3])
