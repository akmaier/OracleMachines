"""Arithmetic and visibility checks for the December 28 evening proofs.

The only completed models here consist of all positive units and positive
clauses. No model or refutation is sought. Run with assertions enabled.
"""
from collections import Counter
from itertools import combinations
from math import comb
import json


def full_leaf_bounds(n):
    """The hardest cap in the range L <= n is L = n."""
    N = 1 << n
    # At most one leaf containing the empty premise.
    conflict = n - 1 + (n if n == 3 else 2*n*(n-3))
    # h exposed forces per child, one distinct unit per full leaf.
    forced = max(2*h*(n-min(h, n-1)) for h in range(1, n+1))
    assert conflict < N and forced < N
    out = dict(n=n, cube=N, empty_conflict=conflict, forced=forced)
    if n < 5:
        assert (n-1)*(N//4) + 1 < N
        return out
    # No force or conflict on empty input. Each full leaf excludes
    # every point. It needs >= 4 shorter clauses, even at cap n.
    assert 3*(N//4) + n < N
    leaves = (N+n-5)//(n-4)
    j = (n-1).bit_length()
    t = 1 << j
    excess = sum((t-2**i)*comb(n, i) for i in range(2, j))
    required = (t-n)*leaves + N-t
    assert required > excess
    # Cross-check in units of assignments instead of fractions.
    assert excess * (N//t) == sum(
        2**i * comb(n, i) * max(0, (N >> i) - N//t) for i in range(2, n)
    )
    out.update(scale=t, min_leaves=leaves, available=excess, needed=required,
               deficit=required-excess)
    return out


def windows(q, D):
    a = 3
    ranges = []
    for _ in range(q+2):
        hi = D*(a-1)
        ranges.append((a, hi))
        a = hi+q+1
    n = 2*hi
    assert all(3 <= a <= b <= n//2 for a, b in ranges)
    assert all(b+q < c for (_, b), (c, _) in zip(ranges, ranges[1:]))
    # P_w = [w+1, 2w]. Both endpoints increase with w.
    assert 3 <= n//2 <= n-3
    return n, ranges


def verify_tree(n, extra=0):
    """Build and check a strict one-table tree for the large fragment.

    At arities <= n the only repeated roles are identical unit leaves
    and pairs of distinct units. No canonicalization of large tables
    is needed because every larger arity occurs just once.
    """
    t = 2*n-4
    core = frozenset(range(1, n+1))
    private = tuple(range(n+1, n+2*t+1))
    units = [frozenset([x]) for x in range(1, n+2*t+extra+1)]
    clauses = {}
    for j in range(3, n+1):
        w = n-j
        holes = range(w+1, 2*w+1) if 3 <= w <= n//2 else range(j+1, n+1)
        clauses[j] = core.difference(holes)
        assert len(clauses[j]) == j
    missing = [core-clauses[n-w] for w in range(3, n//2+1)]
    assert all(not a <= b and not b <= a for a, b in combinations(missing, 2))
    records = set(units) | set(clauses.values())
    assert len(records) == len(units)+n-2
    total = Counter(x for c in records for x in c)
    unused = set(records)
    arities = Counter()
    labels = {}

    def node(uses, exposed, role):
        shared = {x for x in uses if uses[x] < total[x]}
        assert shared <= exposed <= set(uses)
        k = len(exposed)
        arities[k] += 1
        assert labels.setdefault(k, role) == role
        if role == 'spine':
            assert k > n and arities[k] == 1
        return uses, exposed

    def leaf(c):
        unused.remove(c)
        return node(Counter(c), c, 'unit' if len(c) == 1 else 'clause')

    def join(left, right, exposed, role):
        a, b = left
        c, d = right
        assert exposed <= b | d  # no reintroduction
        if role == 'pair':
            assert len(a) == len(c) == 1 and len(exposed) == 2
        return node(a+c, exposed, role)

    current = leaf(core)
    for i in range(0, len(private), 2):
        pair = join(leaf(units[n+i]), leaf(units[n+i+1]),
                    frozenset(private[i:i+2]), 'pair')
        current = join(current, pair, core.union(private[:i+2]), 'spine')
    remaining = [clauses[j] for j in range(3, n)] + units[:n]
    assert len(remaining) == t+1
    for i, record in enumerate(remaining[:-1]):
        exposed = core.union(private[:2*t-1-2*i])
        current = join(current, leaf(record), exposed, 'spine')
    current = join(current, leaf(remaining[-1]), frozenset(), 'root')
    for record in units[n+2*t:]:
        current = join(current, leaf(record), frozenset(), 'root')
    assert current == (total, frozenset()) and not unused
    assert all(arities[j] == 1 for j in range(3, n+2*t+1))
    assert sum(arities.values()) == 2*len(records)-1
    return dict(n=n, private_units=2*t+extra, leaves=len(records),
                nodes=sum(arities.values()), maximum=max(arities),
                arities=len(arities), root_count=arities[0])


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    # At n=24 the large-n bound is below 1/2 and decreasing.
    assert 4*24**3 * 5**24 < 8**24 and 5*25**3 < 8*24**3
    assert 2*6*5 < 2**6 and 2*7**2 < 2**7
    rows = [full_leaf_bounds(n) for n in range(3, 65)]
    assert min(r['deficit'] for r in rows if 5 <= r['n'] < 24) == 60
    contexts = []
    for D in (2, 3, 5):
        for q in range(7):
            n, ranges = windows(q, D)
            contexts.append(dict(q=q, D=D, n=n, ranges=ranges, sufficient=4*n-8))
    trees = [verify_tree(windows(q, D)[0], extra)
             for D, q in ((2, 0), (2, 1), (2, 2), (3, 1), (5, 0))
             for extra in (0, 3)]
    print(json.dumps(dict(bounds=rows, contexts=contexts, trees=trees),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
