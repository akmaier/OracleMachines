"""X186: shaped-Hall SAT at a = 400 across noise rates: where does each method's time explode?

AB8: W6's sat_400_1_* / sat_400_2_* resist V89 CDCL and X160's adaptive probSAT for 120 s each; rate 0.5 needs 5-19 s.
Instances: V54.sat_instance(a = 400) (a planted perfect matching plus two random extra edges per left vertex; right
vertices at-most-one) with V54.noise at rates 0.5, 1, 1.5, 2 (noise clauses = rate x a, random 3-clauses consistent with
the planted matching), 5 seeds each ('x186:<rate>:<i>'), plus W6's four uncertified a = 400 sources.
Methods, each in its own process, 120 s CPU, every model checked against every clause:
  probsat   X160's adaptive-weight probSAT (seed 'x186:<id>')
  cdcl      V89 CDCL
  hall      a complete search over the matching structure recovered blind by X151.recognize: branch on the left vertex
            with the fewest live edges (each live edge in turn), propagate the noise clauses (unit propagation on edge
            variables) and the at-most-one / exactly-one structure, and prune every node at which the live edges admit no
            perfect matching (Hopcroft-Karp: Hall's condition, which CDCL cannot see); declines if recognition fails
Reported per rate and method: models found, CPU to model (median, max), and for hall the search nodes; the rate at which
each method stops finding models within 120 s.
Run from the repository root (scratchpad venv2's Python):
  python3 -m experiments.claude_x186_hall_sat_rates run W6DIR WORK
  python3 -m experiments.claude_x186_hall_sat_rates one METHOD CNF ID   (worker)
Written by Opus (Claude Opus 5.5) for todo.md task X186.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import time

OUT = Path('experiments/results/x186-hall-sat-rates')
LIMIT = 120
RATES = (0.5, 1, 1.5, 2)


def hall_search(cnf, deadline, stats):
    import experiments.claude_x151_matching_search as X151
    rec = X151.recognize(cnf)
    if rec is None:
        return 'declined'
    edge, noise, n = rec
    L = sorted({u for u, w in edge.values()})
    edges_of = defaultdict(list)
    var_into = defaultdict(list)
    for v, (u, w) in edge.items():
        edges_of[u].append(v)
        var_into[w].append(v)
    occ = defaultdict(list)
    for i, c in enumerate(noise):
        for l in c:
            occ[abs(l)].append(i)

    def propagate(val, queue):
        while queue:
            v, b = queue.pop()
            if v in val:
                if val[v] != b:
                    return False
                continue
            val[v] = b
            u, w = edge[v]
            if b:
                for x in edges_of[u]:
                    if x != v:
                        queue.append((x, False))
                for x in var_into[w]:
                    if x != v:
                        queue.append((x, False))
            else:
                live = [x for x in edges_of[u] if val.get(x) is not False]
                if not live:
                    return False
                if len(live) == 1:
                    queue.append((live[0], True))
            for i in occ[v]:
                c = noise[i]
                if any(val.get(abs(l)) == (l > 0) for l in c):
                    continue
                free = [l for l in c if abs(l) not in val]
                if not free:
                    return False
                if len(free) == 1:
                    queue.append((abs(free[0]), free[0] > 0))
        return True

    def perfect(val):
        """Hopcroft-Karp-free simple augmenting-path matching on live edges (|L| = 400, degree <= 3)."""
        match_r = {}
        adj = {u: [edge[x][1] for x in edges_of[u] if val.get(x) is not False] for u in L}
        for u in sorted(L, key=lambda u: len(adj[u])):
            seen = set()
            stack = [(u, iter(adj[u]))]
            path = []
            found = False
            while stack:
                x, it = stack[-1]
                nxt = next(it, None)
                if nxt is None:
                    stack.pop()
                    if path:
                        path.pop()
                    continue
                if nxt in seen:
                    continue
                seen.add(nxt)
                path.append((x, nxt))
                if nxt not in match_r:
                    for a, b in path:
                        match_r[b] = a
                    found = True
                    break
                stack.append((match_r[nxt], iter(adj[match_r[nxt]])))
            if not found:
                return False
        return True

    def dfs(val):
        stats['nodes'] += 1
        if time.process_time() > deadline:
            raise TimeoutError
        if not perfect(val):
            stats['hall_prunes'] += 1
            return None
        open_u = [u for u in L if not any(val.get(x) is True for x in edges_of[u])]
        if not open_u:
            if all(any(val.get(abs(l)) == (l > 0) for l in c) for c in noise):
                return val
            return None
        u = min(open_u, key=lambda u: sum(val.get(x) is not False for x in edges_of[u]))
        for x in [x for x in edges_of[u] if val.get(x) is not False]:
            v2 = dict(val)
            if propagate(v2, [(x, True)]):
                r = dfs(v2)
                if r is not None:
                    return r
        return None
    val = {}
    try:
        r = dfs(val)
    except (TimeoutError, RecursionError):
        return 'timeout'
    if r is None:
        return 'unsat'
    return {v: r.get(v, False) for v in range(1, max(abs(l) for c in cnf for l in c) + 1)}


def one(method, path, sid):
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (LIMIT + 30, LIMIT + 31))
    sys.setrecursionlimit(20000)
    sys.path.insert(0, 'verifier')
    import verify_model as VM
    cnf = [tuple(c) for c in VM.read_dimacs(Path(path).read_bytes())]
    t0 = time.process_time()
    stats = Counter()
    if method == 'probsat':
        import experiments.claude_x160_weighted_probsat as X160
        model, _ = X160.wprobsat(cnf, [1] * len(cnf), random.Random(f'x186:{sid}'), t0 + LIMIT, True)
        res = model if model is not None else 'timeout'
    elif method == 'cdcl':
        import experiments.claude_v89_fast_cdcl as V89
        import experiments.claude_v93_cdcl_slice as V93
        try:
            r = V93.run_slice(lambda: V89.cdcl(cnf, Counter()), LIMIT)
        except (V93.Slice, TimeoutError):
            r = None
        res = 'timeout' if not r else (r[1] if r[0] == 'SAT' else 'unsat')
    else:
        res = hall_search(cnf, t0 + LIMIT, stats)
    cpu = round(time.process_time() - t0, 2)
    if isinstance(res, dict):
        ok = all(any(res.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
        print(json.dumps(dict(result='model' if ok else 'bad_model', cpu=cpu, **stats)))
    else:
        print(json.dumps(dict(result=res, cpu=cpu, **stats)))


def run(w6, work):
    import experiments.claude_v54_shaped_hall as V54
    import experiments.claude_w6_cold_union as W6
    OUT.mkdir(parents=True, exist_ok=True)
    d = Path(work) / 'src'
    d.mkdir(parents=True, exist_ok=True)
    items = []
    for r in RATES:
        for i in range(5):
            rng = random.Random(f'x186:{r}:{i}')
            raw, var, model = V54.sat_instance(rng, 400)
            cnf = raw + V54.noise(rng, len(var), round(r * 400), model)
            p = d / f'sat400_r{r}_{i}.cnf'
            p.write_text(W6.dimacs([list(c) for c in cnf]))
            items.append(dict(id=p.stem, rate=r, path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    srcs = {s['aliases'][0]['name']: s['id'] for s in json.loads((Path(w6) / 'sources.json').read_text())}
    for nm in ('sat_400_1_0', 'sat_400_1_1', 'sat_400_2_0', 'sat_400_2_1'):
        items.append(dict(id=f'w6_{nm}', rate=float(nm.split('_')[2]), path=str(Path(w6) / 'src' / f'{srcs[nm]}.cnf')))
    jobs = [(i, m) for i in range(len(items)) for m in ('hall', 'probsat', 'cdcl')]

    def go(job):
        i, m = job
        pr = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'experiments.claude_x186_hall_sat_rates', 'one', m, items[i]['path'], items[i]['id']],
                            capture_output=True, text=True)
        ev = [json.loads(l) for l in pr.stdout.splitlines() if l.startswith('{')]
        return i, m, (ev[-1] if ev else dict(result='error', stderr=pr.stderr[-200:]))
    with ThreadPoolExecutor(4) as ex:
        for i, m, res in ex.map(go, jobs):
            items[i][m] = res
            print(json.dumps(dict(id=items[i]['id'], method=m, **res)), flush=True)
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in items))
    s = {}
    for r in RATES:
        rs = [x for x in items if x['rate'] == r and not x['id'].startswith('w6_')]
        s[str(r)] = {m: dict(models=sum(x[m]['result'] == 'model' for x in rs), n=len(rs),
                             cpu=sorted(x[m]['cpu'] for x in rs if x[m]['result'] == 'model'),
                             other=dict(Counter(x[m]['result'] for x in rs if x[m]['result'] != 'model'))) for m in ('hall', 'probsat', 'cdcl')}
    s['w6'] = {x['id']: {m: (x[m]['result'], x[m]['cpu']) for m in ('hall', 'probsat', 'cdcl')} for x in items if x['id'].startswith('w6_')}
    s['bad_models'] = sum(x[m]['result'] == 'bad_model' for x in items for m in ('hall', 'probsat', 'cdcl'))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        run(*sys.argv[2:4])
    else:
        one(*sys.argv[2:5])
