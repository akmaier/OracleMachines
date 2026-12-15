"""X241: X230's Hall CSP with dom/wdeg branching (failure-weighted noise clauses) on the rate-2 shaped-Hall residual.

X230: the CSP over the left vertices' choices (Regin's all-different filter, noise-clause propagation, smallest domain
first, Luby restarts) models 34 / 36 rate-2 sources in 60 s; X237-X243: rate 2 at a >= 285 is its frontier (1-3 of 4
within the route's 4 s). Here (solve_wdeg; X230 unchanged): every noise clause starts with weight 1, a clause that
becomes empty during propagation gains 1, and the branching variable minimises |domain| / (1 + sum of its noise
clauses' weights), ties random. Weights persist across restarts. Everything else is X230's solve.
Run: X230's solve vs solve_wdeg, 3 seeds, caps 10 s and 60 s (CPU incl. parse, recognition and the model check; models
checked by verify_model on the original bytes), on
  residual  every rate-2 shaped-Hall SAT source left uncertified by the candidate on X237 / X239 / X240 / X243, and
            X230's two 60 s failures (X202 sat_250_2_4, X225 sat_275_2_1)
  fresh     V54 rate-2 SAT instances at a = 300 / 350 / 400, 3 each (seed 'x241:fresh')
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x241_csp_wdeg run WORK x202-heldout3=DIR x225-heldout6=DIR x237-heldout8=DIR ...
Written by Opus (Claude Opus 5.5) for todo.md task X241.
"""
from collections import defaultdict
import hashlib
import json
from multiprocessing import Pool
from pathlib import Path
import random
import sys
import time

from experiments.claude_x230_hall_csp import Fail, luby

OUT = Path('experiments/results/x241-csp-wdeg')
sys.setrecursionlimit(10000)
KEEP = ('x202-heldout3:shaped_hall__sat_250_2_4', 'x225-heldout6:shaped_hall__sat_275_2_1')


def solve_wdeg(edge, noise, n, rng, deadline):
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
    weight = [1] * len(lits)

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
                    raise Fail(i)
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
        u = min(free, key=lambda x: (len(D[x]) / (1 + sum(weight[i] for i in occ[x])), rng.random()))
        vals = list(D[u])
        rng.shuffle(vals)
        for w in vals:
            D2 = dict(D)
            D2[u] = frozenset({w})
            try:
                M2 = propagate(D2, dict(M), {u})
            except Fail as e:
                if e.args:
                    weight[e.args[0]] += 1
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




def one(cfg):
    sid, path, seed, cap, alg, work, raw_hex = cfg
    sys.path.insert(0, 'verifier')
    import experiments.claude_x151_matching_search as X151
    import experiments.claude_x230_hall_csp as X230
    import verify_model as VM
    raw = Path(path).read_bytes() if path else bytes.fromhex(raw_hex)
    t0 = time.process_time()
    cnf = [tuple(c) for c in VM.read_dimacs(raw)]
    rec = X151.recognize(cnf)
    row = dict(id=sid, seed=seed, cap=cap, alg=alg, recognized=rec is not None)
    if rec is None:
        return row
    edge, noise, n = rec
    fn = X230.solve if alg == 'x230' else solve_wdeg
    D, stats = fn(edge, noise, n, random.Random(f'x241:{sid}:{seed}'), t0 + cap)
    row.update(stats, n=n, cpu=round(time.process_time() - t0, 3))
    if D is None or D == 'UNSAT':
        row['result'] = 'timeout' if D is None else 'unsat_claimed'
        return row
    chosen = {(u, next(iter(D[u]))) for u in range(n)}
    h = hashlib.sha256(raw).hexdigest()
    nm = f'{h[:12]}_{alg}_{seed}_{cap}'
    d = Path(work)
    (d / f'{nm}.cnf').write_bytes(raw)
    p = d / f'{nm}.model.json'
    p.write_text(json.dumps(dict(format='oracle-model-1', cnf_sha256=h, true=sorted(v for v, e in edge.items() if e in chosen))))
    ok, why = VM.verify(p)
    row['result'] = 'model' if ok else f'rejected {why}'
    for q in d.glob(f'{nm}.*'):
        q.unlink()
    return row


def fresh():
    import experiments.claude_v54_shaped_hall as V54
    out = []
    rng = random.Random('x241:fresh')
    for a in (300, 350, 400):
        for i in range(3):
            raw, var, model = V54.sat_instance(rng, a)
            cnf = raw + V54.noise(rng, len(var), 2 * a, model)
            nv = max(abs(l) for c in cnf for l in c)
            b = (f'p cnf {nv} {len(cnf)}\n' + ''.join(' '.join(map(str, c)) + ' 0\n' for c in cnf)).encode()
            out.append((f'fresh:sat_{a}_2_{i}', b))
    return out


def run(work, *pairs):
    OUT.mkdir(parents=True, exist_ok=True)
    Path(work).mkdir(parents=True, exist_ok=True)
    srcs = []
    for res, d in (x.split('=') for x in pairs):
        rows = [json.loads(l) for l in open(f'experiments/results/{res}/run.jsonl')]
        arms = [a for a in rows[0] if isinstance(rows[0][a], dict) and 'result' in rows[0][a] and a != 'v7j']
        for r in rows:
            if not (r['id'].startswith('shaped_hall__sat_') and r['id'].split('_')[-2] == '2'):
                continue
            sid = f"{res}:{r['id']}"
            if sid in KEEP or (res not in ('x202-heldout3', 'x225-heldout6') and all(r[a]['result'] != 'certified' for a in arms)):
                p = Path(d) / 'src' / f"{r['id']}.cnf"
                assert hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256'], r['id']
                srcs.append((sid, str(p), ''))
    srcs += [(sid, '', b.hex()) for sid, b in fresh()]
    cfgs = [(sid, p, s, cap, alg, work, hx) for cap in (10, 60) for sid, p, hx in srcs for s in range(3) for alg in ('x230', 'wdeg')]
    rows = []
    with Pool(3, maxtasksperchild=1) as pool:
        for r in pool.imap_unordered(one, cfgs):
            rows.append(r)
            print(json.dumps(r), flush=True)
    rows.sort(key=lambda r: (r['cap'], r['id'], r['alg'], r['seed']))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    ids = sorted({r['id'] for r in rows})
    keys = [(alg, cap) for alg in ('x230', 'wdeg') for cap in (10, 60)]
    s = dict(sources=ids, runs=len(rows),
             models={f'{a}_{c}': sum(r.get('result') == 'model' for r in rows if (r['alg'], r['cap']) == (a, c)) for a, c in keys},
             sources_with_model={f'{a}_{c}': sum(any(r.get('result') == 'model' for r in rows if r['id'] == i and (r['alg'], r['cap']) == (a, c)) for i in ids) for a, c in keys},
             per_source={i: {f'{a}_{c}': [r.get('cpu') if r.get('result') == 'model' else ['best', r.get('best'), r.get('n')] for r in rows if r['id'] == i and (r['alg'], r['cap']) == (a, c)]
                             for a, c in keys} for i in ids},
             rejected=[r for r in rows if str(r.get('result', '')).startswith('rejected') or r.get('result') == 'unsat_claimed'])
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != 'per_source'}, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(sys.argv[2], *sys.argv[3:])
