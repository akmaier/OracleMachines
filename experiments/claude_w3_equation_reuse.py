"""W3: learn a modular vertex equation once and reuse it.

Cold comparator: V110's `linear_modq` search with V118's per-clause tuple
enumeration and V105's (W1-corrected) checker, which brute-forces every
vertex term. Reuse:
  key(vertex)  the local clauses written positionally -- each literal as
               (group position, literal position inside the group, sign),
               clauses sorted; groups in the canonical order 'sorted by
               their column signature' (the multiset of (literal position,
               sign) over the clauses), ties kept in input order. A literal
               outside the vertex's groups disables reuse for that vertex.
  soundness    equal keys mean positionally identical local clause sets,
               hence identical allowed-tuple sets; an equation valid on one
               vertex (checked by brute force) is valid on the other under
               the positional map. The reuse checker brute-forces ONE
               representative per key per certificate and checks every other
               vertex term by key equality and positional coefficient equality.
  within       the equation cache lives for one source
  cross        the cache persists across the sequence of sources
Charged: key construction, lookup, storage (cache entries / bytes), discovery
for misses, verification. Sources (in this order): Tseitin mod 3 (d = 5, 6, 7)
and mod 5 (d = 3, 4, 5) on v = 30 / 60 vertices; for each, a signed renaming
and a charge-perturbed copy (one vertex's charge table shifted: a different
equation); SAT siblings. 10 CPU s per arm per source.

Run from the repository root: python3 -m experiments.claude_w3_equation_reuse
Written by Opus (Claude Opus 5.5) for todo.md task W3.
"""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time

import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v101_count3 as V101
import experiments.claude_v105_tseitin_mod3 as V105
import experiments.claude_v110_random_3lin as V110
import experiments.claude_v117_tseitin_modq as V117
import experiments.claude_v118_fast_local as V118

OUT = Path('experiments/results/w3-equation-reuse')


def canonical(gs, local):
    pos = {}
    for gi, g in enumerate(gs):
        for li, l in enumerate(g):
            pos[l] = (gi, li, 1)
            pos[-l] = (gi, li, -1)
    sig = []
    for gi in range(len(gs)):
        col = Counter()
        for c in local:
            for l in c:
                p = pos.get(l)
                if p is None:
                    return None, None
                if p[0] == gi:
                    col[(p[1], p[2])] += 1
        sig.append(tuple(sorted(col.items())))
    order = sorted(range(len(gs)), key=lambda gi: sig[gi])
    rank = {gi: r for r, gi in enumerate(order)}
    key = tuple(sorted(tuple(sorted((rank[pos[l][0]], pos[l][1], pos[l][2]) for l in c)) for c in local))
    return (len(gs), tuple(len(g) for g in gs), key), order


def vertex_eqs_cold(gs, local, q):
    lits = [l for g in gs for l in g]
    idx = {l: i for i, l in enumerate(lits)}
    rows = []
    for t in V118.fast_allowed(gs, local):
        row = [0] * (len(lits) + 1)
        for l in t:
            row[idx[l]] = 1
        row[-1] = q - 1
        rows.append(row)
    return [({l: a for l, a in zip(lits, z[:-1]) if a}, z[-1]) for z in V110.nullspace(rows, len(lits) + 1, q)]


def positional(coef, gs, order):
    rank = {gi: r for r, gi in enumerate(order)}
    out = {}
    for gi, g in enumerate(gs):
        for li, l in enumerate(g):
            if l in coef:
                out[(rank[gi], li)] = coef[l]
    return out


def from_positional(pcoef, gs, order):
    gi_of_rank = {r: gi for r, gi in enumerate(order)}
    return {gs[gi_of_rank[r]][li]: a for (r, li), a in pcoef.items()}


def find(cnf, q, cache, stats):
    groups, verts = V110.structure(cnf, q)
    if not groups:
        return None
    V105.Q = q
    eqs, meta = [], []
    for gi, g in enumerate(groups):
        eqs.append(V105.to_var_equation({l: 1 for l in g}, 1))
        meta.append(('edge', gi, {l: 1 for l in g}, 1, None))
    for vi, (gs, local) in enumerate(verts):
        t0 = time.process_time()
        key, order = canonical(gs, local) if cache is not None else (None, None)
        stats['key_cpu'] += time.process_time() - t0
        if key is not None and key in cache:
            stats['hits'] += 1
            found = [(from_positional(p, gs, order), c) for p, c in cache[key]]
        else:
            t0 = time.process_time()
            found = vertex_eqs_cold(gs, local, q)
            stats['discovery_cpu'] += time.process_time() - t0
            stats['misses'] += 1
            if key is not None:
                cache[key] = [(positional(cf, gs, order), c) for cf, c in found]
                stats['stored'] += 1
        for coef, c in found:
            eqs.append(V105.to_var_equation(coef, c))
            meta.append(('vertex', vi, coef, c, key))
    V101.Q = q
    combo = V101.solve(eqs)
    if combo is None:
        return None
    return dict(q=q, groups=[list(g) for g in groups], verts=verts,
                terms=[dict(kind=meta[i][0], index=meta[i][1], coef=meta[i][2], c=meta[i][3], key=meta[i][4], mult=m)
                       for i, m in sorted(combo.items())])


