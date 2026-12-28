"""Checks on completed records, finite incidence graphs and integer multiplicities.

No large clause expansion is performed. The arithmetic for a width counts
disjoint binary cylinders. All bounds and quantifiers are proved in the note.
"""
from collections import Counter
from itertools import combinations, permutations, product
import json
from pathlib import Path

from experiments.claude_g27_01_types import UP
from experiments.claude_l28_05_glue import completed, fragments, models


def inventory():
    """Orbit counts for L28-09. Orient a supplied model to be all true."""
    xs = (1, 2, 3)
    clauses = [tuple(x*s for x, s in zip(support, signs))
               for w in xs for support in combinations(xs, w)
               for signs in product([-1, 1], repeat=w)]
    slots = {c: 1 << i for i, c in enumerate(clauses)}
    images = []
    for p in permutations(xs):
        for signs in product([-1, 1], repeat=3):
            g = {s*x: s*y*z for x, y, z in zip(xs, p, signs) for s in (-1, 1)}
            images.append([slots[tuple(sorted((g[x] for x in c), key=abs))]
                           for c in clauses])
    valid = [i for i, c in enumerate(clauses) if max(c) > 0]
    masks = [sum(1 << (abs(x)-1) for x in c) for c in clauses]
    out = {}
    archived = Path('experiments/results/l28-09-sat/sat.json')
    previous = json.loads(archived.read_text())['by_clauses']
    for k in range(1, 8):
        seen = set()
        for row in combinations(valid, k):
            support = 0
            for i in row:
                support |= masks[i]
            if support == 7:
                seen.add(min(sum(g[i] for i in row) for g in images))
        out[str(k)] = len(seen)
        assert len(seen) == sum(previous[str(k)].values())
    assert sum(out.values()) == 11541
    return out


def completion_classes():
    """Canonical completed record sets in each fibre, fixing the interface."""
    def orbit(rows):
        return min(tuple(sorted(tuple(x if abs(x) == 1 else sign*x for x in c)
                                for c in rows)) for sign in (-1, 1))

    def family(F):
        return frozenset((a[1], orbit(completed(F, a))) for a in models(F))

    sample = fragments(2)
    first = [(1,), (-1, 2)]
    second = first + [(2,)]
    assert orbit(first) != orbit(second) and family(first) == family(second)
    assert all(any(set(row) == set(f) for row in sample) for f in (first, second))
    a = len({orbit(f) for f in sample})
    b = len({family(f) for f in sample})
    assert len(sample) == 68 and a == 37 and 16 <= b < a
    return dict(sample=len(sample), original_orbits=a, completion_families=b)


def active_faces(rows, n, w):
    """Check all smallest active inputs against literal deletions."""
    faces = {frozenset(c[:i]+c[i+1:]) for c in rows if len(c) == w for i in range(w)}
    up = UP([list(c) for c in rows])
    observed = set()
    for k in range(w):
        for subset in combinations(range(1, n+1), k):
            for signs in product([-1, 1], repeat=k):
                partial = tuple(x*s for x, s in zip(subset, signs))
                val, _, conflict = up.run([-x for x in partial])
                if conflict is not None or len(val) > k:
                    assert k == w-1
                    observed.add(frozenset(partial))
    assert observed == faces


