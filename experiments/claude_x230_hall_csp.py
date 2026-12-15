"""X230: shaped-Hall SAT at rate 2 as a CSP: one variable per left vertex (its matched right vertex, domain = its
neighbours), all-different with Regin's matching filter, and the noise clauses as constraints on those choices.

X151: local search restricted to perfect matchings finds no model (0 / 37); X193: Hall learning in CDCL does not move
rate >= 1; X217: probSAT needs ~19 s at a = 250 and ~35 s at a = 300 for half the runs. X225 / X228: 6 / 6 sat_*_2
sources stay uncertified at a = 275 / 325.
Here: X151.recognize splits the formula into the matching part (edge variable v -> (left u, right w)) and the noise
clauses; each noise literal is a condition on one left vertex's choice ((u = w) or (u != w)). Search: depth-first,
smallest domain first (ties: most noise occurrences), values in random order; propagation to a fixpoint of
  noise clauses  unit propagation over the choice literals (a literal is false when u = w is impossible, resp. forced)
  all-different  a maximum matching (repaired from the previous node), then Regin's filter: an edge (u, w) outside
                 the matching survives only if u and w's mate lie in one strongly connected component of the
                 alternating graph (left and right have equal size, so every right vertex is matched)
with restarts after a Luby-scaled number of failures (unit 64) and a fresh random value order per restart. A model
(all left vertices assigned) is written as edge variables true / false and checked by verify_model.verify on the
original bytes. On a timeout the near-miss reported is the deepest assignment's count of assigned left vertices.
Inputs: every shaped_hall sat_*_2_* source of the held-out panels given (X195 a = 300, X202 a = 250, X211 a = 350,
X215 a = 225, X225 a = 275, X228 a = 325; bytes from those runs' work directories, hashes checked against their
run.jsonl). 3 seeds per source, 10 s and 60 s caps (CPU includes parse, recognition and the model check).
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x230_hall_csp run WORK x225-heldout6=X225WORK x228-heldout7=X228WORK ...
Written by Opus (Claude Opus 5.5) for todo.md task X230.
"""
from collections import defaultdict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import sys
import time

OUT = Path('experiments/results/x230-hall-csp')
sys.setrecursionlimit(10000)


class Fail(Exception):
    pass


def luby(i):
    k = 1
    while (1 << k) - 1 < i:
        k += 1
    while (1 << k) - 1 != i:
        i -= (1 << (k - 1)) - 1
        k = 1
        while (1 << k) - 1 < i:
            k += 1
    return 1 << (k - 1)


def solve(edge, noise, n, rng, deadline):
    lits = [[(edge[abs(l)][0], edge[abs(l)][1], l > 0) for l in c] for c in noise]
    occ = defaultdict(list)
    for i, c in enumerate(lits):
        for u, w, s in c:
            occ[u].append(i)
    D0 = defaultdict(set)
    for u, w in edge.values():
        D0[u].add(w)
    D0 = {u: frozenset(D0[u]) for u in range(n)}
    stats = dict(nodes=0, fails=0, restarts=0, best=0)

    def noise_prop(D, queue):
        while queue:
            u = queue.pop()
            for i in occ[u]:
                live = []
                ok = False
                for (x, w, s) in lits[i]:
                    d = D[x]
                    if s:
                        if d == {w}:
                            ok = True
                            break
                        if w in d:
                            live.append((x, w, s))
                    else:
                        if w not in d:
                            ok = True
                            break
                        if d != {w}:
                            live.append((x, w, s))
                if ok:
                    continue
                if not live:
                    raise Fail
                if len(live) == 1:
                    x, w, s = live[0]
                    nd = frozenset({w}) if s else D[x] - {w}
                    if not nd:
                        raise Fail
                    if nd != D[x]:
                        D[x] = nd
                        queue.add(x)

    def matching(D, M):
        mate_r = {w: u for u, w in M.items() if w in D[u]}
        M = {u: w for w, u in mate_r.items()}
        for u0 in range(n):
            if u0 in M:
                continue
            prev, stack, seen = {}, [u0], {u0}
            found = None
            while stack and found is None:
                x = stack.pop()
                for w in D[x]:
                    if w in prev:
                        continue
                    prev[w] = x
                    y = mate_r.get(w)
                    if y is None:
                        found = w
                        break
                    if y not in seen:
                        seen.add(y)
                        stack.append(y)
            if found is None:
                raise Fail
            w = found
            while True:
                x = prev[w]
                nxt = M.get(x)
                M[x] = w
                mate_r[w] = x
                if x == u0:
                    break
                w = nxt
        return M

    def regin(D, M):
        # alternating graph on left vertices: u -> mate_r[w] for w in D[u], w != M[u]; same SCC => edge survives
        mate_r = {w: u for u, w in M.items()}
        succ = {u: [mate_r[w] for w in D[u] if w != M[u]] for u in range(n)}
        index, low, comp, st, on = {}, {}, {}, [], set()
        c = 0
        for root in range(n):
            if root in index:
                continue
            work = [(root, 0)]
            index[root] = low[root] = len(index)
            st.append(root)
            on.add(root)
            while work:
                v, i = work[-1]
                if i < len(succ[v]):
                    work[-1] = (v, i + 1)
                    w = succ[v][i]
                    if w not in index:
                        index[w] = low[w] = len(index)
                        st.append(w)
                        on.add(w)
                        work.append((w, 0))
                    elif w in on:
                        low[v] = min(low[v], index[w])
                else:
                    work.pop()
                    if work:
                        low[work[-1][0]] = min(low[work[-1][0]], low[v])
                    if low[v] == index[v]:
                        while True:
                            x = st.pop()
                            on.discard(x)
                            comp[x] = c
                            if x == v:
                                break
                        c += 1
        changed = set()
        for u in range(n):
            keep = frozenset(w for w in D[u] if w == M[u] or comp[mate_r[w]] == comp[u])
            if keep != D[u]:
                D[u] = keep
                changed.add(u)
        return changed

    def propagate(D, M, queue):
        while True:
            noise_prop(D, queue)
            M = matching(D, M)
            queue = regin(D, M)
            if not queue:
                return M

    budget = [0]

    def dfs(D, M):
        stats['nodes'] += 1
        if time.process_time() > deadline:
            raise TimeoutError
        free = [u for u in range(n) if len(D[u]) > 1]
        stats['best'] = max(stats['best'], n - len(free))
        if not free:
            return D
        u = min(free, key=lambda x: (len(D[x]), -len(occ[x])))
        vals = list(D[u])
        rng.shuffle(vals)
        for w in vals:
            D2 = dict(D)
            D2[u] = frozenset({w})
            try:
                M2 = propagate(D2, dict(M), {u})
            except Fail:
                stats['fails'] += 1
                budget[0] -= 1
                if budget[0] < 0:
                    raise
                continue
            r = dfs(D2, M2)
            if r is not None:
                return r
        return None

    D = dict(D0)
    M = propagate(D, {}, set(range(n)))
    i = 0
    while time.process_time() < deadline:
        i += 1
        budget[0] = 64 * luby(i)
        stats['restarts'] = i
        try:
            r = dfs(dict(D), dict(M))
        except Fail:
            continue
        except TimeoutError:
            return None, stats
        if r is not None:
            return r, stats
        return 'UNSAT', stats
    return None, stats


