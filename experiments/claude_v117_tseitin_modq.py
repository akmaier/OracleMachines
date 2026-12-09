"""V117: Tseitin mod q at higher degree (q = 3, 5).

V105's family generalized: edge values in Z_q (one-hot, exactly-one over q
literals), vertex constraints sum_out - sum_in = c_v (mod q) by forbidden-tuple
clauses; UNSAT iff sum c_v != 0 on a connected graph; SAT controls with
sum c_v == 0. Degrees: q = 3 with d = 5, 6 (3^6 = 729 local tuples); q = 5
with d = 3, 4 (5^4 = 625). Sizes v = 20, 50, 100, 200 (v * d even). Routes:
V110's `linear_modq` for prime q (checked in-run), V89 CDCL; 10 CPU s each.

Run from the repository root: python3 -m experiments.claude_v117_tseitin_modq
Written by Opus (Claude Opus 5.5) for todo.md task V117.
"""
from itertools import combinations, product
import json
from pathlib import Path
import random

import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v110_random_3lin as V110

OUT = Path('experiments/results/claude-v117-tseitin-modq')


def tseitin_q(rng, v, d, q, sat):
    import networkx as nx
    while True:
        g = nx.random_regular_graph(d, v, seed=rng.randrange(10 ** 9))
        if nx.is_connected(g):
            break
    edges = sorted(tuple(sorted(e)) for e in g.edges())
    x = {(e, k): q * i + k + 1 for i, e in enumerate(edges) for k in range(q)}
    charge = [rng.randrange(q) for _ in range(v)]
    want = 0 if sat else rng.randrange(1, q)
    charge[0] = (charge[0] - sum(charge) + want) % q
    raw = []
    for e in edges:
        raw.append(tuple(x[(e, k)] for k in range(q)))
        raw += [(-x[(e, a)], -x[(e, b)]) for a, b in combinations(range(q), 2)]
    for u in range(v):
        inc = [(e, 1 if e[0] == u else -1) for e in edges if u in e]
        for vals in product(range(q), repeat=len(inc)):
            if sum(s * k for (e, s), k in zip(inc, vals)) % q != charge[u]:
                raw.append(tuple(-x[(e, k)] for (e, s), k in zip(inc, vals)))
    return raw


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(117)
    rows = []
    for q, ds in ((3, (5, 6)), (5, (3, 4))):
        for d in ds:
            for v in (20, 50, 100, 200):
                if (v * d) % 2:
                    continue
                for sat in (False, True):
                    raw = tseitin_q(rng, v, d, q, sat)
                    row = dict(q=q, d=d, v=v, truth=sat, clauses=len(raw))
                    for tag, r in (('linear', V110.route_for(q)), ('cdcl', V89.route)):
                        t = V89.safe_trial([tuple(c) for c in raw], sat, r)
                        row[tag] = t['answer'] is not None
                        row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                    rows.append(row)
                    print(json.dumps(row), flush=True)
    u = [r for r in rows if not r['truth']]
    s = dict(unsat=len(u), linear=sum(r['linear'] for r in u), cdcl=sum(r['cdcl'] for r in u),
             sat_certified=sum(r['linear'] for r in rows if r['truth']),
             first_linear_miss=[(r['q'], r['d'], r['v'], r['linear_cpu']) for r in u if not r['linear']][:5])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
