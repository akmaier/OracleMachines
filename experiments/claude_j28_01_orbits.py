"""J28-01: invariant trees and orbits of trees on the opposite-unit refutation.

The refutation U_n has premises (x_i), (-x_i) for i = 1..n and the single line []. Its normalized record set is
R_n = {[]} + the 2n units, and its symmetry group is the full signed group B_n. A tree is a laminar family of
record sets containing R_n, without unary nodes; its leaves are the minimal sets. Record 0 stands for [].

  fixed      exhaustive for n = 1, 2, 3 over every leaf cap L and fan-in cap D up to 2n + 1: the B_n-fixed trees,
             compared with the closed count from the three block levels (singletons, opposite pairs, all units).
  primes     exhaustive for n = 3: every prime dividing the stabilizer order of a tree is at most the larger of
             its leaf size and fan-in; under the 3-cycle every tree not fixed by it has exactly 3 images; under
             B_3 the orbit sizes for L, D <= 2.
  p5         n = 5: the tree with one distinguished pair has exactly 5 images under B_5 with D = 4, L = 2; every
             subgroup of order 24 in S_5 fixes a point (so index-5 subgroups of B_5 are variable stabilizers).
  patterns   the invariant and the distinguished-pair trees as H28-03 patterns of the accepted refutation.

Writes experiments/results/j28-01-orbits/orbits.json.
"""
import itertools
import json
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

from verifier.verify_certificate import check_rup
from experiments.claude_h28_03_quantifiers import check_pattern, join, leaf, nodes

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j28-01-orbits'


def group(n):
    out = []
    for perm in itertools.permutations(range(1, n + 1)):
        for signs in itertools.product((1, -1), repeat=n):
            g = {0: 0}
            for i, (p, s) in enumerate(zip(perm, signs), start=1):
                g[i], g[-i] = s * p, -s * p
            out.append(g)
    return out


def records(n):
    return [0] + [s * i for i in range(1, n + 1) for s in (1, -1)]


def set_partitions(items):
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for part in set_partitions(rest):
        for i in range(len(part)):
            yield part[:i] + [[first] + part[i]] + part[i + 1:]
        yield [[first]] + part


@lru_cache(maxsize=None)
def trees(S):
    """All laminar families on the frozenset S without unary nodes, every leaf size and fan-in allowed."""
    out = [frozenset([S])]
    if len(S) > 1:
        for part in set_partitions(sorted(S)):
            if len(part) < 2:
                continue
            for combo in itertools.product(*(trees(frozenset(b)) for b in part)):
                out.append(frozenset([S]).union(*combo))
    return out


def shape(t):
    """Largest leaf and largest fan-in."""
    nodes = sorted(t, key=len)
    big_leaf, fan = 0, 0
    for nd in nodes:
        kids = [m for m in t if m < nd and not any(m < k < nd for k in t)]
        if kids:
            fan = max(fan, len(kids))
        else:
            big_leaf = max(big_leaf, len(nd))
    return big_leaf, fan


def act(g, t):
    return frozenset(frozenset(g[r] for r in nd) for nd in t)


def closed_count(n, L, D):
    """Fixed trees from the levels S (singletons), P (opposite pairs), U (all units), plus the one-leaf tree."""
    size = {'S': 1, 'P': 2, 'U': 2 * n}
    fan = {('S', 'P'): 2, ('P', 'U'): n, ('S', 'U'): 2 * n}
    top = {'S': 2 * n + 1, 'P': n + 1, 'U': 2}
    levels = ['S', 'U'] if n == 1 else ['S', 'P', 'U']  # for n = 1 the pair is all units
    count = int(L >= 2 * n + 1)
    for r in range(1, len(levels) + 1):
        for chosen in itertools.combinations(levels, r):
            if size[chosen[0]] > L:
                continue
            fans = [fan[a, b] for a, b in zip(chosen, chosen[1:])] + [top[chosen[-1]]]
            count += max(fans) <= D
    return count


def fixed():
    rows = []
    for n in (1, 2, 3):
        G = group(n)
        all_t = trees(frozenset(records(n)))
        info = [(t, shape(t)) for t in all_t]
        fixed_t = [(t, s) for t, s in info if all(act(g, t) == t for g in G)]
        for L in range(1, 2 * n + 2):
            for D in range(2, 2 * n + 2):
                got = sum(s[0] <= L and s[1] <= D for t, s in fixed_t)
                rows.append(dict(n=n, L=L, D=D, fixed=got, closed=closed_count(n, L, D),
                                 exists=got > 0, rule=L >= 2 * n + 1 or (L >= 2 * n and D >= 2) or D >= max(n, 2)))
        rows.append(dict(n=n, all_trees=len(all_t), fixed_any_caps=len(fixed_t)))
    return rows


def order_factors(k):
    out, p = set(), 2
    while k > 1:
        while k % p == 0:
            out.add(p)
            k //= p
        p += 1
    return out


