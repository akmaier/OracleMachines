"""AP12: AO9's shape-gated portfolio with an adaptive TabuCol budget -- stop after 300 consecutive non-improving
iterations (best conflict count not lowered), at most 3,000 in all -- same 220 decisions, every decline under 0.1 s?
Everything else is AO9's (shape test, route order, slices); compared by position with AO9's run.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_ap12_adaptive_tabucol
Written by Opus (Claude Opus 5.5) for todo.md task AP12.
"""
import json
from multiprocessing import Pool
import os
from pathlib import Path
import random
import time

OUT = Path('experiments/results/ap12-adaptive-tabucol')


def tabucol_adaptive(n, E, k, seed='al3:tabucol', max_iter=3000, patience=300):
    rng = random.Random(seed)
    adj = [[] for _ in range(n)]
    for a, b in E:
        adj[a].append(b)
        adj[b].append(a)
    col = [rng.randrange(k) for _ in range(n)]
    gamma = [[0] * k for _ in range(n)]
    for v in range(n):
        for w in adj[v]:
            gamma[v][col[w]] += 1
    conf = sum(gamma[v][col[v]] for v in range(n)) // 2
    best, since, tabu = conf, 0, {}
    for it in range(max_iter):
        if conf == 0:
            return {v: col[v] for v in range(n)}, it
        if since >= patience:
            return None, it
        bd, moves = None, []
        for v in range(n):
            if gamma[v][col[v]] == 0:
                continue
            for c in range(k):
                if c == col[v]:
                    continue
                delta = gamma[v][c] - gamma[v][col[v]]
                if tabu.get((v, c), -1) >= it and conf + delta > 0:
                    continue
                if bd is None or delta < bd:
                    bd, moves = delta, [(v, c)]
                elif delta == bd:
                    moves.append((v, c))
        if not moves:
            since += 1
            continue
        v, c = rng.choice(moves)
        old = col[v]
        for w in adj[v]:
            gamma[w][old] -= 1
            gamma[w][c] += 1
        col[v] = c
        conf += bd
        tabu[(v, old)] = it + int(0.6 * conf) + rng.randrange(10)
        if conf < best:
            best, since = conf, 0
        else:
            since += 1
    return None, max_iter


def tabucol_route(cnf):
    import experiments.claude_ak6_mycielski_route as AK6
    st, why = AK6.colouring_structure([tuple(c) for c in cnf])
    if st is None:
        return 'declined', why
    lits, adj, k = st
    E = [(u, v) for u in adj for v in adj[u] if u < v]
    col, _ = tabucol_adaptive(len(lits), E, k)
    if col is None:
        return 'declined', 'no colouring'
    val = {}
    for v, ls in enumerate(lits):
        for a, l in enumerate(ls):
            val[abs(l)] = (a == col[v]) == (l > 0)
    ok = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    return ('SAT' if ok else 'SAT_unchecked'), None


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_an8_portfolio as AN8
    import experiments.claude_ao9_shape_portfolio as AO9
    import experiments.claude_ak2_linear_chain as AK2
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_al8_clique_route as AL8
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_am12_graceful_sat_route as AM12
    cnf, name, truth = AM9.load(item)
    t0 = time.process_time()
    sh = AO9.shape(cnf)
    table = {'xor': [('linear', lambda c: (lambda r: (r[0]['result'], None))(AK2.arm('linear', c)))],
             'colouring': [('mycielski', lambda c: (AK6.timed(c)['result'], None)), ('clique', lambda c: AL8.route(c)[:2]),
                           ('tabucol', tabucol_route)],
             'graceful': [('parity', lambda c: (AL10.timed(c)['result'], None)), ('graceful_sat', AM12.route)],
             'other': []}
    spent, decision = time.process_time() - t0, None
    for rname, fn in table[sh]:
        res, cpu = AN8.slice_(fn, cnf)
        spent += cpu
        if res in ('SAT', 'UNSAT'):
            decision = (rname, res)
            break
    return dict(family=item['family'], name=name, truth=truth, shape=sh, portfolio=decision, cpu=round(spent, 4))


def main():
    import experiments.claude_an8_portfolio as AN8
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        rows = pool.map(one, AN8.items(), chunksize=2)
    ao9 = [json.loads(l) for l in open('experiments/results/ao9-shape-portfolio/run.jsonl')]
    eq = sum(((a['portfolio'] or [None, None])[1]) == ((b['portfolio'] or [None, None])[1]) for a, b in zip(ao9, rows))
    declines = [r['cpu'] for r in rows if r['portfolio'] is None]
    s = dict(load=os.getloadavg(), sources=len(rows), equal_to_ao9=eq, decisions=sum(r['portfolio'] is not None for r in rows),
             declines=len(declines), decline_max=max(declines), decline_over_0_1s=sum(d > 0.1 for d in declines),
             ao9_decline_max=max(r['cpu'] for r in ao9 if r['portfolio'] is None))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
