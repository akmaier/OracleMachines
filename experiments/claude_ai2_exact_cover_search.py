"""AI2: AH6's four large SAT remainder sources by a structure-aware checked local search.

Structure (read from the bytes, any signed renaming): the long clauses ('elements', width >= 3) and binary clauses
whose two literals are both the negations of the long clauses' literals ('conflicts') -- after orienting every variable
so that its literal in the long clauses is positive (a variable occurring with both signs in long clauses aborts).
With that orientation the formula is: every element covered by at least one chosen set, conflicting sets never both
chosen -- for these generators an exact cover (the conflicts are exactly the pairs of sets sharing an element). Any
remaining clause is kept as a 'side' clause and must also hold.
Search (seeded, 9.5 s per run): state = a set of chosen variables; cost = uncovered elements + violated conflicts +
violated side clauses; each step picks a violated constraint uniformly and applies the best of its repairing flips
(break-count tie broken at random), with probability 0.3 a random repairing flip instead (WalkSAT-style). A model is
mapped back through the orientation and checked by verify_model on the original bytes.
Each run in its own process under a 10 s CPU clock (RLIMIT before reading); 5 seeds per source.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ai2_exact_cover_search W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AI2.
"""
from collections import defaultdict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/ai2-exact-cover-search')
IDS = ('03080', '03118', '03172', '03190')


def search(cnf, rng, deadline):
    longs = [c for c in cnf if len(c) >= 3]
    sign = {}
    for c in longs:
        for l in c:
            s = 1 if l > 0 else -1
            if sign.setdefault(abs(l), s) != s:
                return None, 'mixed signs in long clauses'
    o = lambda l: (1 if l > 0 else -1) * sign.get(abs(l), 1)      # oriented sign of literal l: +1 means 'chosen'
    cons = []                                                         # each: list of (var, wanted_value)
    for c in cnf:
        cons.append([(abs(l), o(l) > 0) for l in c])
    nv = max(abs(l) for c in cnf for l in c)
    occ = defaultdict(list)
    for i, c in enumerate(cons):
        for v, _ in c:
            occ[v].append(i)
    val = {v: False for v in range(1, nv + 1)}
    nsat = [sum(1 for v, w in c if val[v] == w) for c in cons]
    unsat = {i for i, k in enumerate(nsat) if k == 0}
    steps = 0
    while unsat:
        steps += 1
        if steps % 2048 == 0 and time.process_time() > deadline:
            return None, f'none after {steps} steps'
        i = rng.choice(tuple(unsat)) if len(unsat) < 64 or steps % 7 else next(iter(unsat))
        cand = [v for v, w in cons[i]]

        def brk(v):
            return sum(1 for j in occ[v] if nsat[j] == 1 and any(u == v and val[u] == w for u, w in cons[j]))
        if rng.random() < 0.3:
            v = rng.choice(cand)
        else:
            scores = [(brk(v), rng.random(), v) for v in cand]
            v = min(scores)[2]
        val[v] = not val[v]
        for j in occ[v]:
            k = sum(1 for u, w in cons[j] if val[u] == w)
            nsat[j] = k
            if k == 0:
                unsat.add(j)
            else:
                unsat.discard(j)
    model = {v: (b if sign.get(v, 1) > 0 else not b) for v, b in val.items()}
    return model, f'model after {steps} steps'


def child(path, seed, work, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    model, why = search(cnf, random.Random(f'ai2:{name}:{seed}'), time.process_time() + 9.5)
    if model is None:
        print(json.dumps(dict(result='none', why=why, cpu=round(time.process_time(), 3))))
        return
    d = Path(work)
    (d / f'{name}_{seed}.cnf').write_bytes(raw)
    p = d / f'{name}_{seed}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=sorted(v for v, b in model.items() if b))))
    ok, w2 = VM.verify(p)
    print(json.dumps(dict(result='model' if ok else f'rejected {w2}', why=why, cpu=round(time.process_time(), 3))))


def one(item):
    sid, path, seed, work = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_ai2_exact_cover_search', 'child', path, str(seed), work, sid], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return dict(id=sid, seed=seed, **(ev[-1] if ev else dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-120:]}')))


def main(w6, work):
    import os
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    items = []
    for i in IDS:
        p = Path(w6) / 'src' / f'{i}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256'], i
        items += [(i, str(p), s, work) for s in range(5)]
    load0 = os.getloadavg()
    with Pool(3) as pool:
        rows = pool.map(one, items)
    s = dict(load=[load0, os.getloadavg()], per={i: dict(name=led[i]['name'], solved=sum(r['result'] == 'model' for r in rows if r['id'] == i),
                                                        cpu=sorted(r.get('cpu') for r in rows if r['id'] == i and r['result'] == 'model'),
                                                        other=sorted({str(r.get('why') or r['result']) for r in rows if r['id'] == i and r['result'] != 'model'}))
                                                for i in IDS})
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:6])
    else:
        main(*sys.argv[1:3])
