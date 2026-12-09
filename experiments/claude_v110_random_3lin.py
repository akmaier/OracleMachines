"""V110: held-out test for `linear_modq` -- random 3-LIN over Z_q (q = 3, 5).

Random systems of m equations a1 x_i + a2 x_j + a3 x_k = b over Z_q on n
variables (distinct i, j, k; nonzero a's); every variable is one-hot encoded
(exactly-one over q literals); every equation forbids its wrong tuples
(q^3 - q^2 clauses of length 3). Truth by exact Gaussian elimination over Z_q
on the linear system itself; SAT controls with a planted solution. Renamed
copies. Frozen before inspection (seed 20261310).
Certificate: V105's `linear_modq` generalized to prime q (local equations from
the nullspace mod q of each constraint's allowed tuples; exactly-one
equations; elimination mod q). Comparators: V67 dispatch with V89 CDCL, V89
CDCL alone.

Run from the repository root:
  python3 -m experiments.claude_v110_random_3lin --freeze   (once; commit)
  python3 -m experiments.claude_v110_random_3lin
Written by Opus (Claude Opus 5.5) for todo.md task V110.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v96_parity_principle as V96
import experiments.claude_v101_count3 as V101
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.cnf_two_center_router as R
from experiments.measure_cnf_one_bit_bounds import source_hash

OUT = Path('experiments/results/claude-v110-random-3lin')
MANIFEST = OUT / 'manifest.json'
SEED = 20261310


def solvable(n, eqs, q):
    rows = [dict(((i, a % q) for i, a in zip(idx, co)), b=b % q) for idx, co, b in eqs]
    pivots = {}
    for r in rows:
        b = r.pop('b')
        r = {k: v for k, v in r.items() if v}
        while True:
            k = next((x for x in r if x in pivots), None)
            if k is None:
                break
            pr, pb = pivots[k]
            f = r[k] * pow(pr[k], q - 2, q) % q
            for x, a in pr.items():
                nv = (r.get(x, 0) - f * a) % q
                if nv:
                    r[x] = nv
                else:
                    r.pop(x, None)
            b = (b - f * pb) % q
        if not r:
            if b:
                return False
            continue
        pivots[next(iter(r))] = (r, b)
    return True


def lin_instance(rng, n, m, q, sat):
    sol = [rng.randrange(q) for _ in range(n)] if sat else None
    eqs = []
    for _ in range(m):
        idx = rng.sample(range(n), 3)
        co = [rng.randrange(1, q) for _ in range(3)]
        b = sum(a * sol[i] for a, i in zip(co, idx)) % q if sat else rng.randrange(q)
        eqs.append((idx, co, b))
    x = {(i, k): i * q + k + 1 for i in range(n) for k in range(q)}
    raw = []
    for i in range(n):
        raw.append(tuple(x[(i, k)] for k in range(q)))
        raw += [(-x[(i, a)], -x[(i, b)]) for a, b in combinations(range(q), 2)]
    for idx, co, b in eqs:
        for vals in product(range(q), repeat=3):
            if sum(a * v for a, v in zip(co, vals)) % q != b:
                raw.append(tuple(-x[(i, v)] for i, v in zip(idx, vals)))
    return raw, solvable(n, eqs, q)


def nullspace(rows, ncols, q):
    m = [list(r) for r in rows]
    piv, r = [], 0
    for c in range(ncols):
        p = next((i for i in range(r, len(m)) if m[i][c] % q), None)
        if p is None:
            continue
        m[r], m[p] = m[p], m[r]
        inv = pow(m[r][c], q - 2, q)
        m[r] = [a * inv % q for a in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c] % q:
                f = m[i][c]
                m[i] = [(a - f * b) % q for a, b in zip(m[i], m[r])]
        piv.append(c)
        r += 1
    basis = []
    for f in [c for c in range(ncols) if c not in piv]:
        z = [0] * ncols
        z[f] = 1
        for i, c in enumerate(piv):
            z[c] = (-m[i][f]) % q
        basis.append(z)
    return basis


def structure(cnf, q):
    groups = [g for g in V96.groups(cnf) if len(g) == q]
    gid = {abs(l): i for i, g in enumerate(groups) for l in g}
    gset = {frozenset(g) for g in groups}
    touch = defaultdict(list)
    for c in cnf:
        if frozenset(c) in gset:
            continue
        if len(c) == 2 and all(abs(l) in gid for l in c) and gid[abs(c[0])] == gid[abs(c[1])]:
            continue
        if all(abs(l) in gid for l in c):
            touch[frozenset(gid[abs(l)] for l in c)].append(c)
    vertices = []
    for k in sorted(touch, key=len, reverse=True):
        if not any(k <= v for v in vertices):
            vertices.append(k)
    return groups, [([groups[i] for i in sorted(v)], [c for k, cs in touch.items() if k <= v for c in cs]) for v in vertices]


def find(cnf, q):
    """Certificate in V105's format (terms over edge groups and constraint 'vertices')."""
    groups, verts = structure(cnf, q)
    if not groups:
        return None
    saved = V105.Q
    V105.Q = q
    try:
        eqs, meta = [], []
        for gi, g in enumerate(groups):
            eqs.append(V105.to_var_equation({l: 1 for l in g}, 1))
            meta.append(('edge', gi, {l: 1 for l in g}, 1))
        for vi, (gs, local) in enumerate(verts):
            if q ** len(gs) > 6561:
                continue
            lits = [l for g in gs for l in g]
            idx = {l: k for k, l in enumerate(lits)}
            rows = []
            for t in V105.allowed_tuples(gs, local):
                row = [0] * (len(lits) + 1)
                for l in t:
                    row[idx[l]] = 1
                row[-1] = q - 1
                rows.append(row)
            for z in nullspace(rows, len(lits) + 1, q):
                coef = {l: a for l, a in zip(lits, z[:-1]) if a}
                eqs.append(V105.to_var_equation(coef, z[-1]))
                meta.append(('vertex', vi, coef, z[-1]))
        saved101 = V101.Q
        V101.Q = q
        try:
            combo = V101.solve(eqs)
        finally:
            V101.Q = saved101
    finally:
        V105.Q = saved
    if combo is None:
        return None
    return dict(q=q, terms=[dict(kind=meta[k][0], index=meta[k][1], coef={str(l): a for l, a in meta[k][2].items()},
                                 c=meta[k][3], mult=m) for k, m in sorted(combo.items())],
                groups=[list(g) for g in groups], vertices=[[[list(g) for g in gs], [list(c) for c in local]] for gs, local in verts])


