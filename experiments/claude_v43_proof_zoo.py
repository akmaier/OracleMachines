"""V43: a proof-complexity zoo as a held-out panel, frozen before inspection.

Families (truth by construction unless stated; sizes grow):
  fphp[n]       functional PHP(n+1, n): PHP plus at-most-one hole per pigeon (UNSAT)
  onto_php[n]   onto functional PHP: plus every hole gets a pigeon (UNSAT)
  php_sat[n]    PHP(n, n) (SAT companion)
  tseitin_grid[m]  Tseitin on the m x m torus grid, odd charge (UNSAT); even-charge companion (SAT)
  mutilated[m]  m x m board (m even) minus two opposite corners, exact domino cover (UNSAT);
                full board companion (SAT)
  ordering[n]   ordering principle GT_n: a strict total order with no minimum (UNSAT;
                polynomial for resolution)
  xor_mix[n]    random 3-XOR system of n equations over n variables (truth by
                Gaussian elimination) plus 2n random 3-clauses (truth by Z3)
  rand4[n]      random 4-CNF at ratio 9.9, rand5[n] random 5-CNF at ratio 21 (Z3)
Routes, each through trial() with 10 CPU s:
  v42          V42's frozen dispatch (V41 positive counting -> V40 -> V36);
  v42_lit      V42 with V45's literal-level counting + pre-pass in place of V41;
  cdcl, gf2, counting_lit alone.

Run from the repository root:
  python3 -m experiments.claude_v43_proof_zoo --freeze   (once; commit)
  python3 -m experiments.claude_v43_proof_zoo
Written by Opus (Claude Opus 5.5) for todo.md task V43.
"""
from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v36_cdcl_rup as V36
import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v42_certified as V42
import experiments.claude_v45_encoding_robustness as V45
import experiments.cnf_two_center_router as R
from experiments.claude_v3_transfer_panel import clause
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v43-proof-zoo')
MANIFEST = OUT / 'manifest.json'
SEED = 20261216


def fphp(n, onto=False):
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(n + 1)]
    raw += [(-x(i, j), -x(k, j)) for j in range(n) for i, k in combinations(range(n + 1), 2)]
    raw += [(-x(i, j), -x(i, k)) for i in range(n + 1) for j, k in combinations(range(n), 2)]
    if onto:
        raw += [tuple(x(i, j) for i in range(n + 1)) for j in range(n)]
    return raw


def php_sat(n):
    x = lambda i, j: i * n + j + 1
    raw = [tuple(x(i, j) for j in range(n)) for i in range(n)]
    raw += [(-x(i, j), -x(k, j)) for j in range(n) for i, k in combinations(range(n), 2)]
    return raw


def tseitin_grid(m, odd):
    edges = []
    for r in range(m):
        for c in range(m):
            v = r * m + c
            edges.append(tuple(sorted((v, r * m + (c + 1) % m))))
            edges.append(tuple(sorted((v, ((r + 1) % m) * m + c))))
    edges = sorted(set(edges))
    raw = []
    for v in range(m * m):
        inc = [i + 1 for i, e in enumerate(edges) if v in e]
        raw += V45.xor_clauses(inc, 1 if (odd and v == 0) else 0)
    return raw


def mutilated(m, cut):
    cells = [(r, c) for r in range(m) for c in range(m)]
    if cut:
        cells = [p for p in cells if p not in ((0, 0), (m - 1, m - 1))]
    cs = set(cells)
    dom = [((r, c), (r, c + 1)) for r, c in cells if (r, c + 1) in cs] + \
          [((r, c), (r + 1, c)) for r, c in cells if (r + 1, c) in cs]
    var = {d: i + 1 for i, d in enumerate(dom)}
    raw = []
    for p in cells:
        cov = [var[d] for d in dom if p in d]
        raw.append(tuple(cov))
        raw += [(-a, -b) for a, b in combinations(cov, 2)]
    return raw


def ordering(n):
    x = {}
    for i in range(n):
        for j in range(n):
            if i != j:
                x[(i, j)] = len(x) + 1
    raw = [(-x[(i, j)], -x[(j, i)]) for i, j in combinations(range(n), 2)]
    raw += [(x[(i, j)], x[(j, i)]) for i, j in combinations(range(n), 2)]
    raw += [(-x[(i, j)], -x[(j, k)], x[(i, k)]) for i in range(n) for j in range(n) for k in range(n)
            if len({i, j, k}) == 3]
    raw += [tuple(x[(j, i)] for j in range(n) if j != i) for i in range(n)]   # every i has a smaller j
    return raw


def xor_mix(rng, n):
    raw = []
    for _ in range(n):
        vs = rng.sample(range(1, n + 1), 3)
        raw += V45.xor_clauses(vs, rng.randrange(2))
    raw += [clause(rng, list(range(1, n + 1))) for _ in range(2 * n)]
    return raw


def rand_k(rng, n, k, ratio):
    return [tuple(v if rng.random() < 0.5 else -v for v in rng.sample(range(1, n + 1), k))
            for _ in range(round(ratio * n))]


def instances():
    rng = random.Random(SEED)
    out = []
    for n in (6, 9, 12, 15):
        out.append(('fphp', n, fphp(n), False))
        out.append(('onto_php', n, fphp(n, True), False))
        out.append(('php_sat', n, php_sat(n), True))
    for m in (4, 6, 8, 12):
        out.append(('tseitin_grid', m, tseitin_grid(m, True), False))
        out.append(('tseitin_grid_even', m, tseitin_grid(m, False), True))
    for m in (4, 6, 8, 10):
        out.append(('mutilated', m, mutilated(m, True), False))
        out.append(('mutilated_full', m, mutilated(m, False), True))
    for n in (6, 9, 12, 15):
        out.append(('ordering', n, ordering(n), False))
    for n in (30, 60, 120):
        for s in range(2):
            out.append(('xor_mix', n, xor_mix(rng, n), None))
    for n in (30, 50):
        for s in range(2):
            out.append(('rand4', n, rand_k(rng, n, 4, 9.9), None))
            out.append(('rand5', n, rand_k(rng, n, 5, 21.0), None))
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


def v42_lit(raw, work):
    a, m = V45.lit_route(True)(raw, work)
    if a is not None:
        return a, m
    a, m = V40.route(raw, work)
    if a is not None:
        return a, m
    return V36.route(raw, work)


def run():
    man = json.loads(MANIFEST.read_text())['inputs']
    insts = instances()
    assert [(f, s) for f, s, _, _ in insts] == [(r['family'], r['size']) for r in man]
    routes = [('v42', V42.route), ('v42_lit', v42_lit), ('cdcl', V36.route), ('gf2', V40.route),
              ('counting_lit', V45.lit_route(True))]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (fam, size, raw, _), m in zip(insts, man):
            truth = m['truth']
            row = dict(family=fam, size=size, truth=truth, clauses=len(raw))
            for tag, r in routes:
                if truth is None:
                    row[tag] = None
                    continue
                t = trial([tuple(c) for c in raw], truth, r, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam and r['truth'] is not None]
        s[fam] = {tag: f"{sum(bool(r[tag]) for r in g)}/{len(g)}" for tag, _ in routes}
        bad = sorted(r['size'] for r in g if not r['v42_lit'])
        s[fam]['v42_lit_first_fail'] = bad[0] if bad else None
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
