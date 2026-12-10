"""X34: group-preserving local search for exactly-one-heavy SAT sources.

X28's WalkSAT failed on exact4_sat and random_sat (84 .. 198 exactly-one
groups): random flips break the groups faster than they repair them. Here
the exactly-one groups are detected (V96.groups; a variable-disjoint subset
is kept greedily) and every assignment keeps exactly one member of each
group true. A move repairs an unsatisfied clause c by making one of its
literals l true:
  l's variable is free            flip it
  l is a member of a group        make l the group's true member (two flips)
  l is the negation of a member   make another member of that group true
                                  (the one with the fewest new unsatisfied clauses)
with probability 0.5 a random literal of c, else the move with the fewest
newly unsatisfied clauses; restart every 100 * n moves; seed = crc32 of the
source id.
Sources: X21's 6 open exactly-one-heavy SAT sources (exact4_sat_164 and
random_sat_120 / 198, with renamings; W6's prepared directory) and 12 fresh
instances from the same generators (V98.exact4 at n = 84, 164 and
V101.random_family at n = 120, 198; seed 34034; 3 each).
Arms, each ONE cold process (RLIMIT_CPU = 10 s, model check on the original
bytes inside): 'walksat' (X28's), 'group' (this) and 'exact_cover' (added
after the first run showed every clause is a group clause and every
variable lies in 3 or 4 groups -- a pure exact-cover problem): Knuth's
Algorithm X with groups as columns and literals as rows.

Run from the repository root (scratchpad venv's Python):
  python3 -m experiments.claude_x34_group_walksat run W6DIR WORKDIR [JOBS]
  python3 -m experiments.claude_x34_group_walksat one CNF OUTDIR NAME SEED   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X34.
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

OUT = Path('experiments/results/x34-group-walksat')


def group_walksat(cnf, rng, stats):
    import experiments.claude_v96_parity_principle as V96
    gs, used = [], set()
    for g in V96.groups(cnf):
        vs = {abs(l) for l in g}
        if not vs & used:
            gs.append(list(g))
            used |= vs
    member = {}
    for gi, g in enumerate(gs):
        for l in g:
            member[abs(l)] = gi
    gset = {frozenset(c) for g in gs for c in [tuple(g)] + [(-a, -b) for i, a in enumerate(g) for b in g[i + 1:]]}
    work = [c for c in cnf if frozenset(c) not in gset]
    vs = sorted({abs(l) for c in cnf for l in c})
    occ = {v: [] for v in vs}
    for i, c in enumerate(work):
        for l in c:
            occ[abs(l)].append(i)
    n = len(vs)

    def true(l, val):
        return val[abs(l)] == (l > 0)

    while True:
        val = {v: rng.random() < 0.5 for v in vs}
        for g in gs:                                  # exactly one member true
            pick = rng.randrange(len(g))
            for k, l in enumerate(g):
                val[abs(l)] = (l > 0) == (k == pick)
        unsat = {i for i, c in enumerate(work) if not any(true(l, val) for l in c)}

        def apply(flips):
            touched = set()
            for v in flips:
                val[v] = not val[v]
                touched.update(occ[v])
            for i in touched:
                if any(true(l, val) for l in work[i]):
                    unsat.discard(i)
                else:
                    unsat.add(i)

        def cost(flips):
            touched = set()
            for v in flips:
                touched.update(occ[v])
            for v in flips:
                val[v] = not val[v]
            c = sum(1 for i in touched if not any(true(l, val) for l in work[i]))
            for v in flips:
                val[v] = not val[v]
            return c

        def moves_for(l):
            v = abs(l)
            if v not in member:
                return [[v]]
            g = gs[member[v]]
            cur = next(abs(x) for x in g if true(x, val))
            if true(l, val):
                return []
            if l in g:                                # make l the true member
                return [[cur, v]] if cur != v else []
            return [[cur, abs(x)] for x in g if abs(x) != cur]   # l = -member: move the true member elsewhere
        for _ in range(100 * n):
            if not unsat:
                return val
            c = work[rng.choice(tuple(unsat))]
            cand = [m for l in c for m in moves_for(l)]
            if not cand:
                continue
            m = rng.choice(cand) if rng.random() < 0.5 else min(cand, key=cost)
            apply(m)
            stats['moves'] += 1
        stats['restarts'] += 1


def exact_cover(cnf, stats):
    """Knuth's Algorithm X (dict-of-sets form). Columns = the exactly-one groups (V96), rows = literals; a
    row covers the groups it occurs in. Applies only when every clause is a group clause or a pairwise
    exclusion of one (pure exact cover); otherwise None. Chosen literals true, all others false."""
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
        return None                                   # a variable occurs with both signs across groups
    X = {gi: set() for gi in range(len(gs))}
    for l, cols in rows.items():
        for c in cols:
            X[c].add(l)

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

    sol = []

    def solve():
        if not X:
            return True
        c = min(X, key=lambda j: len(X[j]))
        for r in list(X[c]):
            stats['nodes'] += 1
            sol.append(r)
            cols = select(r)
            if solve():
                return True
            deselect(r, cols)
            sol.pop()
        return False
    sys.setrecursionlimit(10000)
    if not solve():
        return 'UNSAT'
    chosen = set(sol)
    return {abs(l): (l > 0) == (l in chosen) for l in rows}


def worker_xc(cnf_path, outdir, name):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    stats = Counter()
    model = exact_cover(cnf, stats)
    if not isinstance(model, dict):
        print(json.dumps(dict(result='declined' if model is None else 'wrong', nodes=stats['nodes'],
                              cpu=round(time.process_time(), 3))), flush=True)
        return
    p = Path(outdir) / f'{name}.model.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                 true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    print(json.dumps(dict(result='certified' if ok else 'invalid', reason=why, nodes=stats['nodes'],
                          cpu=round(time.process_time(), 3))), flush=True)


def worker(cnf_path, outdir, name, seed):
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    raw = Path(cnf_path).read_bytes()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    stats = Counter()
    model = group_walksat(cnf, random.Random(int(seed)), stats)
    p = Path(outdir) / f'{name}.model.json'
    (Path(outdir) / f'{name}.cnf').write_bytes(raw)
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(),
                                 true=sorted(v for v, b in model.items() if b))))
    ok, why = VM.verify(p)
    print(json.dumps(dict(result='certified' if ok else 'invalid', reason=why, moves=stats['moves'],
                          restarts=stats['restarts'], cpu=round(time.process_time(), 3))), flush=True)


def prepare(w6dir, wd):
    import experiments.claude_v98_parity_heldout as V98
    import experiments.claude_v101_count3 as V101
    import experiments.claude_w6_cold_union as W6
    wd = Path(wd)
    (wd / 'src').mkdir(parents=True, exist_ok=True)
    srcs = []
    x21 = json.loads(Path('experiments/results/x21-open-census/run.json').read_text())['rows']
    for r in x21:
        if r['truth'] is True and r['label'].startswith('open') and ('exact4' in r['name'] or 'random_sat' in r['name']):
            (wd / 'src' / f'x21_{r["id"]}.cnf').write_bytes((Path(w6dir) / 'src' / f'{r["id"]}.cnf').read_bytes())
            srcs.append(dict(id=f'x21_{r["id"]}', name=r['name'], origin='x21'))
    rng = random.Random(34034)
    for fam, fn, ns in (('exact4_sat', V98.exact4, (84, 164)), ('random_sat', V101.random_family, (120, 198))):
        for n in ns:
            for s in range(3):
                raw = fn(rng, n, True)
                sid = f'fresh_{fam}_{n}_{s}'
                (wd / 'src' / f'{sid}.cnf').write_bytes(W6.dimacs([list(c) for c in raw]).encode())
                srcs.append(dict(id=sid, name=f'{fam}_{n}_seed{s}', origin='fresh'))
    (wd / 'sources.json').write_text(json.dumps(srcs))
    return srcs


def attempt(wd, src, arm, d):
    seed = zlib.crc32(f'x34:{src["id"]}'.encode())
    path = str(Path(wd) / 'src' / f'{src["id"]}.cnf')
    cmd = ([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x34_group_walksat', 'one', path, str(d), f'{src["id"]}_group', str(seed)]
           if arm == 'group' else
           [sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x34_group_walksat', 'xc', path, str(d), f'{src["id"]}_xc']
           if arm == 'exact_cover' else
           [sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x28_local_search', 'one', 'walksat', path, str(d), f'{src["id"]}_walksat', str(seed)])
    t0 = time.time()
    pr = subprocess.run(cmd, capture_output=True, text=True)
    ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
    fin = next((e for e in ev if 'result' in e), None)
    row = dict(src, arm=arm, seed=seed, wall=round(time.time() - t0, 2))
    row.update(fin if fin else dict(result='timeout' if pr.returncode in (-24, -9, 152, 137) else 'error', cpu=10.0,
                                    stderr=None if pr.returncode in (-24, -9) else pr.stderr[-300:]))
    return row


def run(w6dir, wd, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    d = OUT / 'models'
    d.mkdir(exist_ok=True)
    srcs = prepare(w6dir, wd)
    with ThreadPoolExecutor(jobs) as ex:
        rows = list(ex.map(lambda t: attempt(wd, *t, d), [(s, a) for s in srcs for a in ('walksat', 'group', 'exact_cover')]))
    for r in rows:
        print(json.dumps({k: r.get(k) for k in ('name', 'origin', 'arm', 'result', 'moves', 'flips', 'nodes', 'cpu')}), flush=True)
    s = {f'{o}|{a}': dict(n=sum(r['origin'] == o and r['arm'] == a for r in rows),
                          certified=sum(r['origin'] == o and r['arm'] == a and r['result'] == 'certified' for r in rows),
                          invalid=sum(r['origin'] == o and r['arm'] == a and r['result'] == 'invalid' for r in rows))
         for o in ('x21', 'fresh') for a in ('walksat', 'group', 'exact_cover')}
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'one':
        worker(*sys.argv[2:6])
    elif sys.argv[1] == 'xc':
        worker_xc(*sys.argv[2:5])
    else:
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 2)
