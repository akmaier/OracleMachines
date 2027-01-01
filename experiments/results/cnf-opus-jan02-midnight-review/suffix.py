"""Completed covering rows. Compare the signed suffix criterion with independent
certificates for upper trees and all binary splits for lower bounds."""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
from math import comb
import json

audit = import_module("experiments.results.cnf-opus-jan01-noon-review.prefix")


def layout(nonunits, n):
    # All model units have been oriented positive. Peel one false literal.
    if len(nonunits) != n-1:
        return None
    cols = {len(row): set(row) for row in nonunits}
    leaf = {len(row): i for i, row in enumerate(nonunits, n+1)}
    tree = leaf[n]
    for width in range(n, 1, -1):
        this = cols[width]
        nxt = cols[width-1] if width > 2 else {l for l in this if l > 0}
        if len(nxt) != width-1 or not nxt < this:
            return None
        (removed,) = this - nxt
        if removed > 0:
            return None
        mask = "".join(map(str, sorted(map(abs, nxt))))
        tree = [tree, -removed, mask]
        if width > 2:
            tree = [tree, leaf[width-1], mask]
    return [tree, next(iter(nxt)), ""]


def signed(n):
    units = [(z,) for z in range(1, n+1)]
    by_width = [[tuple(x*s for x, s in zip(col, signs))
                 for col in combinations(range(1, n+1), w)
                 for signs in product((-1, 1), repeat=w) if 1 in signs]
                for w in range(2, n+1)]
    audit.work.clear()
    double = [None, 2, 3] if n == 3 else [None]
    for d in double:
        choices = [combinations(rows, 1+int(w == d)) for w, rows in enumerate(by_width, 2)]
        for groups in product(*choices):
            rows = sum(groups, ())
            tree = layout(rows, n)
            # Strict success implies local success. Local exclusion rules out both.
            audit.check(units + list(rows), tree is not None, tree)
    assert audit.work["trees"] == {2: 2, 3: 6, 4: 24}[n]
    return dict(audit.work)


def projected(n):
    # Positive signed suffixes, with all possible original pins.
    keys = [b for b in product((-1, 1), repeat=n) if 1 in b[-2:]]
    counts = Counter()
    for pins in product((-1, 0, 1), repeat=n):
        scores = {1 if b.count(1) == 1 else 2 for b in keys
                  if all(x in (0, y) for x, y in zip(pins, b))}
        counts["".join(map(str, sorted(scores))) or "UNSAT"] += 1
    # Both exceptional keys occur when the last two pins are free and
    # every earlier pin is either free or negative.
    with_one = 2*2**n - 2**(n-2)
    assert counts == {"UNSAT": 3**(n-2), "1": 4, "12": with_one-4,
                      "2": 8*3**(n-2)-with_one}
    return counts


def crossings(t):
    # Neither of the two incomparable rows in each triple contains the other
    # until at least one of the triple's columns has been deleted.
    rows = []
    for i in range(0, 3*t, 3):
        prefix = set(range(i))
        rows.extend([prefix | {i+2}, prefix | {i, i+1}, prefix | {i, i+1, i+2}])
    assert [len(row) for row in rows] == list(range(1, 3*t+1))

    def nested(deleted):
        rest = [r - set(deleted) for r in rows]
        return all(a <= b or b <= a for a, b in combinations(rest, 2))

    assert nested(range(2, 3*t, 3))
    rejected = sum(not nested(s) for s in combinations(range(3*t), t-1))
    assert rejected == sum(1 for _ in combinations(range(3*t), t-1))
    return rejected


def pair_bound(m):
    # For adjacent widths the smaller one-sided difference is the exact
    # number of deleted columns needed to make the two supports comparable.
    tests = 0
    for j in range(m//8):
        k = m//4 + 2*j
        first = set(range(k))
        freq = Counter(min(len(first - set(b)), len(set(b) - first))
                       for b in combinations(range(m), k+1))
        assert freq == {i: comb(k, i)*comb(m-k, i+1) for i in range(k+1)}
        assert sum(freq.values()) == comb(m, k+1) >= 2**(m//4)
        tests += sum(freq.values())
    return tests


def main():
    report = dict(signed={n: signed(n) for n in range(2, 5)},
                  projections={n: projected(n) for n in range(2, 9)},
                  crossing_exclusions={t: crossings(t) for t in range(1, 7)},
                  adjacent_supports={m: pair_bound(m) for m in range(8, 19)})
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
