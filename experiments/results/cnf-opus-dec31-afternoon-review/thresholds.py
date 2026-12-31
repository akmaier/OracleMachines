"""Verify the abstract three-value test on every closure on four points
fixing the empty set, including nonseparated examples. No SAT assumptions.
Run python3 -B -m experiments.results.cnf-opus-dec31-afternoon-review.thresholds.
"""
from functools import reduce
from itertools import combinations, product
import json
from operator import and_


def census():
    sets = range(16)
    points = (1, 2, 4, 8)
    pairs = list(combinations(sets, 2))
    systems = tests = separated = merged = 0
    for inner in range(1 << 14):
        closed = {0, 15} | {i+1 for i in range(14) if inner >> i & 1}
        if any((u & v) not in closed for u,v in combinations(closed,2)):
            continue
        systems += 1
        C = [reduce(and_, (v for v in closed if u & v == u)) for u in sets]
        # Middle level = upper threshold for 2 minus upper threshold for 3.
        levels = [(15 ^ u, u ^ v, v) for u,v in product(closed,repeat=2) if v & u == v]
        tests += len(levels)
        images = [tuple(sum(1 << i for i,z in enumerate(parts) if s & z)
                        for parts in levels) for s in sets]
        hull = [sum(t for t in points if t & C[s & C[t]]) for s in sets]
        for s in sets:
            assert s & hull[s] == s and hull[hull[s]] == hull[s]
            assert images[s] == images[hull[s]]
            for t in points:
                if hull[s] & t:
                    continue
                u,v = C[t],C[s & C[t]]
                assert (u ^ v) & t and not (u ^ v) & s
        for a,b in pairs:
            assert (images[a] == images[b]) == (hull[a] == hull[b])
            merged += images[a] == images[b]
        separated += len(set(images)) == 16
    return dict(systems=systems, tests=tests, family_pairs=systems*len(pairs),
                systems_separating_all=separated, indistinguishable_pairs=merged)


if __name__ == '__main__':
    print(json.dumps(census(),indent=2,sort_keys=True))