def check(cnf, cert):
    saved = V105.Q
    V105.Q = cert['q']
    try:
        return V105.check(cnf, cert)
    finally:
        V105.Q = saved


def route_for(q):
    def route(raw, work):
        cnf = [tuple(c) for c in raw]
        cert = find(cnf, q)
        if cert is None or not check(cnf, cert):
            return None, None
        work[f'step_v110_lin_mod{q}'] += 1
        return False, None
    return route


def instances():
    rng = random.Random(SEED)
    out = []
    for q, ns in ((3, (30, 60, 120)), (5, (20, 40, 80))):
        for n in ns:
            for ratio in (1.0, 1.5, 2.0):
                raw, ok = lin_instance(rng, n, round(ratio * n), q, False)
                out.append((f'lin{q}', q, n, ratio, raw, ok))
                raw, ok = lin_instance(rng, n, round(ratio * n), q, True)
                out.append((f'lin{q}_planted', q, n, ratio, raw, ok))
    base = list(out)
    for fam, q, n, ratio, raw, t in base:
        out.append((fam + '_renamed', q, n, ratio, V88.rename([tuple(c) for c in raw], f'110:{fam}:{n}:{ratio}'), t))
    return out


def freeze():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [dict(family=f, q=q, n=n, ratio=r, truth=t, clauses=len(raw),
                 sha256=source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())))
            for f, q, n, r, raw, t in instances()]
    MANIFEST.write_text(json.dumps(dict(frozen_at=time.strftime('%Y-%m-%d %H:%M'), seed=SEED, inputs=rows), indent=1))
    print(f'froze {len(rows)} instances; UNSAT {sum(not r["truth"] for r in rows)}')


def run():
    import experiments.claude_v67_ordered_certified as V67
    steps = [(t, V89.route if t == 'cdcl' else r) for t, r in V67.STEPS]

    def dispatch(raw, work):
        V67.V41.SEEDS = V67.SEEDS
        for _, r in steps:
            a, m = r(raw, work)
            if a is not None:
                return a, m
        return None, None
    man = json.loads(MANIFEST.read_text())['inputs']
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for (f, q, n, ratio, raw, truth), m in zip(instances(), man):
            assert source_hash(R.physical_normalize([tuple(c) for c in raw], Counter())) == m['sha256']
            row = dict(family=f, q=q, n=n, ratio=ratio, truth=truth, clauses=len(raw))
            for tag, r in (('v110', route_for(q)), ('dispatch', dispatch)):
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for q in (3, 5):
        for ren in (False, True):
            g = [r for r in rows if r['q'] == q and ('renamed' in r['family']) == ren]
            u = [r for r in g if not r['truth']]
            s[f'q{q}{"_renamed" if ren else ""}'] = dict(unsat=len(u), v110=sum(r['v110'] for r in u),
                                                        dispatch_unsat=sum(r['dispatch'] for r in u),
                                                        sat=len(g) - len(u), sat_certified=sum(r['v110'] for r in g if r['truth']),
                                                        max_cpu=max((r['v110_cpu'] for r in u), default=None))
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    freeze() if '--freeze' in sys.argv else run()
