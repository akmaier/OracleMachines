"""Finite proof for three spokes with individual pendant variables.
Run python3 -B -m experiments.results.cnf-opus-jan01-dawn-review.exchange.
"""
from collections import Counter
from functools import lru_cache
from itertools import permutations, product, combinations
import json
from math import prod

# Unit slots 0..5, then one row omitting each spoke i and using pendant 3+i.
ROWS = (14, 21, 35)
ALL = 511
SMALL = [
    ("012345", 0), ("012345", 1), ("012345", 2),
    ("512340", 0),
    ("412305", 0),
    ("052341", 1),
    ("032145", 1),
    ("014325", 2),
    ("013245", 2),
    ("520341", 1),
    ("401325", 2),
    ("210435", 0),
    ("210354", 2),
    ("102543", 0),
    ("102354", 1),
    ("021543", 2),
    ("021435", 1),
    ("253140", 1),
    ("134205", 2),
]


def support(m):
    variables = m & 63
    for j, r in enumerate(ROWS):
        if m & (64 << j):
            variables |= r
    return variables.bit_count()


def exhaustive_masks():
    """All 2,160 moves. A surviving mask identifies one set of whole placements."""
    size = [support(m) for m in range(512)]
    good = [0]*512
    for k, (p, t) in enumerate(product(permutations(range(6)), range(3))):
        moved = [0]
        for x in p:
            moved += [u | (1 << x) for u in moved]
        for m in range(512):
            n = (m & 448) | moved[m & 63]
            if size[m] != size[n] or size[ALL ^ m] < size[ALL ^ n]:
                continue
            if all((r & m and r & n & ~(1 << t)) or not r & (m | n)
                   for i, r in enumerate(ROWS) if m & (64 << i)):
                good[m] |= 1 << k
    dp = {}
    for m in range(1, 512):
        if m & (m-1) == 0:
            dp[m] = Counter({good[m]: 1})
            continue
        out = Counter()
        a = (m-1) & m
        while a:
            b = m ^ a
            if a < b:
                for s, i in dp[a].items():
                    for t, j in dp[b].items():
                        out[good[m] & s & t] += i*j
            a = (a-1) & m
        dp[m] = out
    return dp[ALL]


def direct():
    """Independent set version. Visit each tree separately for the 19 moves."""
    rows = {i+6: ({0, 1, 2}-{i}) | {i+3} for i in range(3)}
    labels = frozenset(range(9))
    def size(slots):
        return len(set().union(*(rows.get(s, {s}) for s in slots)))

    @lru_cache(None)
    def good(slots):
        out = 0
        for k, (word, flip) in enumerate(SMALL):
            assert sorted(word) == list("012345") and flip in range(3)
            perm = list(map(int, word))+[6, 7, 8]
            target = {perm[i] for i in slots}
            if size(slots) != size(target) or size(labels-slots) < size(labels-target):
                continue
            for i in slots & rows.keys():
                if slots & rows[i]:
                    if not (target-{flip}) & rows[i]:
                        break
                elif target & rows[i]:
                    break
            else:
                out |= 1 << k
        return out

    def trees(s):
        valid = good(s)
        if len(s) == 1:
            yield valid
            return
        first = min(s)
        for n in range(len(s)-1):
            for others in combinations(s-{first}, n):
                left = frozenset((first, *others))
                for a in children(left):
                    for b in children(s-left):
                        yield a & b & valid

    @lru_cache(None)
    def children(s):
        return tuple(trees(s))

    result = Counter(trees(labels))
    children.cache_clear()
    return result


def describe(counts):
    assert sum(counts.values()) == prod(range(1, 16, 2))
    assert counts[0] == 0
    blocked = sum(v for s, v in counts.items() if not (s & 7))
    assert blocked == 20850
    return dict(trees=sum(counts.values()), failures=counts[0],
                distinct_sets=len(counts), no_identity=blocked)


if __name__ == "__main__":
    print(json.dumps(dict(all2160=describe(exhaustive_masks()),
                          direct19=describe(direct())), indent=2, sort_keys=True))