def check_reuse(cnf, cert, stats):
    """Groups as W1 (present, disjoint); one brute-force check per key class, key equality for the rest."""
    from itertools import combinations
    q = cert['q']
    cs = {frozenset(c) for c in cnf}
    groups = [tuple(g) for g in cert['groups']]
    seen = set()
    for g in groups:
        vs = {abs(l) for l in g}
        if len(vs) != len(g) or vs & seen or frozenset(g) not in cs or \
                any(frozenset((-a, -b)) not in cs for a, b in combinations(g, 2)):
            return False
        seen |= vs
    verified = {}
    acc, const = Counter(), 0
    for t in cert['terms']:
        coef, c = t['coef'], t['c']
        if t['kind'] == 'edge':
            if coef != {l: 1 for l in groups[t['index']]} or c != 1:
                return False
        else:
            gs, local = cert['verts'][t['index']]
            if any(tuple(g) not in groups for g in gs) or len(set(map(tuple, gs))) != len(gs) or \
                    any(frozenset(x) not in cs for x in local):
                return False
            key, order = canonical(gs, local)
            pc = positional(coef, gs, order) if key is not None else None
            if key is not None and (key, tuple(sorted(pc.items())), c % q) in verified:
                stats['checked_by_key'] += 1
            else:
                t0 = time.process_time()
                for tup in V118.fast_allowed(gs, local):
                    if sum(coef.get(l, 0) for l in tup) % q != c % q:
                        return False
                stats['brute_force_cpu'] += time.process_time() - t0
                stats['brute_force'] += 1
                if key is not None:
                    verified[(key, tuple(sorted(pc.items())), c % q)] = True
        V105.Q = q
        vc, cc = V105.to_var_equation(coef, c)
        for v, k in vc.items():
            acc[v] = (acc[v] + t['mult'] * k) % q
        const = (const + t['mult'] * cc) % q
    return not any(acc.values()) and const != 0


def sources_with_perturbation():
    """Regenerate with an explicit charge table so a perturbed copy (one vertex's charge + 1) is exact."""
    from itertools import combinations, product
    import networkx as nx
    rng = random.Random(3003)
    out = []
    for q, ds in ((3, (5, 6, 7)), (5, (3, 4, 5))):
        for d in ds:
            for v in (30, 60):
                if (v * d) % 2:
                    continue
                while True:
                    g = nx.random_regular_graph(d, v, seed=rng.randrange(10 ** 9))
                    if nx.is_connected(g):
                        break
                edges = sorted(tuple(sorted(e)) for e in g.edges())
                x = {(e, k): q * i + k + 1 for i, e in enumerate(edges) for k in range(q)}

                def build(charge):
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
                charge = [rng.randrange(q) for _ in range(v)]
                charge[0] = (charge[0] - sum(charge) + 1) % q          # total 1: UNSAT
                for kind, ch in (('original', charge), ('perturbed', [(charge[0] + 1) % q] + charge[1:])):
                    raw = build(ch)
                    truth = sum(ch) % q == 0
                    out.append(dict(q=q, d=d, v=v, kind=kind, truth=truth, raw=raw))
                    out.append(dict(q=q, d=d, v=v, kind=kind + '_renamed', truth=truth,
                                    raw=V88.rename([tuple(c) for c in raw], f'w3:{q}:{d}:{v}:{kind}')))
    return out


def run_arm(src, mode, cache, stats):
    q = src['q']

    def route(raw, work):
        cnf = [tuple(c) for c in raw]
        c = cache if mode != 'cold' else None
        cert = find(cnf, q, c, stats)
        if cert is None:
            return None, None
        ok = check_reuse(cnf, cert, stats) if mode != 'cold' else V105_check(cnf, cert)
        if not ok:
            return None, None
        work['step_w3'] += 1
        return False, None
    return V89.safe_trial([tuple(c) for c in src['raw']], src['truth'], route)


def V105_check(cnf, cert):
    saved = V105.allowed_tuples
    V105.allowed_tuples = V118.fast_allowed
    try:
        c = dict(q=cert['q'], groups=cert['groups'],
                 vertices=[[[list(g) for g in gs], [list(x) for x in local]] for gs, local in cert['verts']],
                 terms=[dict(kind=t['kind'], index=t['index'], coef={str(l): a for l, a in t['coef'].items()},
                             c=t['c'], mult=t['mult']) for t in cert['terms']])
        V105.Q = cert['q']
        return V105.check(cnf, c)
    finally:
        V105.allowed_tuples = saved


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    srcs = sources_with_perturbation()
    cross_cache = {}
    rows = []
    for src in srcs:
        row = {k: src[k] for k in ('q', 'd', 'v', 'kind', 'truth')}
        row['clauses'] = len(src['raw'])
        for mode in ('cold', 'within', 'cross'):
            stats = Counter()
            cache = {} if mode == 'within' else cross_cache
            t = run_arm(src, mode, cache, stats)
            row[mode] = t['answer'] is not None
            row[f'{mode}_cpu'] = round(t['cpu_seconds'], 3)
            row[f'{mode}_stats'] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in stats.items()}
        row['cross_cache_entries'] = len(cross_cache)
        row['cross_cache_bytes'] = len(json.dumps([[str(k), v] for k, v in cross_cache.items()]))
        rows.append(row)
        print(json.dumps(row), flush=True)
    s = {}
    for mode in ('cold', 'within', 'cross'):
        u = [r for r in rows if r['truth'] is False]
        s[mode] = dict(unsat_decided=sum(r[mode] for r in u), unsat=len(u),
                       sat_certified=sum(r[mode] for r in rows if r['truth']),
                       cpu_unsat=round(sum(r[f'{mode}_cpu'] for r in u), 2))
    s['perturbed_distinct_equations'] = 'see rows: perturbed copies have total charge 2 (UNSAT) or 0 (SAT)'
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
