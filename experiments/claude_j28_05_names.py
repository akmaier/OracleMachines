"""J28-05: fixed unordered decompositions under a finite symmetry group, grouping versus naming.

A tree is a laminar family of records containing the whole record set, without unary nodes; leaves have at most L
records and nodes at most D children. A group G of signed renamings preserving the record set acts on trees.

  grouping   for each case and caps L <= 4, D <= 5: existence of a G-fixed tree is decided by search (recursion over
             G_N-invariant partitions of each fixed node N into at most D parts), and compared with the block-chain criterion: every
             G-orbit O with |O| > L has a chain of G-blocks O = B_0 > B_1 > ... > B_r with |B_r| <= L and
             |B_i| / |B_(i+1)| <= D.
  naming     whether some fixed tree has every node's stabilizer fixes, with sign, every variable shared between the
             node and the other records (so that one signed alignment per node orbit can be transported).

Cases: opposite units U_3 under the 3-cycle and under B_3; U_4 under the 4-cycle and under all sign flips; U_5 under
the 5-cycle; the square proof (x | y), (x | -y), (-x | y), (-x | -y), (x), [] under its symmetry group (by search);
(x_1), ..., (x_4), (-x_1 | ... | -x_4), [] under S_4, whose action on the four units is primitive.

Writes experiments/results/j28-05-names/names.json.
"""
import itertools
import json
import sys
from pathlib import Path

from verifier.verify_certificate import check_rup, normalize

OUT = Path(__file__).resolve().parent.parent / 'experiments/results/j28-05-names'


def signed_group(n):
    out = []
    for perm in itertools.permutations(range(1, n + 1)):
        for signs in itertools.product((1, -1), repeat=n):
            g = {}
            for i, (p, s) in enumerate(zip(perm, signs), start=1):
                g[i], g[-i] = s * p, -s * p
            out.append(g)
    return out


def generated(gens, n):
    ident = {l: l for i in range(1, n + 1) for l in (i, -i)}
    key = lambda g: tuple(g[i] for i in range(1, n + 1))
    seen = {key(ident): ident}
    frontier = [ident]
    while frontier:
        nxt = []
        for h in frontier:
            for g in gens:
                k = {l: g[h[l]] for l in h}
                if key(k) not in seen:
                    seen[key(k)] = k
                    nxt.append(k)
        frontier = nxt
    return list(seen.values())


def cycle(n):
    g = {}
    for i in range(1, n + 1):
        j = i % n + 1
        g[i], g[-i] = j, -j
    return g


def flip(n, i):
    g = {l: l for k in range(1, n + 1) for l in (k, -k)}
    g[i], g[-i] = -i, i
    return g


def img(g, c):
    return tuple(sorted((g[l] for l in c), key=lambda l: (abs(l), l)))


def units(n):
    return [()] + [(s * i,) for i in range(1, n + 1) for s in (1, -1)]


def cases():
    out = []
    for n, name, gens in ((3, 'U3, 3-cycle', [cycle(3)]), (3, 'U3, B3', None),
                          (4, 'U4, 4-cycle', [cycle(4)]), (4, 'U4, sign flips', [flip(4, i) for i in range(1, 5)]),
                          (5, 'U5, 5-cycle', [cycle(5)])):
        G = signed_group(n) if gens is None else generated(gens, n)
        out.append(dict(name=name, records=units(n), G=G))
    square = [(x, y) for x in (1, -1) for y in (2, -2)]
    assert check_rup([list(c) for c in square], [[1], []])[0]
    R = [tuple(sorted(c, key=lambda l: (abs(l), l))) for c in normalize(square + [(1,), ()])]
    G = [g for g in signed_group(2) if {img(g, c) for c in R} == set(R)]
    assert len(G) == 2  # the identity and the flip of y
    out.append(dict(name='square proof', records=R, G=G))
    # a primitive control: S_4 permuting x_1..x_4 in (x_1), ..., (x_4), (-x_1 | -x_2 | -x_3 | -x_4)
    swap = {l: l for k in range(1, 5) for l in (k, -k)}
    swap[1], swap[-1], swap[2], swap[-2] = 2, -2, 1, -1
    G = generated([cycle(4), swap], 4)
    R = [()] + [(i,) for i in range(1, 5)] + [(-1, -2, -3, -4)]
    assert len(G) == 24 and all({img(g, c) for c in R} == set(R) for g in G)
    assert check_rup([list(c) for c in R if c], [[]])[0]
    out.append(dict(name='S4 on four units', records=R, G=G))
    return out


