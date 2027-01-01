"""Build example trees, then check every node directly from its set of clauses.

A full-exposure table with a disjoint residual and independent forced units
has a witness map by matching clauses literalwise and matching signed units.
Only completed records are supplied. No search for models or proofs.
"""
from collections import Counter
from itertools import product
import json
from .widths import schedule


def instance(s, F, free):
    G = 10*s+4
    x, b = 1, 2
    A = [(3+i, 3+G+i) for i in range(G)]
    B = [(3+2*G+i, 3+3*G+i) for i in range(G)]
    Z = [(3+4*G+i, 3+4*G+2*s+i) for i in range(2*s)]
    fixed = 44*s+18
    n = fixed+len(free)
    path = range(3, n+1)
    rows = {(x, v) for v in path} | {(3, b)}
    rows.update((x, -v, -v-1) for v in range(3, n))

    def pair(P, width, guard=None):
        cols = P[:width] if guard is None else [guard] + P[:width-1]
        return tuple(tuple(sorted(c)) for c in zip(*cols))

    for w in range(5*s+4, G+1):
        for P, guards in ((A, B), (B, A+Z)):
            rows.update(pair(P, w))
            for z in guards:
                rows.update(pair(P, w, z))
    model = {v: v for v in range(1, fixed+1)}
    model.update({fixed+i: t*(fixed+i) for i, t in enumerate(free, 1)})
    # A full set of small widths, both boundary signs, repeated wide widths.
    for w in sorted(set(range(2, G+1)) | F):
        outside = tuple(range(n+1, n+w))
        model.update({v: v for v in outside})
        rows.update([(x, *outside), (-x, *outside)])
    cells = rows | {(v,) for v in model.values()}
    assert all(c and set(c).intersection(model.values()) for c in cells)
    return A, B, Z, cells, model, pair


def layout(s, F, free):
    A, B, Z, cells, model, pair = instance(s, F, free)
    r, splits, jumps = schedule(s, F)
    order = sorted(cells)
    index = {c: i for i, c in enumerate(order)}
    unused = set(order)

    def leaf(c):
        unused.remove(c)
        return index[c]

    def unit(v):
        return leaf((model[v],))

    def packet(P, guard, pairs):
        j = len(pairs)
        if j == 1:
            block = tuple(leaf(c) for c in pair(P, r, guard))
            a, b = pairs[0]
            return ((block, unit(a)), unit(b))
        t = splits[j]
        return (packet(P, guard, pairs[:t]), packet(P, pairs[t-1], pairs[t:]))

    left = packet(A, None, B[:r])
    right = packet(B, None, A[:r])
    active = {v for z in A[:r]+B[:r] for v in z}
    singles = sorted(set(model)-active-{v for z in Z for v in z}, reverse=True)
    guard, used, arity = A[r-1], 0, 4*r
    for start, size in sorted(jumps.items()):
        while arity < start:
            right = (right, unit(singles.pop()))
            arity += 1
        right = (right, packet(B, guard, Z[used:used+size]))
        arity += 2*size
        used += size
        guard = Z[used-1]
    for v in singles + [v for z in Z[used:] for v in z]:
        right = (right, unit(v))
    for w in range(5*s+4, r):
        for c in pair(B, w):
            left = (left, leaf(c))
    for c in sorted(unused):
        right = (right, leaf(c))
    return order, (left, right)


def check(order, tree):
    # No dependence on guards, arity scheduling or the choice of packet.
    classes = {}
    seen = set()
    nodes = 0

    stack = [(tree, False)]
    result = []
    while stack:
        t, done = stack.pop()
        if not done and not isinstance(t, int):
            stack.extend([(t, True), (t[1], False), (t[0], False)])
            continue
        nodes += 1
        if isinstance(t, int):
            assert 0 <= t < len(order) and t not in seen
            seen.add(t)
            c = order[t]
            units, clauses = ({c[0]}, []) if len(c) == 1 else (set(), [c])
        else:
            assert len(t) == 2
            (u, a), (v, b) = result.pop(), result.pop()
            units, clauses = u | v, a+b
        assert len(set(map(abs, units))) == len(units)
        # Discard only rows already satisfied by an actual unit in this node.
        # Full support must include coordinates from discarded clauses too.
        residual = [c for c in clauses if units.isdisjoint(c)]
        assert all(len(c) >= 2 for c in residual)
        if t is tree:
            assert not residual and not stack and not result
            break
        coords = [abs(l) for c in residual for l in c]+list(map(abs, units))
        assert len(set(coords)) == len(coords)
        present = set(coords)
        assert all(abs(l) in present for c in clauses for l in c)
        form = len(units), tuple(sorted(map(len, residual)))
        assert classes.setdefault(len(coords), form) == form
        result.append((units, residual))
    assert len(seen) == len(order) and nodes == 2*len(order)-1
    return nodes, len(classes)+1


if __name__ == "__main__":
    reports = []
    for s, F in [(1, set()), (1, {18}), (1, {37}), (2, {29, 90}),
                 (3, {50, 79, 81}), (4, {58, 97, 98, 99}), (4, {99, 120, 132, 145})]:
        counts = Counter()
        for free in product((-1, 1), repeat=3):
            order, tree = layout(s, F, free)
            nodes, arities = check(order, tree)
            counts.update(nodes=nodes, leaves=len(order), models=1)
        r, _, jumps = schedule(s, F)
        reports.append(dict(s=s, F=sorted(F), r=r, jumps=jumps, classes=arities, **counts))
    patterns = list(product((-1, 0, 1), repeat=3))
    assignments = list(product((-1, 1), repeat=3))
    keys = {p: {a for a in assignments if all(x in (0,y) for x,y in zip(p,a))}
            for p in patterns}
    assert len({frozenset(s) for s in keys.values()}) == 27
    assert sum(map(len, keys.values())) == 64
    for p, q in product(patterns, repeat=2):
        hit = 0 if any(x*y == -1 for x,y in zip(p,q)) else 2**sum(x == y == 0 for x,y in zip(p,q))
        assert len(keys[p] & keys[q]) == hit
    overlaps = sum(bool(a & b) for a,b in product(keys.values(), repeat=2))
    assert overlaps == 343
    for a,b in product(assignments, repeat=2):
        assert sum({a,b} <= v for v in keys.values()) == 2**sum(x == y for x,y in zip(a,b))
    print(json.dumps(dict(trees=reports, patterns=len(keys), overlaps=overlaps), indent=2))