def primes():
    n = 3
    G = group(n)
    cyc = [g for g in G if g[1] == 2 and g[2] == 3 and g[3] == 1]  # the positive 3-cycle
    c = cyc[0]
    cycle = [{r: r for r in records(n)}, c, {r: c[c[r]] for r in records(n)}]
    ok_prime, cyc_sizes, orbit_small = True, Counter(), Counter()
    seen = set()
    for t in trees(frozenset(records(n))):
        big_leaf, fan = shape(t)
        stab = sum(act(g, t) == t for g in G)
        if any(p > max(big_leaf, fan) for p in order_factors(stab)):
            ok_prime = False
        cyc_sizes[len({act(g, t) for g in cycle})] += 1
        if big_leaf <= 2 and fan <= 2 and t not in seen:
            orb = {act(g, t) for g in G}
            seen |= orb
            orbit_small[len(orb)] += 1
    return dict(n=n, group_order=len(G), primes_bounded_by_leaf_or_fan_in=ok_prime,
                cycle_orbit_sizes={str(k): v for k, v in sorted(cyc_sizes.items())},
                cycle_fixed_min_of_max_leaf_fan_in=min(max(shape(t)) for t in trees(frozenset(records(n)))
                                                       if all(act(g, t) == t for g in cycle)),
                orbits_L2_D2={str(k): v for k, v in sorted(orbit_small.items())},
                all_divisible_by_3=all(k % 3 == 0 for k in orbit_small))


def distinguished(n):
    """Pairs of variables 1..n-1 under one node A, then A with the pair of n, then the root with []."""
    pair = [frozenset([i, -i]) for i in range(1, n + 1)]
    A = frozenset().union(*pair[:-1])
    B = A | pair[-1]
    return frozenset(pair + [A, B, B | {0}])


def generated(gens, n):
    pts = tuple(range(n))
    seen, frontier = {pts}, [pts]
    while frontier:
        nxt = []
        for h in frontier:
            for g in gens:
                k = tuple(g[i] for i in h)
                if k not in seen:
                    seen.add(k)
                    nxt.append(k)
        frontier = nxt
    return frozenset(seen)


def p5():
    n = 5
    G = group(n)
    t = distinguished(n)
    stab = sum(act(g, t) == t for g in G)
    perms = list(itertools.permutations(range(n)))
    subs = set()
    for a in perms:
        for b in perms:
            H = generated([a, b], n)
            if len(H) == 24:
                subs.add(H)
    point = all(any(all(h[i] == i for h in H) for i in range(n)) for H in subs)
    return dict(n=n, group_order=len(G), shape=list(shape(t)), stabilizer=stab, images=len(G) // stab,
                order_24_subgroups_of_S5=len(subs), all_fix_a_point=point)


def patterns():
    out = []
    for n in (3, 5, 7):
        premises = [(s * i,) for i in range(1, n + 1) for s in (1, -1)]
        proof = [()]
        accepted = check_rup([list(c) for c in premises], [[]])[0]
        pairs = [join([leaf([(i,)], [i]), leaf([(-i,)], [i])], []) for i in range(1, n + 1)]
        invariant = join([leaf([()], []), join(pairs, [])], [])
        w_inv = check_pattern(invariant, premises, proof, 1)
        pairs = [join([leaf([(i,)], [i]), leaf([(-i,)], [i])], []) for i in range(1, n + 1)]
        dist = join([leaf([()], []), join([join(pairs[:-1], []), pairs[-1]], [])], [])
        w_dist = check_pattern(dist, premises, proof, 1)
        fan = lambda t: max(len(nd.get('children', ())) for nd in nodes(t))
        out.append(dict(n=n, accepted=accepted, invariant_width=w_inv, invariant_max_fan_in=fan(invariant),
                        distinguished_width=w_dist, distinguished_max_fan_in=fan(dist)))
    return out


def main():
    res = dict(fixed=fixed())
    print('fixed done', flush=True)
    res['primes'] = primes()
    print('primes', json.dumps(res['primes']), flush=True)
    res['p5'] = p5()
    print('p5', json.dumps(res['p5']), flush=True)
    res['patterns'] = patterns()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'orbits.json').write_text(json.dumps(res, indent=1, sort_keys=True) + '\n')
    rows = [r for r in res['fixed'] if 'L' in r]
    pr, q = res['primes'], res['p5']
    ok = (all(r['fixed'] == r['closed'] and r['exists'] == r['rule'] for r in rows)
          and pr['primes_bounded_by_leaf_or_fan_in'] and pr['all_divisible_by_3']
          and set(pr['cycle_orbit_sizes']) <= {'1', '3'} and pr['cycle_fixed_min_of_max_leaf_fan_in'] == 3
          and q['images'] == 5 and q['all_fix_a_point'] and q['order_24_subgroups_of_S5'] == 5
          and all(r['accepted'] and r['invariant_max_fan_in'] == r['n']
                  and r['distinguished_max_fan_in'] == r['n'] - 1 for r in res['patterns']))
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
