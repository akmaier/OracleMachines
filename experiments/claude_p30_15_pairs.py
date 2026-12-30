"""P30-15: two compatible binary clauses added to isolated units on the morning Gray family.

  * Classification: every unordered pair of distinct binary clauses on x = 1 and fresh 5, 6, 7 that is true under the
    completion (positive units on 1, 5, 6, 7), up to renaming fresh positions; overlap type by shared fresh positions,
    use of x, and whether one clause is (x, -a) (forcing x once a is bound) linked through a to the other.
  * Local end gadget, checked on every pair by exact signed-bijection classes (K28-01): the core root exposes x only
    (class F1); join the private forced core unit y = 2 and the clause units one by one, exposing x, y and the fresh
    positions so far (fully forced classes F3, F4, ...); attach the first clause exposing x, y and the other clause's
    fresh positions (fully forced, arity >= 3); attach the second at empty exposure (empty class). No node has
    arity 2, so the binary leaves' class is the only one at that arity.
  * Lower bound with two exceptional paths: R2(q) = (2q+3)Dm + 2A + (A+3)(3q + ceil(q bitlength(q)/2)); check
    D R2(floor(5 q_i/4)) <= T_(i+1) and the local upper count q_i + 3 + 1 <= floor(5 q_i/4).
  * Strict singleton leaves: S2(q) = 6q + 2m + 10 (two clause children, q+2 terminals); check
    2 S2(3(u_i+1)+2) <= T_(i+1).
  Sizes (L, D, r) = (1, 2, 2) at n = 2^180 and 2^240, the morning suffix sizes.

Writes experiments/results/p30-15-pairs/pairs.json.
"""
import itertools
import json
import sys
from pathlib import Path

from experiments.claude_k28_01_single import tab, canon
from experiments.claude_p30_09_paths import B, scaling
from experiments.claude_p30_13_noon import cdiv

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/p30-15-pairs'
FRESH = (5, 6, 7)


def cls(clauses, xs):
    xs = sorted(xs)
    return (len(xs), canon(tab(clauses, xs), xs)) if xs else (0, tuple(tab(clauses, xs)))


def F(j):
    return cls([(v,) for v in range(10, 10 + j)], set(range(10, 10 + j)))


def binaries():
    out = []
    for a, b in itertools.combinations((1,) + FRESH, 2):
        for sa, sb in itertools.product((1, -1), repeat=2):
            if sa > 0 or sb > 0:
                out.append((sa * a, sb * b))
    return out


def canon_pair(c1, c2):
    best = None
    for perm in itertools.permutations(FRESH):
        mp = dict(zip(FRESH, perm))
        ren = lambda c: tuple(sorted((l if abs(l) == 1 else (mp[abs(l)] if l > 0 else -mp[abs(l)])) for l in c))
        key = tuple(sorted((ren(c1), ren(c2))))
        best = key if best is None or key < best else best
    return best


def kind(c1, c2):
    f1 = {abs(l) for l in c1} - {1}
    f2 = {abs(l) for l in c2} - {1}
    forcing = [c for c in (c1, c2) if 1 in c and len([l for l in c if l < 0]) == 1]
    linked = any({abs(l) for l in c if l < 0} & ({abs(l) for l in d} - {1})
                 for c in forcing for d in (c1, c2) if d != c)
    if linked:
        return 'linked_to_forcing_clause'
    if f1 & f2:
        return 'shared_fresh'
    if (1 in map(abs, c1)) and (1 in map(abs, c2)):
        return 'disjoint_fresh_both_on_x'
    return 'disjoint_fresh'


def gadget(c1, c2):
    V = sorted(({abs(l) for l in c1} | {abs(l) for l in c2}) - {1})
    recs = [(1,), (2,)]
    ok = cls(recs, {1}) == F(1)
    for j, v in enumerate(V, 1):
        recs.append((v,))
        ok &= cls(recs, {1, 2} | set(V[:j])) == F(2 + j)
    rest = {1, 2} | ({abs(l) for l in c2} - {1})
    ok &= cls(recs + [c1], rest) == F(len(rest))
    ok &= cls(recs + [c1, c2], set()) == cls(recs, set())
    return ok, len(V)


def R2(q, D, m):
    A = (D - 1) * m
    return (2 * q + 3) * D * m + 2 * A + (A + 3) * (3 * q + cdiv(q * q.bit_length(), 2))


def S2(q, m):
    return 6 * q + 2 * m + 10


def sizes(L, D, r, n):
    sc = scaling(L, D, r, n)
    m, q, k = sc['m'], sc['q'], 2 ** r
    T = [None] + [D * B(q[i - 1], D, m) for i in range(1, k + 1)]
    u = [None] + [T[i] + r + L for i in range(1, k + 1)]
    return dict(n_bits=n.bit_length(),
                trunk=all(D * R2(5 * q[i] // 4, D, m) <= T[i + 1] for i in range(k)),
                trunk_ratio_max=round(max(R2(5 * q[i] // 4, D, m) / B(q[i], D, m) for i in range(k)), 4),
                local_upper=all(q[i] + 4 <= 5 * q[i] // 4 for i in range(1, k + 1)),
                strict_lower=all(2 * S2(3 * (u[i] + 1) + 2, m) <= T[i + 1] for i in range(1, k)))


def main():
    cs = binaries()
    pairs = {}
    for c1, c2 in itertools.combinations(cs, 2):
        key = canon_pair(c1, c2)
        pairs.setdefault(key, (c1, c2))
    rows, kinds = [], {}
    ok = True
    for key in sorted(pairs):
        c1, c2 = key
        k = kind(c1, c2)
        g1, nv = gadget(c1, c2)
        g2, _ = gadget(c2, c1)
        ok &= g1 and g2
        kinds[k] = kinds.get(k, 0) + 1
        rows.append(dict(pair=[list(c1), list(c2)], kind=k, fresh=nv, gadget_both_orders=g1 and g2))
    sz = [sizes(1, 2, 2, 2 ** 180), sizes(1, 2, 2, 2 ** 240)]
    ok &= all(s['trunk'] and s['local_upper'] and s['strict_lower'] for s in sz)
    data = dict(clauses=len(cs), pair_orbits=len(rows), kinds=kinds, rows=rows, sizes=sz)
    print(json.dumps(dict(clauses=len(cs), pair_orbits=len(rows), kinds=kinds, sizes=sz), sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'pairs.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
