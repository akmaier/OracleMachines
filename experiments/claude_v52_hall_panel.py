"""V52: a held-out panel for the Hall certificates, frozen before inspection.

Families (seed 20261217):
  weak_php[m,n]   m = 2n / 3n pigeons, n holes (UNSAT)
  planted[a]      left-perfect matching CNF on a random bipartite graph with a
                  planted deficient set (s left vertices whose neighbours lie in
                  s - 1 right vertices) -- UNSAT; a = 20, 50, 100, 200
  near_miss[a]    same construction with the deficient set given s neighbours
                  (deficiency 0) -- truth by networkx maximum matching
  noisy[a]        planted + a random 3-clauses over the edge variables
                  (truth by Z3)
  tiling[m]       domino exact cover of an m x m grid with random cells
                  removed so that colours are unbalanced (UNSAT), and a
                  balanced companion (truth by Z3)
Matching CNF: x_e per edge; per left vertex (OR of its edges); per right
vertex pairwise (-x_e v -x_f) over its edges.
Routes: V46 alone and V48's ordered dispatch, 10 CPU s, trial().

Run from the repository root:
  python3 -m experiments.claude_v52_hall_panel --freeze   (once; commit)
  python3 -m experiments.claude_v52_hall_panel
Written by Opus (Claude Opus 5.5) for todo.md task V52.
"""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import time

import networkx as nx

import experiments.claude_v42_certified as V42
import experiments.claude_v46_hall_certificates as V46
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import clause
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v52-hall-panel')
MANIFEST = OUT / 'manifest.json'
SEED = 20261217


def matching_cnf(left, right, edges):
    var = {e: i + 1 for i, e in enumerate(edges)}
    raw = [tuple(var[e] for e in edges if e[0] == u) for u in left]
    for w in right:
        inc = [var[e] for e in edges if e[1] == w]
        raw += [(-a, -b) for a, b in combinations(inc, 2)]
    return [c for c in raw if c], var


def planted(rng, a, deficit):
    b = a
    left = list(range(a))
    right = list(range(a, 2 * a))
    s = max(3, a // 10)
    S = rng.sample(left, s)
    N = rng.sample(right, s - deficit)
    edges = set()
    for u in left:
        pool = N if u in S else right
        for w in rng.sample(pool, min(3, len(pool))):
            edges.add((u, w))
    edges = sorted(edges)
    return left, right, edges


def has_left_perfect(left, right, edges):
    g = nx.Graph()
    g.add_nodes_from(left, bipartite=0)
    g.add_nodes_from(right, bipartite=1)
    g.add_edges_from(edges)
    m = nx.bipartite.maximum_matching(g, top_nodes=left)
    return all(u in m for u in left)


def tiling(rng, m, balanced):
    while True:
        cells = {(r, c) for r in range(m) for c in range(m)}
        k = 2 * max(1, m // 4)                 # even, so a balanced region is possible
        removed = set(rng.sample(sorted(cells), k))
        rest = cells - removed
        black = sum((r + c) % 2 == 0 for r, c in rest)
        white = len(rest) - black
        if balanced == (black == white):
            break
    cells = sorted(rest)
    cs = set(cells)
    dom = [((r, c), (r, c + 1)) for r, c in cells if (r, c + 1) in cs] + \
          [((r, c), (r + 1, c)) for r, c in cells if (r + 1, c) in cs]
    var = {d: i + 1 for i, d in enumerate(dom)}
    raw = []
    for p in cells:
        cov = [var[d] for d in dom if p in d]
        if not cov:
            return None
        raw.append(tuple(cov))
        raw += [(-a, -b) for a, b in combinations(cov, 2)]
    return raw


def instances():
    rng = random.Random(SEED)
    out = []
    from experiments.claude_v3_transfer_panel import php
    for n in (5, 10, 15):
        for mult in (2, 3):
            m = mult * n
            x = lambda i, j: i * n + j + 1
            raw = [tuple(x(i, j) for j in range(n)) for i in range(m)]
            raw += [(-x(i, j), -x(k, j)) for j in range(n) for i, k in combinations(range(m), 2)]
            out.append(('weak_php', f'{m}x{n}', raw, False))
    for a in (20, 50, 100, 200):
        L, Rr, E = planted(rng, a, 1)
        out.append(('planted', a, matching_cnf(L, Rr, E)[0], False))
        L, Rr, E = planted(rng, a, 0)
        out.append(('near_miss', a, matching_cnf(L, Rr, E)[0], has_left_perfect(L, Rr, E)))
        L, Rr, E = planted(rng, a, 1)
        raw, var = matching_cnf(L, Rr, E)
        nv = len(var)
        raw = raw + [clause(rng, list(range(1, nv + 1))) for _ in range(a)]
        out.append(('noisy', a, raw, None))
    for m in (6, 8, 10, 12):
        for bal in (False, True):
            raw = None
            while raw is None:
                raw = tiling(rng, m, bal)
            out.append(('tiling_balanced' if bal else 'tiling_unbalanced', m, raw, False if not bal else None))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for fam, size, raw, truth in instances():
        if truth is None:
            truth = V42.truth_of(raw)
        rows.append(dict(family=fam, size=size, truth=truth, clauses=len(raw),
                         sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter()))))
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    import experiments.claude_v48_ordered_certified as V48
    man = json.loads(MANIFEST.read_text())['inputs']
    insts = instances()
    assert [(f, s) for f, s, _, _ in insts] == [(r['family'], r['size']) for r in man]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (fam, size, raw, _), m in zip(insts, man):
            truth = m['truth']
            row = dict(family=fam, size=size, truth=truth, clauses=len(raw))
            for tag, r in (('hall', V46.route), ('v48', V48.route)):
                if truth is None:
                    row[tag] = None
                    continue
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
                row[f'{tag}_step'] = next((k[5:] for k in t['work'] if k.startswith('step_')), None)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam and r['truth'] is not None]
        s[fam] = dict(instances=len(g), unsat=sum(r['truth'] is False for r in g),
                      hall=sum(bool(r['hall']) for r in g), v48=sum(bool(r['v48']) for r in g),
                      hall_on_sat=sum(bool(r['hall']) and r['truth'] for r in g))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