def one(args):
    sid, path, seed, cap, work = args
    sys.path.insert(0, 'verifier')
    import experiments.claude_x151_matching_search as X151
    import verify_model as VM
    raw = Path(path).read_bytes()
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    rec = X151.recognize(cnf)
    row = dict(id=sid, seed=seed, cap=cap, recognized=rec is not None)
    if rec is None:
        return row
    edge, noise, n = rec
    row.update(n=n, noise=len(noise))
    D, stats = solve(edge, noise, n, random.Random(f'x230:{sid}:{seed}'), t0 + cap)
    row.update(stats, cpu=round(time.process_time() - t0, 3))
    if D is None or D == 'UNSAT':
        row['result'] = 'timeout' if D is None else 'unsat_claimed'
        return row
    chosen = {(u, next(iter(D[u]))) for u in range(n)}
    true = sorted(v for v, e in edge.items() if e in chosen)
    name = f'{sid}_{seed}_{cap}'
    (Path(work) / f'{name}.cnf').write_bytes(raw)
    p = Path(work) / f'{name}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=hashlib.sha256(raw).hexdigest(), true=true)))
    ok, why = VM.verify(p)
    row.update(result='model' if ok else f'rejected {why}', cpu_with_check=round(time.process_time() - t0, 3))
    return row


def run(work, *pairs):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    srcs = []
    for res, w in (x.split('=') for x in pairs):
        for r in map(json.loads, open(f'experiments/results/{res}/run.jsonl')):
            if r['id'].startswith('shaped_hall__sat_') and r['id'].split('_')[-2] == '2':
                p = Path(w) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                srcs.append((f"{res.split('-')[0]}:{r['id']}", str(p)))
    cfgs = [(sid, p, seed, cap, work) for cap in (10, 60) for sid, p in srcs for seed in range(3)]
    rows = []
    with Pool(3, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, cfgs):
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: (r['cap'], r['id'], r['seed']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    s = dict(sources=len(srcs), runs=len(rows),
             models={c: sum(r.get('result') == 'model' for r in rows if r['cap'] == c) for c in (10, 60)},
             sources_with_model={c: sorted({r['id'] for r in rows if r['cap'] == c and r.get('result') == 'model'}) for c in (10, 60)},
             rejected=[r for r in rows if str(r.get('result', '')).startswith('rejected') or r.get('result') == 'unsat_claimed'],
             model_cpu={c: sorted(r['cpu'] for r in rows if r['cap'] == c and r.get('result') == 'model') for c in (10, 60)},
             near_miss_timeouts=[(r['id'], r['seed'], r['cap'], r.get('best'), r.get('n'), r.get('nodes'), r.get('restarts'))
                                 for r in rows if r.get('result') == 'timeout'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], *sys.argv[3:])
    else:
        print(json.dumps(one((sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]))))
