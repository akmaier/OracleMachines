"""Independent finite checks for the binary lower bound on supplied prefixes.

No search for witnesses. Signed-table equality implies equality of the
exclusion counts used below. The outer checks relax to necessary conditions.
"""
from functools import lru_cache
from itertools import combinations, product
import json

from experiments.claude_g27_01_types import UP, table
from verifier.verify_certificate import check_rup


def full(point):
    return tuple(-i if bit else i for i, bit in enumerate(point, 1))


def cover(records, n):
    """Bit mask of excluded assignments in lexicographic order."""
    return sum(1 << i for i, p in enumerate(product((0, 1), repeat=n))
               if any(all(p[abs(x)-1] == (x < 0) for x in c) for c in records))


def split_core():
    """Enumerate all full-support arity-two signatures of the small core."""
    special = [(1,), (2,), (1, 2), (-1, -2)]
    def select(mask):
        return [c for i, c in enumerate(special) if mask & (1 << i)]

    @lru_cache(None)
    def shapes(mask):
        records = select(mask)
        flag = () if mask in (1, 2) else (cover(records, 2).bit_count(),)
        if len(records) <= 2:
            results = [frozenset(flag)]
        else:
            results = []
        # Unordered binary joins, keeping multiplicities for the tree count.
        a = (mask-1) & mask
        while a:
            b = mask ^ a
            if a < b:
                results.extend(l | r | frozenset(flag) for l in shapes(a) for r in shapes(b))
            a = (a-1) & mask
        return results

    # An unused positive binary must be its own leaf. Pairing with an outer
    # record cannot have either allowed outer count.
    cases = {}
    for mask in (11, 15):
        assert cover(select(mask), 2) == 15
        extras = {1} if mask == 11 else set()
        counts = [v | extras for v in shapes(mask)]
        assert all(len(s) >= 3 for s in counts)
        cases[str(mask)] = dict(trees=len(counts), signatures=sorted({tuple(sorted(s)) for s in counts}))

    # Empty root alone suffices on the unpadded example, despite full
    # exposure of every nonroot. It is the root that changes the answer.
    chain = [special[:2], special[:3]]
    for records in chain:
        assert table(UP(records), [1, 2]) == table(UP(special[:2]), [1, 2])
    assert table(UP(special), []) == [None]
    return cases


def small():
    """All choices of disjoint base records in two minimum large nodes."""
    special = [(1,), (2,), (1, 2), (-1, -2)]
    points = [(1, 1), (0, 1), (1, 0)]
    outer = [full(p+bits) for p in points for bits in list(product((0, 1), repeat=3))[:5]]
    assert len(set(outer)) == 15 and len(special)*1 < len(outer)
    assert check_rup([list(c) for c in special+outer], [[]])[0]
    masks = [cover([c for i, c in enumerate(special) if m & (1 << i)], 2) for m in range(16)]
    targets = sum(1 << (2*p[0]+p[1]) for p in points)
    candidates = []
    for a, b in product(range(16), repeat=2):
        if a & b or (masks[a] | masks[b]) & targets != targets:
            continue
        if masks[a].bit_count() == masks[b].bit_count():
            candidates.append((a, b))
    assert not candidates
    alone = [m for m in range(16) if masks[m] & targets == targets]
    assert alone == [11, 15]
    # Check actual total counts of all leaves with at least one wide record.
    ks = sorted({cover(rows, 5).bit_count() for size in (1, 2)
                 for rows in combinations(special+outer, size) if any(len(c) == 5 for c in rows)
                 and any(len(c) < 5 for c in rows)})
    assert all(2 < k < 32 for k in ks)
    assert len(outer) > 2*2*2 and 5 > 2*2 and 2**(5-2) > 2
    return dict(records=len(special+outer), large_pair_candidates=candidates,
                sole_core_masks=alone, mixed_leaf_counts=ks, inner=split_core())


def parameters(L):
    n = 3
    while n <= L or 2**(n//2) <= n*(L-1)+1:
        n += 2
    m = n*(L-1)+1
    r = (L+1)**2
    d = n+max(3, (r-1).bit_length())
    return n, m, r, d


def check_bounds(L):
    n, m, r, d = parameters(L)
    t = 2**(d-n)
    assert 2*L < r <= t and (n+1)*r > (n+m+1)*(L-1)
    assert (n+1)*r > 4*L and m > n*(L-1) and m <= 2**n - n
    # A single leaf cannot include the n units and the all-negative clause.
    assert n > L
    assert 2**(n-1) > L
    gaps = [abs(2**i - 2**(n-i)) for i in range(n+1)]
    assert min(gaps) == 2**(n//2) > m
    return dict(L=L, n=n, m=m, copies=r, d=d, min_gap=min(gaps))


def fixed_examples(L):
    n, m, r, d = parameters(L)
    ones = (1,)*n
    points = [ones] + [ones[:i]+(0,)+ones[i+1:] for i in range(n)]
    fillers = [p for p in product((0, 1), repeat=n) if sum(p) <= n-2][:m-1]
    units = [(i,) for i in range(1, n+1)]
    inner = units + [full(ones)] + [full(p) for p in fillers]
    outside = [full(p+b) for p in points for b in list(product((0, 1), repeat=d-n))[:r]]
    original = units + [full(ones), outside[0]]
    lines = inner[n+1:] + outside[1:]
    assert len(set(original+lines)) == len(inner)+len(outside) == n+m+(n+1)*r
    for extra in ([], lines, lines+[(-1,)]):
        assert check_rup([list(c) for c in original], [list(c) for c in extra]+[[]])[0]
    # Each test point is killed by exactly one compulsory base record.
    for j, p in enumerate(points):
        bad = [i for i, c in enumerate(inner) if all(p[abs(x)-1] == (x < 0) for x in c)]
        assert bad == [n if j == 0 else j-1]
    # Tree with b=1. Each repeated arity is a unit leaf. At either large
    # intermediate join all n core variables remain exposed.
    arities = [1]*n + [n, d] + list(range(2, n)) + [n+2, n+1, 0]
    assert len(arities) == 2*len(original)-1 and d > n+2
    assert all(arities.count(k) == 1 for k in set(arities)-{1})
    # Explicitly compare excluded counts for disjoint sets of compulsory
    # units, with any distribution of up to m full inner clauses.
    for i in range(n+1):
        a, b = 2**n-2**(n-i), 2**n-2**i
        assert min(a, b)+m < max(a, b)
    return dict(L=L, lengths=[len(original), len(original+lines), len(original+lines)+1],
                tested_points=len(points), prefix_checks=3)


if __name__ == '__main__':
    grid = [check_bounds(i) for i in range(1, 65)]
    print(json.dumps(dict(small=small(), caps=len(grid), sample_bounds=grid[:5]+grid[-1:],
                          witnesses=[fixed_examples(i) for i in (1, 2, 3, 4)]), indent=2, sort_keys=True))
