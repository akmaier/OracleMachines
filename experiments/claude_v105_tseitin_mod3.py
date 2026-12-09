"""V105: Tseitin mod 3 and locally justified linear certificates (a new CNF class).

Tseitin mod 3: every edge (u, v), u < v, of a connected graph carries a value
y_e in Z_3, one-hot encoded by three variables with an exactly-one group; each
vertex constrains sum_{e out} y_e - sum_{e in} y_e = c_v (mod 3) by clauses
forbidding every wrong tuple of its incident edges' values. Unsatisfiable iff
sum_v c_v != 0 (mod 3) on a connected graph (every edge counted +y and -y).
Neither GF(2) reasoning nor counting applies.
Certificate `linear_modq` (q = 3), sign-agnostic:
  * edges: exactly-one groups of three literals (V96's detection);
  * vertices: sets of edge groups jointly touched by the other clauses;
  * a vertex equation sum a_x x = c (mod 3) over its groups' literals is valid
    if it holds on every *allowed* local tuple (one literal per group, no local
    clause falsified) -- checked by brute force over the 3^d tuples;
  * per-edge equations (the literals of an exactly-one group sum to 1) are
    valid outright;
  * the certificate is a combination of valid equations that sums to 0 = c,
    c != 0 (mod 3).
Search: the nullspace (mod 3) of each vertex's allowed-tuple system gives its
valid equations; V101-style elimination mod 3 finds the combination.
Families: random 3- and 4-regular connected graphs, v = 10 .. 80; charges
random with total != 0 (UNSAT) or == 0 (SAT); renamed copies.
Comparators: V96 / V101 (exactly-one parity / mod 3), V67 dispatch with V89
CDCL, V89 CDCL.

Run from the repository root: python3 -m experiments.claude_v105_tseitin_mod3
Written by Opus (Claude Opus 5.5) for todo.md task V105.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json
from pathlib import Path
import random

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v96_parity_principle as V96

OUT = Path('experiments/results/claude-v105-tseitin-mod3')
Q = 3


def tseitin3(rng, v, d, sat):
    import networkx as nx
    while True:
        g = nx.random_regular_graph(d, v, seed=rng.randrange(10 ** 9))
        if nx.is_connected(g):
            break
    edges = sorted(tuple(sorted(e)) for e in g.edges())
    x = {(e, k): 3 * i + k + 1 for i, e in enumerate(edges) for k in range(3)}
    charge = [rng.randrange(3) for _ in range(v)]
    total = sum(charge) % 3
    want = 0 if sat else rng.choice((1, 2))
    charge[0] = (charge[0] - total + want) % 3
    raw = []
    for e in edges:
        raw.append(tuple(x[(e, k)] for k in range(3)))
        raw += [(-x[(e, a)], -x[(e, b)]) for a, b in combinations(range(3), 2)]
    for u in range(v):
        inc = [(e, 1 if e[0] == u else -1) for e in edges if u in e]
        for vals in product(range(3), repeat=len(inc)):
            if sum(s * k for (e, s), k in zip(inc, vals)) % 3 != charge[u]:
                raw.append(tuple(-x[(e, k)] for (e, s), k in zip(inc, vals)))
    return raw


def nullspace_mod(rows, ncols, q=Q):
    """Basis of {z : rows z = 0 mod q} (rows as lists)."""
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
    free = [c for c in range(ncols) if c not in piv]
    basis = []
    for f in free:
        z = [0] * ncols
        z[f] = 1
        for i, c in enumerate(piv):
            z[c] = (-m[i][f]) % q
        basis.append(z)
    return basis


def allowed_tuples(gs, local):
    lits = [l for g in gs for l in g]
    out = []
    for choice in product(*gs):
        true = set(choice)
        val = {l: (l in true) for l in lits}
        if all(any(val.get(l, None) is True or (val.get(-l, None) is False) for l in c) for c in local):
            out.append(choice)
    return out


def vertex_equations(gs, local):
    lits = [l for g in gs for l in g]
    idx = {l: i for i, l in enumerate(lits)}
    rows = []
    for t in allowed_tuples(gs, local):
        row = [0] * (len(lits) + 1)
        for l in t:
            row[idx[l]] = 1
        row[-1] = Q - 1                              # ... - c = 0
        rows.append(row)
    eqs = []
    for z in nullspace_mod(rows, len(lits) + 1):
        coef = {}
        for l, a in zip(lits, z[:-1]):
            if a:
                coef[l] = a
        eqs.append((coef, z[-1]))
    return eqs


def structure(cnf):
    groups = [g for g in V96.groups(cnf) if len(g) == 3]
    gid = {}
    for i, g in enumerate(groups):
        for l in g:
            gid[abs(l)] = i
    gset = {frozenset(g) for g in groups}
    touch = defaultdict(list)
    for c in cnf:
        if frozenset(c) in gset or len(c) == 2 and all(abs(l) in gid for l in c) and gid[abs(c[0])] == gid[abs(c[1])]:
            continue
        if all(abs(l) in gid for l in c):
            touch[frozenset(gid[abs(l)] for l in c)].append(c)
    keys = sorted(touch, key=len, reverse=True)
    vertices = []
    for k in keys:
        if not any(k <= v for v in vertices):
            vertices.append(k)
    out = []
    for vset in vertices:
        local = [c for k, cs in touch.items() if k <= vset for c in cs]
        out.append(([groups[i] for i in sorted(vset)], local))
    return groups, out


def lit_value(l, a):
    """Literal-level coefficient on the variable: a*[l] = a*x if l > 0, a*(1 - x) if l < 0."""
    return (a, 0) if l > 0 else (-a, a)


def to_var_equation(coef, c):
    vc, const = Counter(), -c
    for l, a in coef.items():
        k, k0 = lit_value(l, a)
        vc[abs(l)] = (vc[abs(l)] + k) % Q
        const = (const + k0) % Q
    return {v: k for v, k in vc.items() if k}, (-const) % Q


def find(cnf):
    groups, verts = structure(cnf)
    if not groups or not verts:
        return None
    eqs, meta = [], []
    for gi, g in enumerate(groups):
        eqs.append(to_var_equation({l: 1 for l in g}, 1))
        meta.append(('edge', gi, {l: 1 for l in g}, 1))
    for vi, (gs, local) in enumerate(verts):
        if 3 ** len(gs) > 6561:
            continue
        for coef, c in vertex_equations(gs, local):
            eqs.append(to_var_equation(coef, c))
            meta.append(('vertex', vi, coef, c))
    import experiments.claude_v101_count3 as V101
    combo = V101.solve(eqs)
    if combo is None:
        return None
    return dict(q=Q, terms=[dict(kind=meta[i][0], index=meta[i][1], coef={str(l): a for l, a in meta[i][2].items()},
                                 c=meta[i][3], mult=m) for i, m in sorted(combo.items())],
                groups=[list(g) for g in groups], vertices=[[list(map(list, gs)), [list(c) for c in local]] for gs, local in verts])


def check(cnf, cert):
    cs = {frozenset(c) for c in cnf}
    groups = [tuple(g) for g in cert['groups']]
    seen = set()                                   # W1: groups must have pairwise disjoint variables
    for g in groups:
        vs = {abs(l) for l in g}
        if len(vs) != len(g) or vs & seen:
            return False
        seen |= vs
        if frozenset(g) not in cs or any(frozenset((-a, -b)) not in cs for a, b in combinations(g, 2)):
            return False
    acc, const = Counter(), 0
    for t in cert['terms']:
        coef = {int(l): a for l, a in t['coef'].items()}
        if t['kind'] == 'edge':
            g = groups[t['index']]
            if coef != {l: 1 for l in g} or t['c'] != 1:
                return False
        else:
            gs, local = cert['vertices'][t['index']]
            gs = [tuple(g) for g in gs]
            if len(set(gs)) != len(gs):
                return False
            if any(tuple(g) not in groups for g in gs) or any(frozenset(c) not in cs for c in local):
                return False
            if any(l not in {x for g in gs for x in g} for l in coef):
                return False
            for tup in allowed_tuples(gs, [tuple(c) for c in local]):
                if sum(coef.get(l, 0) for l in tup) % Q != t['c'] % Q:
                    return False
        vc, c = to_var_equation(coef, t['c'])
        for v, k in vc.items():
            acc[v] = (acc[v] + t['mult'] * k) % Q
        const = (const + t['mult'] * c) % Q
    return not any(acc.values()) and const != 0


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf)
    if cert is None or not check(cnf, cert):
        return None, None
    work['step_v105_linear_mod3'] += 1
    return False, None


def instances():
    rng = random.Random(105)
    out = []
    for d in (3, 4):
        for v in (10, 20, 40, 80):
            out.append((f'tseitin3_d{d}', v, tseitin3(rng, v, d, False), False))
            out.append((f'tseitin3_d{d}_sat', v, tseitin3(rng, v, d, True), True))
    base = list(out)
    for fam, v, raw, t in base:
        out.append((fam + '_renamed', v, V88.rename([tuple(c) for c in raw], f'105:{fam}:{v}'), t))
    return out


def main():
    import experiments.claude_v67_ordered_certified as V67
    import experiments.claude_v101_count3 as V101
    OUT.mkdir(parents=True, exist_ok=True)
    steps = [(t, V89.route if t == 'cdcl' else r) for t, r in V67.STEPS]

    def dispatch(raw, work):
        V67.V41.SEEDS = V67.SEEDS
        for _, r in steps:
            a, m = r(raw, work)
            if a is not None:
                return a, m
        return None, None
    rows = []
    with open(OUT / 'run.jsonl', 'w') as log:
        for fam, v, raw, truth in instances():
            row = dict(family=fam, v=v, clauses=len(raw), truth=truth)
            for tag, r in (('v105', route), ('eo_mod3', V101.route), ('eo_xor', V96.route), ('dispatch', dispatch)):
                t = V89.safe_trial([tuple(c) for c in raw], truth, r)
                row[tag] = t['answer'] is not None
                row[f'{tag}_cpu'] = round(t['cpu_seconds'], 3)
            rows.append(row)
            log.write(json.dumps(row) + '\n')
            log.flush()
            print(json.dumps(row), flush=True)
    s = {}
    for fam in dict.fromkeys(r['family'] for r in rows):
        g = [r for r in rows if r['family'] == fam]
        s[fam] = dict(v=[r['v'] for r in g], **{t: [int(r[t]) for r in g] for t in ('v105', 'eo_mod3', 'eo_xor', 'dispatch')},
                      v105_max_cpu=max(r['v105_cpu'] for r in g))
    s['sat_certified'] = sum(r['v105'] or r['eo_mod3'] or r['eo_xor'] for r in rows if r['truth'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
