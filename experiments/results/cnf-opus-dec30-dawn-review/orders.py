"""Projection of ordered isolated-unit responses onto all selector faces.

Run python3 -B -m experiments.results.cnf-opus-dec30-dawn-review.orders
and compare stdout with orders.json. The proof justifying arbitrary rank
orders in the signed construction is in the December 30 dawn review.
"""
from collections import Counter
from importlib import import_module
from itertools import permutations, product
from math import factorial
import json

prior = import_module("experiments.results.cnf-opus-dec30-midnight-review.bounds")


def faces(r):
    # A vertex is an integer. In each coordinate use 0, 1 or 2 (free).
    for labels in product(range(3), repeat=r):
        fixed = free = 0
        for bit in labels:
            fixed = 2*fixed + (bit == 1)
            free = 2*free + (bit == 2)
        yield free, tuple(v for v in range(1 << r) if v & ~free == fixed)


def uniform_edges(r, pos):
    for i in range(r):
        bit = 1 << i
        if len({pos[v] < pos[v | bit] for v in pos if not v & bit}) > 1:
            return False
    return True


def audit(r, word, cube, direct):
    pos = {v: j for j, v in enumerate(word)}
    assert set(pos) == set(range(1 << r))
    classes = Counter()
    seen = set()
    opposite = 0
    squares = True
    for free, vertices in cube:
        lo = min(vertices, key=pos.get)
        hi = max(vertices, key=pos.get)
        d = lo ^ hi
        if free == d:
            opposite += 1
        elif free.bit_count() == 2:
            squares = False
        key = pos[lo], pos[hi]
        classes[key] += 1
        if direct:
            # Unions in each column. Bit 1 means b=1 occurs, bit 2 b=2.
            cuts = tuple(int(any(pos[v] < j for v in vertices)) +
                         2*int(any(pos[v] >= j for v in vertices))
                         for j in range(1, len(word)))
            assert (cuts.count(2), sum(c != 1 for c in cuts)) == key
            seen.add(cuts)
    assert not direct or len(seen) == len(classes)
    assert 2**r + r*2**(r-1) <= opposite == len(classes) <= 3**r
    assert (opposite == 3**r) == uniform_edges(r, pos) == squares
    assert max(classes.values()) <= 2**(r-1)
    return classes


def exhaustive(r):
    cube = list(faces(r))
    counts = Counter()
    for word in permutations(range(2**r)):
        sizes = audit(r, word, cube, True)
        counts[len(sizes)] += 1
    assert sum(counts.values()) == factorial(2**r)
    return dict(r=r, orders=sum(counts.values()), histogram=counts)


def examples(r):
    cube = list(faces(r))
    k = 1 << r
    gray = [i ^ (i >> 1) for i in range(k)]
    lex = audit(r, list(range(k)), cube, r <= 4)
    sizes = audit(r, gray, cube, r <= 4)
    assert len(lex) == 3**r and len(sizes) == k + r*k//2
    assert sizes[0, k-1] == k//2
    pos = {v: i for i, v in enumerate(gray)}
    augmented = set()
    for free, vs in cube:
        lo, hi = min(vs, key=pos.get), max(vs, key=pos.get)
        assert lo ^ hi == (1 << (free.bit_length()-1) if free else 0)
        # Abstract binary tests on the remaining coordinates. No claim
        # that these columns can be realized by actual attachments.
        augmented.add((lo, hi, tuple(frozenset(v >> i & 1 for v in vs)
                                     for i in range(r-1))))
    assert len(augmented) == len(cube)
    return dict(r=r, models=k, faces=len(cube), lex_classes=len(lex),
                gray_classes=len(sizes), largest_class=max(sizes.values()),
                augmented_classes=len(augmented))


def anchors(r, exponent, denominator):
    # Only integer parameters and selector signs. Never build the large CNF.
    data = prior.parameters(1, 2, r, exponent, denominator)
    k = 2**r
    assigned = [a ^ (a >> 1) for a in range(k)]
    for j in range(k):
        # A positive bit denotes a negative selector value. Exactly
        # the matching anchor has every selector literal false.
        signs = [1 if assigned[j] >> i & 1 else -1 for i in range(r)]
        assert [v for v in range(k) if all(
            signs[i] * (-1 if v >> i & 1 else 1) < 0 for i in range(r)
        )] == [assigned[j]]
    return dict(r=r, exponent=exponent, cutoff=data["p"], by_rank=assigned,
                suffixes=data["suffixes"], unit_tests=data["unit_tests"])


if __name__ == "__main__":
    result = dict(exhaustive=[exhaustive(r) for r in range(1, 4)],
                  controls=[examples(r) for r in range(1, 9)],
                  assignments=[anchors(2, 180, 9), anchors(3, 1024, 129)])
    print(json.dumps(result, indent=2, sort_keys=True))
