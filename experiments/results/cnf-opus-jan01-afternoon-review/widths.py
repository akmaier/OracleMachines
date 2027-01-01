"""Arithmetic of the disjoint-clause layouts for completed models."""
from itertools import combinations
import json


def clear(F, h):
    # A bad initial segment has a bad shortest witness ending at an obstacle.
    return all(8*i <= w-h+1 for i, w in enumerate(sorted(w for w in F if w >= h), 1))


def schedule(s, F):
    G = 10*s+4
    assert len(F) <= s and all(w > G for w in F)
    r = next(r for r in range(5*s+4, G+1) if clear(F, 2*r) and 4*r not in F)
    h = 2*r
    assert F.isdisjoint([h, h+1, h+2, 2*h])
    # Each entry is either the one-pair base case, a split or a blocked size.
    splits = {1: 0}
    for size in range(2, r+1):
        if h+2*size not in F:
            splits[size] = next(i for i in range(1, size)
                                if i in splits and size-i in splits)
    assert r in splits
    later = {}
    last = 2*h
    for w in sorted(F):
        if w <= last:
            continue
        j = next(j for j in range(1, r+1) if j in splits and w-1+2*j not in F)
        last = w-1+2*j
        later[w-1] = j
        assert j <= 2*sum(w <= z < last for z in F)
    assert sum(later.values()) <= 2*s
    return r, splits, later


def audit(s, F):
    r, splits, jumps = schedule(s, F)
    h = 2*r
    reached = {h, h+1, h+2}
    for j in range(2, r+1):
        if j in splits:
            t = splits[j]
            assert 0 < t < j and {h+2*t, h+2*(j-t)} <= reached
            reached.add(h+2*j)
    assert 2*h in reached and reached.isdisjoint(F)
    assert all(h+2*j in reached and k+2*j not in F for k, j in jumps.items())
    assert all(any(k < w < k+2*j for k, j in jumps.items()) for w in F if w > 2*h)
    return r, len(jumps), sum(jumps.values())


if __name__ == "__main__":
    data = {}
    for s in (1, 2, 3):
        G = 10*s+4
        pool = [*range(G+1, 4*G+4), *(10**9+i for i in range(6))]
        total, max_r, max_jumps, max_pairs = 0, 0, 0, 0
        for size in range(s+1):
            for subset in combinations(pool, size):
                r, jumps, pairs = audit(s, set(subset))
                total += 1
                max_r, max_jumps, max_pairs = max(max_r, r), max(max_jumps, jumps), max(max_pairs, pairs)
        data[s] = dict(tests=total, max_r=max_r, max_jumps=max_jumps, max_pairs=max_pairs)
    print(json.dumps(data, indent=2))
