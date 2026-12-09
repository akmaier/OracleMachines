"""V99: even colouring and exactly-k parity certificates (a new CNF class).

Even colouring: on a graph where every vertex has even degree d, exactly d/2
of the edges at each vertex are true. Summing over vertices counts every
edge twice, so sum_v d_v / 2 = |E| true-edge incidences must be even; with an
odd number of edges the formula is unsatisfiable. Encoding per vertex
(literal set L over its d edges, k = d/2): at-least-k as all (d-k+1)-subsets
of L, at-most-k as all (k+1)-subsets of the negations.
Certificate `ek_xor`: exactly-k groups (literals L, k), each present as both
complete subset families, so it implies XOR(L) = k mod 2 (a negated literal
moves into the right-hand side); the equations must sum to 0 = 1. Sign-
agnostic. Search: clauses sharing >= 2 variables form candidate groups; the
orientation of a group is read off one of its clauses (tried as at-least and
as at-most); completeness is checked; V40 solves the equations.
Families: connected random 6- and 10-regular graphs (networkx); v odd gives
an odd edge count -- UNSAT; v even gives an even edge count on a connected
graph -- SAT (an even-colouring exists iff every component has an even
number of edges; models are checked by trial()); renamed copies.
Comparators: V96 (exactly-one only), V67 dispatch with V89 CDCL, V89 CDCL.

Run from the repository root: python3 -m experiments.claude_v99_even_colouring
Written by Opus (Claude Opus 5.5) for todo.md task V99.
"""
from collections import Counter, defaultdict
from itertools import combinations
from math import comb
import json
from pathlib import Path
import random

import experiments.claude_v40_xor_reasoning as V40
import experiments.claude_v88_signed_dispatch as V88
import experiments.claude_v89_fast_cdcl as V89
import experiments.claude_v96_parity_principle as V96

OUT = Path('experiments/results/claude-v99-even-colouring')


def even_colouring(rng, v, d):
    import networkx as nx
    while True:
        g = nx.random_regular_graph(d, v, seed=rng.randrange(10 ** 9))
        if nx.is_connected(g):
            break
    edges = sorted(tuple(sorted(e)) for e in g.edges())
    var = {e: i + 1 for i, e in enumerate(edges)}
    k = d // 2
    raw = []
    for u in range(v):
        L = [var[e] for e in edges if u in e]
        raw += [tuple(S) for S in combinations(L, d - k + 1)]
        raw += [tuple(-x for x in S) for S in combinations(L, k + 1)]
    return raw, len(edges)


def groups(cnf):
    """Exactly-k groups: clauses joined through shared variable pairs; orientation from one clause."""
    cs = {frozenset(c) for c in cnf}
    parent = list(range(len(cnf)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    first = {}
    for i, c in enumerate(cnf):
        vs = sorted({abs(l) for l in c})
        for pr in combinations(vs, 2):
            if pr in first:
                parent[root(i)] = root(first[pr])
            else:
                first[pr] = i
    comps = defaultdict(list)
    for i, c in enumerate(cnf):
        if len(c) >= 2:
            comps[root(i)].append(c)
    out = []
    for cls in comps.values():
        W = sorted({abs(l) for c in cls for l in c})
        d = len(W)
        c0 = cls[0]
        for at_least in (True, False):
            L = {abs(l): (l > 0) == at_least for l in c0}
            changed = True
            while changed:                           # spread the orientation through same-size clauses
                changed = False
                for c in cls:
                    if len(c) != len(c0):
                        continue
                    known = [l for l in c if abs(l) in L]
                    if known and len(known) < len(c) and \
                            all(((l > 0) == at_least) == L[abs(l)] for l in known):
                        for l in c:
                            if abs(l) not in L:
                                L[abs(l)] = (l > 0) == at_least
                                changed = True
            if len(L) != d:
                continue
            lit = [x if L[x] else -x for x in W]
            for s_ in range(2, d + 1):
                k = d - s_ + 1
                if comb(d, s_) > 5000 or comb(d, k + 1) > 5000 or k + 1 > d:
                    continue
                if all(frozenset(S) in cs for S in combinations(lit, s_)) and \
                        all(frozenset(-x for x in S) in cs for S in combinations(lit, k + 1)):
                    out.append((tuple(lit), k))
                    break
            else:
                continue
            break
    return list(dict.fromkeys(out))


def equation(lits, k):
    return tuple(sorted(abs(l) for l in lits)), (k + sum(l < 0 for l in lits)) & 1


def find(cnf):
    gs = groups(cnf)
    if not gs:
        return None
    sel = V40.solve([equation(*g) for g in gs])
    return None if sel is None else dict(groups=[[list(gs[i][0]), gs[i][1]] for i in sel])


def check(cnf, cert):
    cs = {frozenset(c) for c in cnf}
    acc, rhs = Counter(), 0
    for lits, k in cert['groups']:
        d = len(lits)
        if len({abs(l) for l in lits}) != d or not 0 <= k <= d:
            return False
        if any(frozenset(S) not in cs for S in combinations(lits, d - k + 1)):
            return False
        if k + 1 <= d and any(frozenset(-x for x in S) not in cs for S in combinations(lits, k + 1)):
            return False
        vs, b = equation(lits, k)
        for v in vs:
            acc[v] ^= 1
        rhs ^= b
    return not any(acc.values()) and rhs == 1


def route(raw, work):
    cnf = [tuple(c) for c in raw]
    cert = find(cnf)
    if cert is None or not check(cnf, cert):
        return None, None
    work['step_v99_ek_xor'] += 1
    return False, None


def instances():
    """d = 6, 10: the edge count v*d/2 is odd iff v is odd (UNSAT); even v on a connected graph is SAT."""
    rng = random.Random(99)
    out = []
    for d in (6, 10):
        for v in (11, 15, 21, 31, 41, 61):
            raw, m = even_colouring(rng, v, d)
            out.append((f'ec_d{d}', v, raw, m % 2 == 0))
        for v in (12, 20, 30):
            raw, m = even_colouring(rng, v, d)
            out.append((f'ec_d{d}_even', v, raw, m % 2 == 0))
    base = list(out)
    for fam, v, raw, t in base:
        out.append((fam + '_renamed', v, V88.rename([tuple(c) for c in raw], f'99:{fam}:{v}'), t))
    return out


def main():
    import experiments.claude_v67_ordered_certified as V67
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
            for tag, r in (('v99', route), ('v96', V96.route), ('dispatch', dispatch), ('cdcl', V89.route)):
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
        s[fam] = dict(sizes=[r['v'] for r in g], truth=[r['truth'] for r in g],
                      **{t: [int(r[t]) for r in g] for t in ('v99', 'v96', 'dispatch', 'cdcl')})
    s['sat_certified'] = sum(r['v99'] for r in rows if r['truth'])
    (OUT / 'run.json').write_text(json.dumps(dict(summary=s, rows=rows), indent=1))
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    main()
