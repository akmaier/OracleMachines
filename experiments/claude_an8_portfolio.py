"""AN8: complement audit of a portfolio of the day's routes in front of the union.
Portfolio (in order, each in its own 10 s CPU slice; the first checked decision wins): AK2 linear, AK6 Mycielski, AL8
clique, AL10 parity, AM12 graceful SAT, and a TabuCol colouring route (AK6's colouring-structure recovery, then
AL3.tabucol with k colours and at most 3,000 iterations; a found colouring is written as a model and checked on every
clause). On a portfolio decline the union's recorded decision on the same bytes is used (panels' eval.jsonl / AK11's
run.jsonl / AK5's run.jsonl); for AD4 / AK2 sources without a union record the union is counted as undecided.
Sources: AM9's 196 + AM4 (5) + AM10 (5) + AN4 (14) = 220. Reported: per family the union's decisions, the portfolio +
union decisions, wrong answers, and the portfolio's decline time per source (the time added in front of the union).
Prediction: strictly more decisions than the union, 0 wrong, at most 0.2 s added per declined source.
Run from the repository root (scratchpad venv2's Python): python3 -m experiments.claude_an8_portfolio
Written by Opus (Claude Opus 5.5) for todo.md task AN8.
"""
from collections import Counter, defaultdict
import importlib
import json
from multiprocessing import Pool
import os
from pathlib import Path
import time

OUT = Path('experiments/results/an8-portfolio')
EXTRA = [('AM4', 'experiments.claude_am4_knights_tour', 'am4', 'am4-knights-tour'),
         ('AM10', 'experiments.claude_am10_graceful_complete', 'am10', 'am10-graceful-complete'),
         ('AN4', 'experiments.claude_an4_costas', 'an4', 'an4-costas')]


def items():
    import experiments.claude_am9_route_matrix as AM9
    out = AM9.items()
    for fam, mod, tag, res in EXTRA:
        M = importlib.import_module(mod)
        for meta, _ in M.instances():
            out.append(dict(family=fam, meta=meta, truth=meta['truth'], mod=mod, tag=tag, res=res))
    return out


def tabucol_route(cnf):
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_al3_constructive_sat as AL3
    st, why = AK6.colouring_structure([tuple(c) for c in cnf])
    if st is None:
        return 'declined', why
    lits, adj, k = st
    E = [(u, v) for u in adj for v in adj[u] if u < v]
    col, _ = AL3.tabucol(len(lits), E, k, max_iter=3000)
    if col is None:
        return 'declined', 'no colouring in 3,000 iterations'
    val = {}
    for v, ls in enumerate(lits):
        for a, l in enumerate(ls):
            val[abs(l)] = (a == col[v]) == (l > 0)
    ok = all(any(val.get(abs(l), False) == (l > 0) for l in c) for c in cnf)
    return ('SAT' if ok else 'SAT_unchecked'), None


def slice_(fn, cnf):
    import experiments.claude_v93_cdcl_slice as V93
    t = time.process_time()
    try:
        r = V93.run_slice(lambda: fn(cnf), 10.0)
    except V93.Slice:
        r = None
    return (r or ('timeout', None))[0], round(time.process_time() - t, 3)


def one(item):
    import experiments.claude_am9_route_matrix as AM9
    import experiments.claude_ak2_linear_chain as AK2
    import experiments.claude_ak6_mycielski_route as AK6
    import experiments.claude_al8_clique_route as AL8
    import experiments.claude_al10_parity_route as AL10
    import experiments.claude_am12_graceful_sat_route as AM12
    cnf, name, truth = AM9.load(item)
    routes = [('linear', lambda c: (lambda r: (r[0]['result'], None))(AK2.arm('linear', c))),
              ('mycielski', lambda c: (AK6.timed(c)['result'], None)),
              ('clique', lambda c: AL8.route(c)[:2]),
              ('parity', lambda c: (AL10.timed(c)['result'], None)),
              ('graceful_sat', AM12.route),
              ('tabucol', tabucol_route)]
    spent, decision = 0.0, None
    for rname, fn in routes:
        res, cpu = slice_(fn, cnf)
        spent += cpu
        if res in ('SAT', 'UNSAT'):
            decision = (rname, res)
            break
    return dict(family=item['family'], name=name, truth=truth, portfolio=decision, portfolio_cpu=round(spent, 3))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        rows = pool.map(one, items(), chunksize=2)
    union = {}
    ok = lambda r: r['result'] == 'certified' and str(r.get('replay', '')).endswith('ok')
    import experiments.claude_am9_route_matrix as AM9
    for fam, _, _, res in AM9.BLINDED + [(f, m, t, r) for f, m, t, r in EXTRA]:
        for r in map(json.loads, open(f'experiments/results/{res}/eval.jsonl')):
            union[r['name']] = ok(r)
    for r in map(json.loads, open('experiments/results/ak11-route-audit/run.jsonl')):
        union[r['file']] = r['union']['decided']
    by = defaultdict(lambda: Counter())
    for r in rows:
        u = bool(union.get(r['name'], False))
        p = r['portfolio'] is not None
        right = p and ((r['portfolio'][1] == 'SAT') == bool(r['truth']))
        by[r['family']]['sources'] += 1
        by[r['family']]['union'] += u
        by[r['family']]['portfolio_plus_union'] += (p and right) or u
        by[r['family']]['portfolio_fired'] += p
        by[r['family']]['wrong'] += p and not right
    s = dict(load=os.getloadavg(), sources=len(rows), by_family={f: dict(c) for f, c in sorted(by.items())},
             totals=dict(union=sum(c['union'] for c in by.values()), portfolio_plus_union=sum(c['portfolio_plus_union'] for c in by.values()),
                         wrong=sum(c['wrong'] for c in by.values())),
             decline_cpu=dict(max=max(r['portfolio_cpu'] for r in rows if r['portfolio'] is None),
                              over_0_2s=sum(r['portfolio_cpu'] > 0.2 for r in rows if r['portfolio'] is None),
                              declined=sum(r['portfolio'] is None for r in rows)),
             fired_by_route=dict(Counter(r['portfolio'][0] for r in rows if r['portfolio'])))
    (OUT / 'run.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    (OUT / 'run.json').write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
