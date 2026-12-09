"""V54: shape-checked Hall candidates under growing noise.

V53 runs V46's search on the clauses whose literals all have an exclusion
partner. All-positive noise clauses pass that filter (V53: 31 of 200 at
a = 200) and break the search. In a matching CNF every edge variable occurs
positively in exactly one at-least-one clause, so the pigeons of a
certificate must be variable-disjoint (V46's checker requires it). Here the
candidates are made variable-disjoint first: repeatedly drop the candidate
overlapping the most others (ties: the later clause) until no two overlap,
then run V46.find on exclusions + survivors. The certificate is checked by
V46.check against the FULL source.
Panel (seed 20261254, frozen before inspection):
  noisy[a, r]   V52's planted deficient construction (UNSAT) plus r * a random
                3-clauses over the edge variables; adding clauses keeps it
                UNSAT, so truth is by construction. a = 50, 100, 200, 400;
                r = 0.25, 0.5, 1, 2, 4; 2 seeds.
  sat[a, r]     a planted perfect matching plus 2 random edges per left
                vertex, plus r * a random 3-clauses each satisfied by the
                planted matching (resampled until so): SAT by construction.
Routes: V46, V53, V54; 10 CPU s each via trial().

Run from the repository root:
  python3 -m experiments.claude_v54_shaped_hall --freeze   (once; commit)
  python3 -m experiments.claude_v54_shaped_hall
Written by Opus (Claude Opus 5.5) for todo.md task V54.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v46_hall_certificates as V46
import experiments.claude_v52_hall_panel as V52
import experiments.claude_v53_robust_hall as V53
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash
from experiments.measure_cnf_one_type_repair import trial

OUT = Path('experiments/results/claude-v54-shaped-hall')
MANIFEST = OUT / 'manifest.json'
SEED = 20261254
SIZES = (50, 100, 200, 400)
RATES = (0.25, 0.5, 1, 2, 4)


def disjoint(cands):
    """Drop the most-overlapping candidate until the rest are variable-disjoint."""
    by_var = defaultdict(set)
    for i, c in enumerate(cands):
        for l in c:
            by_var[abs(l)].add(i)
    nb = {i: set() for i in range(len(cands))}
    for s in by_var.values():
        for i in s:
            nb[i] |= s - {i}
    alive = set(nb)
    while True:
        worst = max(alive, key=lambda i: (len(nb[i]), i), default=None)
        if worst is None or not nb[worst]:
            break
        alive.discard(worst)
        for j in nb.pop(worst):
            nb[j].discard(worst)
    return [cands[i] for i in sorted(alive)]


def shaped(cnf):
    sub = V53.structural(cnf)
    exc = [c for c in sub if len(c) == 2 and c[0] < 0 and c[1] < 0]
    cands = list(dict.fromkeys(c for c in sub if not (len(c) == 2 and c[0] < 0 and c[1] < 0)))
    return exc + disjoint(cands)


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    sub = shaped(cnf)
    cert = V46.find(sub) if sub else None
    if cert is None or not V46.check(cnf, cert):
        return None, None
    work['step_v54_hall'] += 1
    return False, None


def sat_instance(rng, a):
    left, right = list(range(a)), list(range(a, 2 * a))
    perm = rng.sample(right, a)
    edges = {(u, perm[u]) for u in left}
    for u in left:
        for w in rng.sample(right, 2):
            edges.add((u, w))
    edges = sorted(edges)
    raw, var = V52.matching_cnf(left, right, edges)
    model = {var[(u, perm[u])] for u in left}
    return raw, var, model


def noise(rng, nv, k, model=None):
    out = []
    while len(out) < k:
        vs = rng.sample(range(1, nv + 1), 3)
        c = tuple(v if rng.random() < 0.5 else -v for v in vs)
        if model is None or any((l > 0) == (abs(l) in model) for l in c):
            out.append(c)
    return out


def instances():
    rng = random.Random(SEED)
    out = []
    for a in SIZES:
        for r in RATES:
            for s in range(2):
                L, Rr, E = V52.planted(rng, a, 1)
                raw, var = V52.matching_cnf(L, Rr, E)
                out.append(('noisy', a, r, s, raw + noise(rng, len(var), round(r * a)), False))
                raw, var, model = sat_instance(rng, a)
                out.append(('sat', a, r, s, raw + noise(rng, len(var), round(r * a), model), True))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(family=f, a=a, rate=r, seed=s, truth=t, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for f, a, r, s, raw, t in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances')


def run():
    man = json.loads(MANIFEST.read_text())['inputs']
    insts = instances()
    assert [(f, a, r, s) for f, a, r, s, _, _ in insts] == [(m['family'], m['a'], m['rate'], m['seed']) for m in man]
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, a, r, s, raw, truth), m in zip(insts, man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(family=f, a=a, rate=r, seed=s, truth=truth)
            for tag, rt in (('v46', V46.route), ('v53', V53.route), ('v54', route)):
                t = trial([tuple(c) for c in raw], truth, rt, cutoff=True)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for f in ('noisy', 'sat'):
        for a in SIZES:
            for r in RATES:
                g = [x for x in rows if x['family'] == f and x['a'] == a and x['rate'] == r]
                s[f'{f}|a{a}|r{r}'] = {t: sum(x[t] for x in g) for t in ('v46', 'v53', 'v54')} | dict(
                    n=len(g), v54_max_cpu=max(x['v54_cpu'] for x in g))
    s['certificates_on_sat'] = sum(x[t] for x in rows if x['truth'] for t in ('v46', 'v53', 'v54'))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
