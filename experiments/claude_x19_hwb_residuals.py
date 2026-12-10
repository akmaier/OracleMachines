"""X19: polynomial-size boundary residuals that are hard for OBDD-compressed caches.

Residual H_b(x) over boundary x_1..x_b (plus auxiliaries) whose boundary
relation is the hidden weighted bit HWB_b(x) = x_{wt(x)} (0 if wt(x) = 0):
  - a full (two-directional) totalizer over x: s_k <-> (wt(x) >= k), k = 1..b
  - e_k <-> s_k and not s_{k+1}   (wt(x) = k; s_{b+1} = false)
  - t_k <-> e_k and x_k,  y <-> OR_k t_k,  unit (y)
so H_b with x fixed is satisfiable iff HWB_b(x) = 1 (every auxiliary is
functionally determined by x). Size O(b^2) clauses (the totalizer's top node
dominates). The family {H_b o pi : pi a permutation of the boundary labels}
is isomorphism-closed: every member has the same signature and the same
isomorphism-invariant key, while their relations HWB o pi differ.
Bound used (cited, not re-proved here): Bryant (1991) -- every OBDD for
HWB_n, under every variable order, has at least 2^(n/5) nodes; so every
member of the family needs an exponential OBDD under every order.
Measured: clause counts; boundary relation = HWB_b checked exhaustively by
V89 for b <= 12 (all 2^b assignments); reduced-OBDD node counts of HWB_b
under the natural order, the reversed order and 30 random orders (seed
19019), b = 8 .. 20, compared with 2^(b/5); number of distinct relations
HWB o pi among 200 sampled pi (b = 8, 12).

Run from the repository root (scratchpad venv's Python): python3 -m experiments.claude_x19_hwb_residuals
Written by Opus (Claude Opus 5.5) for todo.md task X19.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import random

import experiments.claude_v89_fast_cdcl as V89

OUT = Path('experiments/results/x19-hwb-residuals')


def hwb_residual(b):
    nxt = [b]

    def fresh():
        nxt[0] += 1
        return nxt[0]
    out = []

    def tot(xs):
        if len(xs) == 1:
            return [xs[0]]
        a, c = tot(xs[:len(xs) // 2]), tot(xs[len(xs) // 2:])
        r = [fresh() for _ in range(len(a) + len(c))]
        for i in range(len(a) + 1):
            for j in range(len(c) + 1):
                if i + j >= 1:                     # up: a >= i and c >= j  ->  r >= i + j
                    out.append(tuple(([-a[i - 1]] if i else []) + ([-c[j - 1]] if j else []) + [r[i + j - 1]]))
                if i + j < len(r):                 # down: a <= i and c <= j  ->  r <= i + j
                    out.append(tuple(([a[i]] if i < len(a) else []) + ([c[j]] if j < len(c) else []) + [-r[i + j]]))
        return r
    s = tot(list(range(1, b + 1)))
    ts = []
    for k in range(1, b + 1):
        e = fresh()
        sk, sk1 = s[k - 1], (s[k] if k < b else None)
        out += [(-e, sk)] + ([(-e, -sk1), (-sk, sk1, e)] if sk1 else [(-sk, e)])
        t = fresh()
        out += [(-t, e), (-t, k), (-e, -k, t)]
        ts.append(t)
    y = fresh()
    out += [(-y,) + tuple(ts)] + [(-t, y) for t in ts] + [(y,)]
    return out


def hwb(a):
    w = sum(a)
    return w > 0 and a[w - 1] == 1


def obdd_nodes(b, order):
    """Reduced OBDD node count (internal nodes) of HWB_b under `order` (a permutation of 0..b-1, top first)."""
    tt = bytearray(1 << b)
    for idx in range(1 << b):
        a = [0] * b
        for pos, var in enumerate(order):
            a[var] = (idx >> (b - 1 - pos)) & 1
        tt[idx] = hwb(a)
    nodes = 0
    tt = bytes(tt)
    for level in range(b):
        width = 1 << (b - level)
        subs = {tt[i:i + width] for i in range(0, 1 << b, width)}
        half = width // 2
        nodes += sum(1 for f in subs if f[:half] != f[half:])
    return nodes


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(19019)
    rows = []
    for b in range(8, 21, 2):
        cls = hwb_residual(b)
        row = dict(b=b, clauses=len(cls), vars=max(abs(l) for c in cls for l in c), bound_2_pow_b_over_5=round(2 ** (b / 5), 1))
        if b <= 12:
            bad = 0
            for a in product((0, 1), repeat=b):
                st, _ = V89.cdcl(list(cls) + [((i + 1) if a[i] else -(i + 1),) for i in range(b)], Counter())
                bad += (st == 'SAT') != hwb(a)
            row['relation_mismatches'] = bad
        orders = [list(range(b)), list(range(b))[::-1]] + [rng.sample(range(b), b) for _ in range(30 if b <= 16 else 8)]
        sizes = [obdd_nodes(b, o) for o in orders]
        row.update(obdd_natural=sizes[0], obdd_reversed=sizes[1], obdd_min_sampled=min(sizes), obdd_max_sampled=max(sizes),
                   orders_sampled=len(orders), min_over_bound=round(min(sizes) / 2 ** (b / 5), 1))
        if b in (8, 12):
            rels = set()
            for _ in range(200):
                pi = rng.sample(range(b), b)
                rels.add(tuple(hwb([a[pi[i]] for i in range(b)]) for a in product((0, 1), repeat=b)))
            row['distinct_relations_200_pi'] = len(rels)
        rows.append(row)
        print(json.dumps(row), flush=True)
    (OUT / 'run.json').write_text(json.dumps(dict(rows=rows), indent=1))


if __name__ == '__main__':
    main()