def orbits(R, G):
    seen, out = set(), []
    for r in R:
        if r not in seen:
            o = sorted({img(g, r) for g in G}, key=str)
            seen |= set(o)
            out.append(o)
    return out


def criterion(R, G, L, D):
    if len(R) <= L:
        return True
    for O in orbits(R, G):
        if len(O) <= L:
            continue
        x = O[0]
        rest = O[1:]
        blocks = []
        for r in range(len(O)):
            for extra in itertools.combinations(rest, r):
                B = frozenset((x,) + extra)
                if all((frozenset(img(g, c) for c in B) == B) or not (frozenset(img(g, c) for c in B) & B) for g in G):
                    blocks.append(B)
        memo = {}

        def chain(B):
            if B not in memo:
                memo[B] = len(B) <= L or any(C < B and len(B) <= D * len(C) and chain(C) for C in blocks)
            return memo[B]
        if not chain(frozenset(O)):
            return False
    return True


def partitions(items, k):
    """Set partitions of items into at most k blocks."""
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for part in partitions(rest, k):
        for i in range(len(part)):
            yield part[:i] + [[first] + part[i]] + part[i + 1:]
        if len(part) < k:
            yield [[first]] + part


def node_named(N, H, R):
    """Every stabilizer element fixes, with sign, every variable shared between N and the other records."""
    allv = lambda S: {abs(l) for c in S for l in c}
    shared = allv(N) & allv(set(R) - N)
    return all(g[x] == x for g in H for x in shared)


def search(N, H, R, L, D, memo):
    """(an H-fixed tree on N exists, one whose nodes all satisfy node_named exists). H is the stabilizer of N."""
    key = (N, frozenset(tuple(sorted(g.items())) for g in H))
    if key in memo:
        return memo[key]
    here = node_named(N, H, R)
    fixed, named = False, False
    if len(N) <= L:
        fixed, named = True, here
    if len(N) >= 2 and not (fixed and named):
        for part in partitions(sorted(N, key=str), D):
            if len(part) < 2:
                continue
            blocks = [frozenset(b) for b in part]
            bset = set(blocks)
            if any(frozenset(img(g, c) for c in b) not in bset for g in H for b in blocks):
                continue
            f_all, n_all, todo = True, here, set(blocks)
            while todo:
                b = min(todo, key=lambda t: sorted(map(str, t)))
                todo -= {frozenset(img(g, c) for c in b) for g in H}
                Hb = [g for g in H if frozenset(img(g, c) for c in b) == b]
                f, n = search(b, Hb, R, L, D, memo)
                f_all &= f
                n_all &= n
                if not f_all:
                    break
            fixed |= f_all
            named |= f_all and n_all
            if fixed and named:
                break
    memo[key] = (fixed, named)
    return memo[key]


def main():
    rows = []
    for case in cases():
        R, G = case['records'], case['G']
        for L in range(1, 5):
            for D in range(2, 6):
                fixed, named = search(frozenset(R), G, R, L, D, {})
                rows.append(dict(case=case['name'], group_order=len(G), records=len(R), L=L, D=D,
                                 fixed_tree=fixed, criterion=criterion(R, G, L, D), named_fixed_tree=named))
        print(case['name'], len(G), ' '.join('%d%d:%d%d' % (r['L'], r['D'], r['fixed_tree'], r['named_fixed_tree'])
                                             for r in rows if r['case'] == case['name']), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'names.json').write_text(json.dumps(dict(rows=rows), indent=1, sort_keys=True) + '\n')
    ok = all(r['fixed_tree'] == r['criterion'] for r in rows)
    print('all checks as stated' if ok else 'a check differs', flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
