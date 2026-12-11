"""X40: exact-cover search with randomized ties and restarts (after X34).

X34's Algorithm X certified exact4 at n = 84 and random_sat at n = 120 but
timed out on exact4_164 and random_sat_198. Here the same exact-cover model
(columns = exactly-one groups, rows = literals; pure exact cover checked)
is searched with:
  ties      among the columns of minimum remaining size, one is chosen at
            random; rows of the chosen column are tried in random order
  restarts  Luby sequence (1, 1, 2, 1, 1, 2, 4, ...) times 2,000 nodes per
            run, a fresh random order each run (seed = crc32 of the source id)
until the cold 10 s clock (RLIMIT_CPU, model check on the original bytes
inside). Inputs: X34's 10 open sources (X21's exact4_164 / random_sat_198
with renamings; fresh exact4_164 x 3, random_sat_198 x 2, random_sat_120
seed 2) and 12 fresh instances at the same sizes (V98.exact4 n = 164 and
V101.random_family n = 198, seed 40040, 6 each). Comparator: X34's
deterministic Algorithm X (re-run on the fresh 12 here).

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x40_exact_cover_restarts run X34WORKDIR WORKDIR [JOBS]
  python3 -m experiments.claude_x40_exact_cover_restarts one CNF OUTDIR NAME SEED   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X40.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import resource
import subprocess
import sys
import time
import zlib

OUT = Path('experiments/results/x40-exact-cover-restarts')


def luby(i):
    k = 1
    while (1 << k) - 1 < i:
        k += 1
    while True:
        if i == (1 << k) - 1:
            return 1 << (k - 1)
        i -= (1 << (k - 1)) - 1
        k = 1
        while (1 << k) - 1 < i:
            k += 1


def search(cnf, rng, stats, unit=2000):
    import experiments.claude_v96_parity_principle as V96
    gs = V96.groups(cnf)
    gcl = {frozenset(g) for g in gs} | {frozenset((-a, -b)) for g in gs for i, a in enumerate(g) for b in g[i + 1:]}
    if any(frozenset(c) not in gcl for c in cnf):
        return None
    rows = {}
    for gi, g in enumerate(gs):
        for l in g:
            rows.setdefault(l, set()).add(gi)
    if any(-l in rows for l in rows):
        return None
    sys.setrecursionlimit(10000)

    class Budget(Exception):
        pass
    run = 0
    while True:
        run += 1
        limit = luby(run) * unit
        X = {gi: set() for gi in range(len(gs))}
        for l, cols in rows.items():
            for c in cols:
                X[c].add(l)
        sol, nodes = [], [0]

        def select(r):
            cols = []
            for j in rows[r]:
                for i in X[j]:
                    for k in rows[i]:
                        if k != j:
                            X[k].discard(i)
                cols.append(X.pop(j))
            return cols

        def deselect(r, cols):
            for j in reversed(list(rows[r])):
                X[j] = cols.pop()
                for i in X[j]:
                    for k in rows[i]:
                        if k != j:
                            X[k].add(i)

        def solve():
            if not X:
                return True
            mn = min(len(v) for v in X.values())
            c = rng.choice([j for j, v in X.items() if len(v) == mn])
            cand = list(X[c])
            rng.shuffle(cand)
            for r in cand:
                nodes[0] += 1
                if nodes[0] > limit:
                    raise Budget
                sol.append(r)
                cols = select(r)
                if solve():
                    return True
                deselect(r, cols)
                sol.pop()
            return False
        try:
            found = solve()
        except Budget:
            stats['restarts'] += 1
            stats['nodes'] += nodes[0]
            continue
        stats['nodes'] += nodes[0]
        if not found:
            return 'UNSAT'
        chosen = set(sol)
        return {abs(l): (l > 0) == (l in chosen) for l in rows}


def worker(cnf_path, outdir, name, seed):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    stats = Counter()
    model = search(cnf, random.Random(int(seed)), stats)
    if not isinstance(model, dict):
        print(json.dumps(dict(result='declined' if model is None else 'unsat_claimed', cpu=round(time.process_time(), 3), **stats)), flush=True)
        return
    p = Path(outdir) / f'{name}.model.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                 true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    print(json.dumps(dict(result='certified' if ok else 'invalid', reason=why, cpu=round(time.process_time(), 3), **stats)), flush=True)


def attempt(path, sid, arm, d):
    seed = zlib.crc32(f'x40:{sid}'.encode())
    cmd = ([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x40_exact_cover_restarts', 'one', path, str(d), f'{sid}_{arm}', str(seed)]
           if arm == 'restarts' else
           [sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x34_group_walksat', 'xc', path, str(d), f'{sid}_{arm}'])
    pr = subprocess.run(cmd, capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'result' in e), None)
    return fin if fin else dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', cpu=10.0)


def run(x34dir, wd, jobs):
    import experiments.claude_v98_parity_heldout as V98
    import experiments.claude_v101_count3 as V101
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'models'
    d.mkdir(exist_ok=True)
    wd = Path(wd)
    (wd / 'src').mkdir(parents=True, exist_ok=True)
    x34 = json.loads(Path('experiments/results/x34-group-walksat/run.json').read_text())['rows']
    srcs = [dict(id=r['id'], name=r['name'], origin='x34_open', path=str(Path(x34dir) / 'src' / f'{r["id"]}.cnf'))
            for r in x34 if r['arm'] == 'exact_cover' and r['result'] == 'timeout']
    rng = random.Random(40040)
    for fam, fn, n in (('exact4_sat', V98.exact4, 164), ('random_sat', V101.random_family, 198)):
        for s in range(6):
            raw = fn(rng, n, True)
            sid = f'fresh_{fam}_{n}_{s}'
            (wd / 'src' / f'{sid}.cnf').write_bytes(W6.dimacs([list(c) for c in raw]).encode())
            srcs.append(dict(id=sid, name=f'{fam}_{n}_seed{s}', origin='fresh', path=str(wd / 'src' / f'{sid}.cnf')))
    items = [(s, 'restarts') for s in srcs] + [(s, 'algorithm_x') for s in srcs if s['origin'] == 'fresh']
    with ThreadPoolExecutor(jobs) as ex:
        res = list(ex.map(lambda t: attempt(t[0]['path'], t[0]['id'], t[1], d), items))
    rows = [dict(s, arm=a, **r) for (s, a), r in zip(items, res)]
    for r in rows:
        print(json.dumps({k: r.get(k) for k in ('name', 'origin', 'arm', 'result', 'restarts', 'nodes', 'cpu')}), flush=True)
    s = {f'{o}|{a}': dict(n=sum(r['origin'] == o and r['arm'] == a for r in rows),
                          certified=sum(r['origin'] == o and r['arm'] == a and r['result'] == 'certified' for r in rows),
                          invalid=sum(r['origin'] == o and r['arm'] == a and r['result'] == 'invalid' for r in rows))
         for o, a in (('x34_open', 'restarts'), ('fresh', 'restarts'), ('fresh', 'algorithm_x'))}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    else:
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 2)
