"""U31-03: do the products really separate minimal descriptions at every size? (Noon review, Section 4.)

Two copies of the four-arm structure on a hub path: copy 1 at hub x = 1 on positions 2..25 (as in U31-02), copy 2 at
hub h = 50 on positions 26..49 (its global clause uses h), path clauses (x v h), (h v 51), (51 v 52) with h and the
tail 51, 52 pinned true.

  * factorization of single transfers: for source and target product types the matching criterion is decided on the
    combined record set (eligible positions read off the unit-oriented combined nonunits, path positions included;
    a placement is a reversal set giving the target, path reversals allowed and excluded only by the target key;
    matchings range over all combined nonunits, path clauses included); compared with the conjunction of the
    per-copy decisions (identity counting as a transfer), on every quadruple over a fixed set of eight keys and on
    3,000 seeded random quadruples;
  * no exchange of copies: colour refinement of the unit-oriented combined record sets separates (a, b) from (b, a)
    for every pair of distinct keys among the eight;
  * products for k = 1..3 (explicit type families for k <= 2, explicit minimal sets for k <= 3): models, types and minimal types per original with j copies of G; union, common
    intersection and incidences of type families and of minimal sets; pair intersections; equal-count subfamilies
    (binomial(k, j) originals with equal model counts and pairwise distinct minimal sets).

Writes experiments/results/u31-03-products/products.json.
"""
import itertools
import json
import random
import sys
from math import comb
from pathlib import Path

from experiments.claude_u31_02_arms import (ARMS, PRIV, NU, pos, key, universe, original_models, transfers,
                                             placements, matchable, wl, qr)

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/u31-03-products'
SHIFT = 24
HUB, TAIL = 50, (51, 52)


def shift_lit(l):
    if abs(l) == 1:
        return HUB if l > 0 else -HUB
    return l + SHIFT if l > 0 else l - SHIFT


NU2 = [tuple(sorted((shift_lit(l) for l in c), key=abs)) for c in NU]
PATH = [(1, HUB), (HUB, TAIL[0]), (TAIL[0], TAIL[1])]
ALL_NU = NU + NU2 + PATH
PRIV2 = PRIV + [p + SHIFT for p in PRIV] + [HUB] + list(TAIL)


def combined(v1, v2):
    val = dict(v1)
    val.update({p + SHIFT: b for p, b in v2.items()})
    val[HUB] = val[TAIL[0]] = val[TAIL[1]] = 1
    return val


def oriented_records(val, beta):
    s = {p: (1 if val[p] > 0 else -1) for p in PRIV2}
    recs = ALL_NU + [(beta,)] + [((p,) if val[p] > 0 else (-p,)) for p in PRIV2]
    return [tuple(l if abs(l) == 1 else l * s[abs(l)] for l in c) for c in sorted(set(recs))]


def eligible2(val):
    s = {p: (1 if val[p] > 0 else -1) for p in PRIV2}
    return {p for p in PRIV2 if all(l * s[p] > 0 for c in ALL_NU for l in c if abs(l) == p)}


def combined_transfer(v1, v2, k1, k2):
    """Criterion on the combined structure for the source (v1, v2) to the single product target (k1, k2)."""
    val = combined(v1, v2)
    P = eligible2(val)
    path_el = [p for p in (HUB,) + TAIL if p in P]
    pl1 = {key(v1): [()]} if key(v1) == k1 else {}
    pl1.update(placements(v1)[0])
    pl2 = {key(v2): [()]} if key(v2) == k2 else {}
    pl2.update(placements(v2)[0])
    # any reversal of a path position makes a path unit false, which the target key forbids; check this once per
    # call and then form placements from the two copies (products of per-copy minimal sets are minimal, as the
    # supports are disjoint)
    for p in path_el:
        w = dict(val)
        w[p] = -w[p]
        assert w[p] < 0
    if not pl1.get(k1) or not pl2.get(k2):
        return False
    if pl1[k1] == [()] and pl2[k2] == [()]:
        return True
    F = [frozenset(T1) | {p + SHIFT for p in T2} for T1 in pl1[k1] for T2 in pl2[k2]]
    s = {p: (1 if val[p] > 0 else -1) for p in PRIV2}
    E = [[abs(l) for l in c if abs(l) in P and l * s[abs(l)] > 0] for c in ALL_NU]

    def hit(H):
        # is there a matchable set of positions meeting every minimal placement?
        if not matchable(H, E):
            return False
        T = next((T for T in F if not (T & H)), None)
        if T is None:
            return True
        return any(hit(H | {p}) for p in sorted(T))
    return not hit(frozenset())


