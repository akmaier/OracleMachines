"""X8: a growing obstruction for boundary-table reuse.

Residuals over b boundary variables x_1..x_b (plus auxiliaries), compared
by a cheap structural signature (#vars, #clauses, clause-length histogram,
sorted signed variable degrees) and by their feasible boundary set
F(R) = {a in {0,1}^b : R with x = a is satisfiable}.
  F1 (blocking)  for S a complement-closed subset of {0,1}^b with |S| = 2^(b-1):
                 R_S = one clause blocking each a not in S. All R_S share the
                 signature (each variable occurs 2^(b-2) times with each sign);
                 the number of distinct F(R_S) = C(2^(b-1), 2^(b-2)).
  F2 (parity)    for W a subset of {1..b} with |W| = b/2: P_W = an XOR chain
                 (fresh carries) forcing XOR_{i in W} x_i = 1, plus an
                 unconstrained XOR chain over the other b/2 variables; all
                 P_W are isomorphic (a boundary permutation maps one to
                 another), so they share every isomorphism-invariant key; the
                 number of distinct F(P_W) = C(b, b/2).
Per width: signature equality (computed over all / sampled members),
distinct feasible sets (truth tables by V89 per boundary assignment, small
b), a distinguishing suffix for one pair (the boundary units of a in
F(R) \\ F(R'), CDCL: SAT vs UNSAT), exact-table bits (2^b per residual) and
the information bound log2(#relations), and reduced-OBDD node counts of
F under the natural variable order (sampled members).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x8_boundary_obstruction
Written by Opus (Claude Opus 5.5) for todo.md task X8.
"""
from collections import Counter
from itertools import combinations, product
import json
from math import comb, log2
from pathlib import Path
import random

import experiments.claude_v89_fast_cdcl as V89

OUT = Path('experiments/results/x8-boundary-obstruction')


def signature(cls):
    vs = sorted({abs(l) for c in cls for l in c})
    deg = Counter((abs(l), l > 0) for c in cls for l in c)
    return (len(vs), len(cls), tuple(sorted(Counter(len(c) for c in cls).items())),
            tuple(sorted((deg[(v, True)], deg[(v, False)]) for v in vs)))


def f1(b, S):
    out = []
    for a in product((0, 1), repeat=b):
        if a not in S:
            out.append(tuple(-(i + 1) if a[i] else (i + 1) for i in range(b)))
    return out


def complement(a):
    return tuple(1 - x for x in a)


def f1_sets(b, rng, limit):
    pairs = sorted({min(a, complement(a)) for a in product((0, 1), repeat=b)})
    k = len(pairs) // 2
    total = comb(len(pairs), k)
    if total <= limit:
        chosen = list(combinations(range(len(pairs)), k))
    else:
        seen = set()
        while len(seen) < limit:
            seen.add(tuple(sorted(rng.sample(range(len(pairs)), k))))
        chosen = sorted(seen)
    return [frozenset(x for i in ch for x in (pairs[i], complement(pairs[i]))) for ch in chosen], total


def xor_chain(lits, fresh, out):
    """Tseitin XOR chain; returns the output variable."""
    cur = lits[0]
    for l in lits[1:]:
        z = fresh()
        out += [(-cur, -l, -z), (cur, l, -z), (cur, -l, z), (-cur, l, z)]
        cur = z
    return cur


def f2(b, W):
    nxt = [b]

    def fresh():
        nxt[0] += 1
        return nxt[0]
    out = []
    o1 = xor_chain([i + 1 for i in sorted(W)], fresh, out)
    out.append((o1,))
    o2 = xor_chain([i + 1 for i in range(b) if i not in W], fresh, out)
    z = fresh()                                    # unconstrained: o2 v z, with z free (keeps one unit-free clause)
    out.append((o2, z))
    return out


def feasible(cls, b):
    return frozenset(a for a in product((0, 1), repeat=b)
                     if V89.cdcl(list(cls) + [((i + 1) if a[i] else -(i + 1),) for i in range(b)], Counter())[0] == 'SAT')


def obdd_size(F, b):
    """Reduced OBDD node count (order x_1..x_b) of the indicator of F."""
    table = {}

    def node(level, prefix):
        if level == b:
            return ('T',) if prefix in F else ('F',)
        lo, hi = node(level + 1, prefix + (0,)), node(level + 1, prefix + (1,))
        if lo == hi:
            return lo
        key = (level, lo, hi)
        table.setdefault(key, key)
        return key
    node(0, ())
    return len(table) + 2


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(8008)
    rows = []
    for b in (3, 4, 5, 6):
        sets, total = f1_sets(b, rng, 200)
        sigs = {signature(f1(b, S)) for S in sets}
        check = sets[:12]
        feas_ok = all(feasible(f1(b, S), b) == S for S in check)
        S, T = sets[0], sets[1]
        a = sorted(S - T)[0]
        units = [((i + 1) if a[i] else -(i + 1),) for i in range(b)]
        sizes = [obdd_size(S_, b) for S_ in sets[:50]]
        rows.append(dict(family='F1_blocking', b=b, residual_clauses=2 ** (b - 1), relations=total,
                         info_bits=round(log2(total), 2), table_bits=2 ** b, members_checked=len(sets),
                         signatures=len(sigs), feasible_equals_S=feas_ok,
                         suffix=list(a), suffix_R=V89.cdcl(f1(b, S) + units, Counter())[0],
                         suffix_Rprime=V89.cdcl(f1(b, T) + units, Counter())[0],
                         obdd_min=min(sizes), obdd_max=max(sizes)))
        print(json.dumps(rows[-1]), flush=True)
    for b in (4, 6, 8, 10):
        Ws = list(combinations(range(b), b // 2))
        if len(Ws) > 60:
            Ws = sorted(rng.sample(Ws, 60))
        sigs = {signature(f2(b, set(W))) for W in Ws}
        feas = {}
        for W in Ws[:8]:
            feas[W] = feasible(f2(b, set(W)), b)
            assert feas[W] == frozenset(a for a in product((0, 1), repeat=b) if sum(a[i] for i in W) % 2 == 1)
        W1, W2 = Ws[0], Ws[1]
        a = sorted(feas[W1] - feas[W2])[0]
        units = [((i + 1) if a[i] else -(i + 1),) for i in range(b)]
        sizes = [obdd_size(feas[W], b) for W in Ws[:8]]
        total = comb(b, b // 2)
        rows.append(dict(family='F2_parity', b=b, residual_clauses=len(f2(b, set(Ws[0]))), relations=total,
                         info_bits=round(log2(total), 2), table_bits=2 ** b, members_checked=len(Ws),
                         signatures=len(sigs), isomorphic=True, feasible_is_parity=True,
                         suffix=list(a), suffix_R=V89.cdcl(f2(b, set(W1)) + units, Counter())[0],
                         suffix_Rprime=V89.cdcl(f2(b, set(W2)) + units, Counter())[0],
                         obdd_min=min(sizes), obdd_max=max(sizes)))
        print(json.dumps(rows[-1]), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
