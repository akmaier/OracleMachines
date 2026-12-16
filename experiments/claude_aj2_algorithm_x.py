"""AJ2: Algorithm X (exact cover, Knuth; dict-of-sets form) on AH6's four large SAT remainder sources, 10 s CPU each.

Structure as AI2: long clauses = elements, variables oriented so their long-clause literals are positive; a variable is
a set covering the elements whose clause contains it. The binary clauses are checked to be exactly the conflicts of
sets sharing an element (then the CNF is exact cover: every element covered once); any other clause is reported and the
source is not treated as exact cover. Search: Algorithm X choosing the element with fewest candidate sets, depth-first,
in one process under a 10 s CPU clock (RLIMIT before reading). A cover found is mapped back through the orientation and
checked by verify_model on the original bytes. Nodes explored are reported for covers and for timeouts.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_aj2_algorithm_x W6DIR WORK
Written by Opus (Claude Opus 5.5) for todo.md task AJ2.
"""
from collections import defaultdict
import hashlib
from itertools import combinations
import json
from multiprocessing import Pool
from pathlib import Path
import resource
import subprocess
import sys
import time

OUT = Path('experiments/results/aj2-algorithm-x')
IDS = ('03080', '03118', '03172', '03190')


def structure(cnf):
    longs = [c for c in cnf if len(c) >= 3]
    sign = {}
    for c in longs:
        for l in c:
            if sign.setdefault(abs(l), 1 if l > 0 else -1) != (1 if l > 0 else -1):
                return None, 'mixed signs'
    X = defaultdict(set)                       # element -> sets
    Y = defaultdict(list)                      # set -> elements
    for e, c in enumerate(longs):
        for l in c:
            X[e].add(abs(l))
            Y[abs(l)].append(e)
    conflicts = set()
    for e, vs in X.items():
        for a, b in combinations(sorted(vs), 2):
            conflicts.add((a, b))
    others = []
    for c in cnf:
        if len(c) >= 3:
            continue
        if len(c) == 2 and all(sign.get(abs(l), 1) * (1 if l > 0 else -1) < 0 for l in c):
            a, b = sorted(abs(l) for l in c)
            if (a, b) in conflicts:
                continue
        others.append(c)
    return (X, Y, sign, others, len(conflicts)), None


def algorithm_x(X, Y, deadline, stats):
    sol = []

    def select(r):
        cols = []
        for j in Y[r]:
            for i in X[j]:
                for k in Y[i]:
                    if k != j:
                        X[k].discard(i)
            cols.append(X.pop(j))
        return cols

    def deselect(r, cols):
        for j in reversed(Y[r]):
            X[j] = cols.pop()
            for i in X[j]:
                for k in Y[i]:
                    if k != j:
                        X[k].add(i)

    def solve():
        stats['nodes'] += 1
        if stats['nodes'] % 4096 == 0 and time.process_time() > deadline:
            raise TimeoutError
        if not X:
            return True
        c = min(X, key=lambda e: len(X[e]))
        for r in sorted(X[c]):
            sol.append(r)
            cols = select(r)
            if solve():
                return True
            deselect(r, cols)
            sol.pop()
        return False
    sys.setrecursionlimit(100000)
    return list(sol) if solve() else None


def child(path, work, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    st, why = structure(cnf)
    if st is None:
        print(json.dumps(dict(result='no structure', why=why)))
        return
    X, Y, sign, others, nconf = st
    stats = dict(nodes=0)
    try:
        cover = algorithm_x(X, Y, time.process_time() + 9.5, stats)
    except TimeoutError:
        print(json.dumps(dict(result='timeout', nodes=stats['nodes'], elements=len(Y and X) , other_clauses=len(others), cpu=round(time.process_time(), 3))))
        return
    if cover is None:
        print(json.dumps(dict(result='no exact cover (search complete)', nodes=stats['nodes'], other_clauses=len(others), cpu=round(time.process_time(), 3))))
        return
    chosen = set(cover)
    nv = max(abs(l) for c in cnf for l in c)
    model = {v: ((v in chosen) if sign.get(v, 1) > 0 else (v not in chosen)) for v in range(1, nv + 1)}
    d = Path(work)
    (d / f'{name}.cnf').write_bytes(raw)
    p = d / f'{name}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=sorted(v for v, b in model.items() if b))))
    ok, w2 = VM.verify(p)
    print(json.dumps(dict(result='model' if ok else f'rejected {w2}', nodes=stats['nodes'], cover_size=len(cover), other_clauses=len(others), cpu=round(time.process_time(), 3))))


def one(item):
    sid, path, work = item
    pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_aj2_algorithm_x', 'child', path, work, sid], capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    return dict(id=sid, **(ev[-1] if ev else dict(result='timeout (clock)' if pr.returncode in (-24, -9, 152, 137) else f'error {pr.stderr[-160:]}')))


def main(w6, work):
    import os
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    led = {json.loads(l)['id']: json.loads(l) for l in open('experiments/results/ag1-complement-ledger/ledger.jsonl')}
    items = []
    for i in IDS:
        p = Path(w6) / 'src' / f'{i}.cnf'
        assert hashlib.sha256(p.read_bytes()).hexdigest() == led[i]['sha256'], i
        items.append((i, str(p), work))
    load0 = os.getloadavg()
    with Pool(2) as pool:
        rows = pool.map(one, items)
    for r in rows:
        r['name'] = led[r['id']]['name']
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(dict(load=[load0, os.getloadavg()], rows=rows), indent=1))
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    if sys.argv[1] == 'child':
        child(*sys.argv[2:5])
    else:
        main(*sys.argv[1:3])
