"""Crossed model units, distinguishing paths and incidence counts."""
from collections import Counter
from itertools import combinations, permutations, product
import json

from experiments.claude_k28_01_single import tab, relabel

x, b = 1, 2


def family(g, k):
    assert g >= 4 and k >= 2*g-2
    private = tuple(range(3, 3+k))
    A = (x, *(-v for v in private[:2*g-2:2]))
    B = (b, *private[1:2*g-2:2])
    R = [(x, v) for v in private]
    T = [(x, -u, -v) for u, v in zip(private, private[1:])]
    H = (private[0], b)
    rows = [A, B, *R, *T, H]
    assert all(not set(c) <= set(d) for c, d in permutations(rows, 2))
    assert len(set(map(abs, A+B))) == 2*g
    return private, A, B, R, T, H


def arms(g, k):
    private, A, B, R, T, H = family(g, k)
    # Include a pinned attachment, also testing the opposite boundary literal.
    extra = tuple(range(3+k, 3+k+g-1))
    G = [(-x, *extra), (x, -extra[0])]
    U = [abs(v) for v in A]
    V = list(B)
    W = [v for v in private if v not in U+V] + list(extra)
    checked = 0
    for signs in product((-1, 1), repeat=k):
        beta = {v: v for v in (x, b, *extra)}
        beta.update({v: v*s for v, s in zip(private, signs)})
        all_units = set(beta.values())
        assert all(all_units.intersection(c) for c in [A, B, *R, *T, H, *G])
        assert all(set(map(abs, c)) <= set(U+V+W) and {beta[i] for i in U+W}.intersection(c)
                   for c in R+T+G)
        assert set(H) <= set(U+V) and set(H).intersection({beta[i] for i in V})
        assert set(U+V+W) == set(beta) and len(U+V+W) == len(beta)
        # Direct table audit of two opposite completions and every paired rung.
        if g != 4 or k != 6 or len(set(signs)) != 1:
            continue
        for j in range(g+1):
            left = [A]+[(beta[i],) for i in V[:j]]
            right = [B]+[(beta[i],) for i in U[:j]]
            if j == g:
                left.append(H)
            sigma = {}
            for v, w in zip(A+tuple(beta[i] for i in V[:j]), B+tuple(beta[i] for i in U[:j])):
                sigma[v], sigma[-v] = w, -w
            xs = sorted(U+V[:j])
            ys = sorted(V+U[:j])
            t, order = relabel(tab(left, xs), xs, sigma)
            assert order == ys and t == tab(right, ys)
            checked += len(t)
    return checked


def path(g, k):
    private, A, B, R, T, H = family(g, k)
    # Enumerate potential orders after the incident pair checks. H must
    # introduce b alone, then every next triple must introduce no position.
    edges = [frozenset(map(abs, row[1:])) for row in T]
    survivors = Counter()
    for order in permutations(private):
        seen = {order[0]}
        if set(H)-seen != {b}:
            continue
        survivors[1] += 1
        used = set()
        for v in order[1:]:
            seen.add(v)
            options = {e for e in edges if e <= seen} - used
            if not options:
                break
            assert len(options) == 1
            used.update(options)
            survivors[len(seen)] += 1
        if len(used) == k-1:
            assert order == private
    assert survivors[k] == 1
    return survivors


def pins(k):
    # Assignment j corresponds to bit j of a fibre.
    masks = [(1 << (1 << k))-1]
    for i in range(k):
        one = sum(1 << j for j in range(1 << k) if j >> i & 1)
        masks = [v for m in masks for v in (m, m & one, m & ~one)]
    assert len(set(masks)) == 3**k and 0 not in masks
    total = sum(v.bit_count() for v in masks)
    overlaps = sum(bool(i & j) for i in masks for j in masks)
    assert total == 4**k and overlaps == 7**k
    return dict(models=2**k, originals=len(masks), incidences=total, overlapping_pairs=overlaps)


if __name__ == "__main__":
    print(json.dumps([dict(g=g, k=k, table_inputs=arms(g, k), path=path(g, k), **pins(k))
                      for g, k in [(4, 6), (4, 7), (5, 8)]], indent=2))
