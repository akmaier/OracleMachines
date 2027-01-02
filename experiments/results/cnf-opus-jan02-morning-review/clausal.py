"""Classify already completed connected trees with a clause at each positive arity.
Check the criterion against an independent enumeration of all allowed splits and masks.
"""
from collections import Counter
from itertools import combinations, product
import json

from .audit import check


def criterion(rows):
    # All model units positive. Index rows starting at zero.
    parent, occ = {}, {}
    for i, row in enumerate(rows):
        if len(row) == 1:
            continue
        heads = [x for x in row if x > 0]
        if len(heads) != 1:
            return "multiple"
        h, = heads
        for y in (-l for l in row if l < 0):
            if parent.setdefault(y, h) != h:
                return "split"
            occ.setdefault(y, set()).add(i)
    for x in parent:
        seen = set()
        while x in parent:
            if x in seen:
                return "cycle"
            seen.add(x)
            x = parent[x]
    if any(a & b and a-b and b-a for a, b in combinations(occ.values(), 2)):
        return "crossing"
    return "one"


def layout(rows):
    """Fold identical surviving clauses and their forced singleton children."""
    assert criterion(rows) == "one"
    units = {c[0]: i for i,c in enumerate(rows, 1) if len(c) == 1}
    tails = {y: {i for i,c in enumerate(rows, 1) if -y in c} for y in units}
    arcs = {y: next(x for x in rows[min(ids)-1] if x > 0) for y,ids in tails.items() if ids}
    live = {i: (frozenset(c), i) for i,c in enumerate(rows, 1)}

    def mask(s):
        return sorted(map(abs, s)) if s else ""

    def merge(keys):
        first, *rest = sorted(keys)
        residual, t = live.pop(first)
        for k in rest:
            other, u = live.pop(k)
            assert other == residual
            t = [t, u, mask(residual)]
        return residual, t

    def depth(x):
        d = 0
        while x in arcs:
            d += 1
            x = arcs[x]
        return d

    # Process entire levels from the bottom. Siblings with a smaller
    # incidence set must go first even if they had more incoming branches.
    for y in sorted(arcs, key=lambda x: (-depth(x), len(tails[x]), x)):
        _, unit = merge(k for k, (s,t) in live.items() if s == {y})
        keys = [k for k,(s,t) in live.items() if -y in s]
        old, t = merge(keys)
        new = old - {-y}
        assert new
        live[min(keys)] = new, [t, unit, mask(new)]
    _, t = merge(list(live))
    t[2] = ""
    return t


def exhaustive(rows, n):
    """After substituting hidden units, accepted exposed totals must be
    exactly 2**k - 1 at arity k>0. This forces a literal or one full clause.
    Check all bipartitions and masks directly, independently of the criterion.
    """
    full = (1 << len(rows))-1
    all_totals = list(product((False, True), repeat=n))
    accept = [sum(1 << j for j, t in enumerate(all_totals)
                  if any(t[abs(x)-1] == (x > 0) for x in c)) for c in rows]
    bits = [sum(1 << (abs(x)-1) for x in c) for c in rows]
    sup = [0]*(full+1)
    sat = [(1 << (1 << n))-1]*(full+1)
    for s in range(1, full+1):
        bit = s & -s
        sup[s] = sup[s ^ bit] | bits[bit.bit_length()-1]
        sat[s] = sat[s ^ bit] & accept[bit.bit_length()-1]
    viable = [set() for _ in range(full+1)]
    local = [False]*(full+1)
    for s in range(1, full+1):
        shared = sup[s] & sup[full ^ s]
        assert shared or s == full
        if s == full:
            masks = [0]
        else:
            hits = sat[s].bit_count() >> (n-sup[s].bit_count())
            k = hits.bit_length()
            if hits != (1 << k)-1 or k < shared.bit_count():
                continue
            extra = [1 << i for i in range(n) if (sup[s] ^ shared) >> i & 1]
            masks = [shared | sum(t) for t in combinations(extra, k-shared.bit_count())]
        if not s & (s-1):
            local[s] = bool(masks)
            viable[s].update(masks)
            continue
        l = (s-1) & s
        while l:
            r = s ^ l
            if masks and local[l] and local[r]:
                local[s] = True
            if l < r and viable[l] and viable[r]:
                for mask in masks:
                    if any(mask & ~(x|y) == 0 for x in viable[l] for y in viable[r]):
                        viable[s].add(mask)
            l = (l-1) & s
    assert local[full] == bool(viable[full])
    return local[full]


def connected(n, choice):
    reach = {1}
    for _ in range(n):
        for row in choice:
            s = set(map(abs, row))
            if s & reach:
                reach |= s
    return len(reach) == n


def cases(n, maxrows):
    choices = [tuple(x*s for x,s in zip(sub, sign)) for k in range(2,n+1)
               for sub in combinations(range(1,n+1),k)
               for sign in product((1,-1), repeat=k) if 1 in sign and (n<4 or sign.count(1)==1)]
    stats = Counter()
    for r in range(1, maxrows+1):
        for choice in combinations(choices, r):
            if not connected(n, choice):
                continue
            rows = [(j,) for j in range(1,n+1)] + list(choice)
            label = criterion(rows)
            assert (label == "one") == exhaustive(rows,n), rows
            if label == "one":
                check.check(rows, True, layout(rows))
            stats[label] += 1
            stats["subsets"] += (1 << len(rows))-1
            stats["total"] += 1
    return stats


def projected(k):
    # Core x-a-b with k leaves on b, pin x and b positive.
    # Bit 0 is a. The exterior chain has only negative private units.
    assignments = list(product((1, -1), repeat=k+1))
    spectra = Counter()
    fibres = []
    for pins in product((1, -1, 0), repeat=k+1):
        group = {v for v in assignments if all(p in (0,x) for p,x in zip(pins,v))}
        fibres.append(group)
        spectra["".join(map(str, sorted({1 if v[0] == 1 else 2 for v in group})))] += 1
    assert set.union(*fibres) == set(assignments)
    assert sum(map(len, fibres)) == 4**(k+1)
    assert spectra == {"1":3**k, "2":3**k, "12":3**k}
    if k <= 4:
        assert sum(bool(a & b) for a in fibres for b in fibres) == 7**(k+1)
    return dict(spectra)


if __name__ == "__main__":
    check.work.clear()
    totals = {n: cases(n, r) for n, r in [(2,3),(3,4),(4,3)]}
    # A smaller sibling set can have an incoming branch of its own.
    # After removing 5, choosing source 2 before 4 and 3 would be premature.
    deep = [(i,) for i in range(1,6)] + [(1,-2,-3),(1,-2),(3,-4,-5),(3,-4)]
    assert exhaustive(deep, 5)
    check.check(deep, True, layout(deep))
    print(json.dumps(dict(completed=totals, upper=check.work,
                          projections={k:projected(k) for k in range(7)}),
                     indent=2, sort_keys=True))