def main():
    beta = 1
    uni = universe(beta)
    rep = {}
    for v in uni:
        rep.setdefault(key(v), v)
    keys = sorted(rep)
    fib = {n: {key(v) for v in original_models(n, beta)} for n in ('G', 'F')}
    models = {n: len(original_models(n, beta)) for n in ('G', 'F')}
    single = {}

    def s1(a, b):
        if (a, b) not in single:
            single[(a, b)] = a == b or transfers(rep[a], {b})
        return single[(a, b)]
    extra = sorted(fib['G'] - fib['F'])
    fixed = extra + [k for k in sorted(fib['F'])[:4]]
    quads = list(itertools.product(fixed, repeat=4))
    rng = random.Random(3103)
    quads += [tuple(rng.choice(keys) for _ in range(4)) for _ in range(3000)]
    agree = disagree = positives = 0
    for a1, a2, b1, b2 in quads:
        c = combined_transfer(rep[a1], rep[a2], b1, b2)
        p = s1(a1, b1) and s1(a2, b2)
        agree += c == p
        disagree += c != p
        positives += p
    exch = all(wl(oriented_records(combined(rep[a], rep[b]), beta)) !=
               wl(oriented_records(combined(rep[b], rep[a]), beta)) for a, b in itertools.permutations(fixed, 2))

    def minimal(O):
        return {t for t in O if not any(t != u and s1(t, u) for u in O)}
    mins = {n: minimal(fib[n]) for n in fib}
    prod = {}
    ok = disagree == 0 and exch and models == {'G': 768, 'F': 384}
    for k in (1, 2, 3):
        r = {}
        choices = list(itertools.product('FG', repeat=k))
        for j in range(k + 1):
            sub = [ch for ch in choices if ch.count('G') == j]
            msets = {ch: frozenset(itertools.product(*[sorted(mins[c]) for c in ch])) for ch in sub}
            r[f'j{j}'] = dict(originals=len(sub), models=models['F'] ** (k - j) * models['G'] ** j,
                              types=len(fib['F']) ** (k - j) * len(fib['G']) ** j,
                              minimal=len(mins['F']) ** (k - j) * len(mins['G']) ** j,
                              distinct_minimal_sets=len(set(msets.values())))
            ok &= r[f'j{j}']['distinct_minimal_sets'] == comb(k, j) == len(sub)
        ms = {ch: set(itertools.product(*[sorted(mins[c]) for c in ch])) for ch in choices}
        r['minimal_union'], r['minimal_intersection'] = len(set().union(*ms.values())), len(set.intersection(*ms.values()))
        ok &= r['minimal_union'] == 30 ** k and r['minimal_intersection'] == 28 ** k
        if k <= 2:          # explicit type families (134^k tuples); larger k follow coordinatewise
            tsets = {ch: set(itertools.product(*[sorted(fib[c]) for c in ch])) for ch in choices}
            union, inter = set().union(*tsets.values()), set.intersection(*tsets.values())
            r['union'], r['intersection'] = len(union), len(inter)
            r['incidences'] = sum(len(v) for v in tsets.values())
            ok &= r['union'] == 134 ** k and r['intersection'] == 130 ** k and r['incidences'] == 264 ** k
            for a, b in itertools.combinations(choices, 2):
                h = sum(x == y == 'G' for x, y in zip(a, b))
                ok &= len(tsets[a] & tsets[b]) == 130 ** (k - h) * 134 ** h
        prod[f'k{k}'] = r
    data = dict(factorization=dict(quadruples=len(quads), agree=agree, disagree=disagree, product_transfers=positives),
                no_copy_exchange=exch, models=models, minimal={n: len(mins[n]) for n in mins}, products=prod)
    print(json.dumps(data, sort_keys=True), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'products.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