def shadows():
    visited = 0
    for n in (3, 4):
        for w in range(2, n):
            short = [tuple(x*s for x, s in zip(sub, signs))
                     for sub in combinations(range(1, n+1), w)
                     for signs in product([-1, 1], repeat=w)]
            for k in range(1, n):
                for block in combinations(short, k):
                    active_faces(block + (tuple(range(1, n+1)),), n, w)
                    visited += 1
    # Distinct signed binary completions of a fixed (w-2)-face are
    # edges. Group edge-disjoint matchings with the same vertex set.
    matchings = (((1, 2), (3, 4)), ((1, 3), (2, 4)), ((1, 4), (2, 3)))
    for base in ((), (5,), (-5, 6)):
        edges = set()
        for t, pairs in enumerate(matchings, 1):
            edges.update(pairs)
            degrees = Counter(v for e in edges for v in e)
            assert min(degrees.values()) == t and len(edges) >= t*(t+1)//2
            active_faces(tuple(base + pair for pair in pairs), 4+len(base), len(base)+2)
    for n in range(3, 129):
        assert max(t*n-t*(t+1)//2 for t in range(1, n+1)) == n*(n-1)//2
        assert n*(n-1) < 2**n
    return dict(small_leaf_sets=visited, matching_layers=9, capacity_n=[3, 128])


def packing():
    """Exhaust small residual width counts, allowing unit/record pairings."""
    vectors = states = 0
    for size in range(1, 5):
        widths = range(3, 3+size)
        # Disjoint excluded fractions at the same minimum width distinguish
        # singletons and pairs, including two records of the same width.
        types = [(j,) for j in widths] + [(j, k) for j in widths for k in widths if k >= j]
        assert len({(min(row), sum(1 << (8-j) for j in row)) for row in types}) == len(types)
        for counts in product(range(1, 13), repeat=size):
            if any(counts[i] <= sum(counts[:i]) for i in range(size)):
                continue
            vectors += 1
            # Every tree component of a deficient packing would balance
            # its two colour classes, even when some vertices are absent.
            for signs in product((-1, 0, 1), repeat=size):
                if any(signs):
                    states += 1
                    assert sum(a*b for a, b in zip(counts, signs)) != 0
    return dict(superincreasing_vectors=vectors, signed_subsets=states)


def windows(n, m, D, q):
    a = m+1
    rows = []
    for _ in range(q+1):
        h = D*(a-1)
        assert a <= h <= n//2
        rows.append([a, h])
        a = h+q+1
    return rows


def multiplicities(n, m):
    """Compute counts without constructing individual long records."""
    A = 2*n
    assert (1 << m) >= 64*n*n and n % m == 0 and 2 <= m <= n//4
    low, moment = 0, 0
    mass = 0  # units of 2^-n
    smallest_margin = A
    for j in range(m+1, n-2):
        count = A << (j-m-1)
        assert count-low == A
        low += count
        moment += j*count
        mass += count << (n-j)
    assert n*low <= 1 << (n-8)
    top = [(1 << (n-7))-(n-1)*low+moment, (1 << (n-5))+(n-2)*low-moment, 1 << (n-2)]
    for j, count in zip(range(n-2, n+1), top):
        smallest_margin = min(smallest_margin, count-low)
        low += count
        moment += j*count
        if j != n:
            mass += count << (n-j)
    assert smallest_margin == A and mass < 1 << (n-2)
    assert low == sum(1 << (n-i) for i in (7, 5, 2))
    assert moment == sum(j << (n-i) for i, j in zip((7, 5, 2), (n-2, n-1, n)))
    return low+n, moment+n


def ascent(n, m):
    """Track all high arities and the two sorts of retained variable."""
    k = n//m
    q = 2*(k-1)
    sizes = set()
    live = 0
    for _ in range(k-1):
        live += 2
        sizes.add(n+live)
    for i in range(1, k):
        before = live
        live -= 1 if i == 1 else 2
        assert 0 < live < before and i*m < n
        assert n+live not in sizes
        sizes.add(n+live)
    assert live == 1 and sizes == set(range(n+1, n+q+1))
    return q


def same_size():
    n, D = 32768, 2
    large, small = n//4, n//512
    a = multiplicities(n, large)
    b = multiplicities(n, small)
    assert a == b
    q = ascent(n, large)
    assert q == 6 and ascent(n, small) == 1022
    return dict(n=n, private=n-1, cutoffs=[large, small],
                clause_count_bits=a[0].bit_length(), literal_count_bits=a[1].bit_length(),
                equal_counts=True, both_before=[windows(n, m, D, 0) for m in (large, small)],
                added_units=q, smaller_cutoff_windows=windows(n, small, D, q),
                larger_cutoff_high_arities=q)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    print(json.dumps(dict(orbit_counts=inventory(), full_cube=shadows(),
                          completions=completion_classes(),
                          width_counts=packing(), matched_example=same_size()),
                     indent=2, sort_keys=True))
