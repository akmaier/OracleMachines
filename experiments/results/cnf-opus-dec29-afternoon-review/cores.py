"""Classify possible overlapping fibres on one named and two private positions.

Every input is marked all true. Compare the whole collections of marked
types from the same unmarked core before removing their unit restrictions.
"""
from collections import Counter, defaultdict
from itertools import combinations, product
import json


def census():
    # 0 or a signed coordinate. The private assignments are (++,+-,-+,--).
    marks = list(product((1,), (1, -1), (1, -1)))
    clauses = [c for c in product((-1, 0, 1), repeat=3) if 1 in c and c.count(0) <= 1]
    assert len(clauses) == 16

    # Store canonical types as sorted lists of records. None means that
    # a proposed mark contradicts a nonunit record.
    def present(c, mark):
        x, y, z = (s*v for s, v in zip(c, mark))
        return None if 1 not in (x, y, z) else ((x, y, z), (x, z, y))

    image = [{c: present(c, mark) for c in clauses} for mark in marks]

    def identify(rows, mapping):
        cols = [mapping[c] for c in rows]
        if None in cols:
            return None
        return min(tuple(sorted(t[j] for t in cols)) for j in (0, 1))

    groups = defaultdict(set)
    owner = {}
    for size in range(len(clauses)+1):
        for rows in combinations(clauses, size):
            values = [identify(rows, mapping) for mapping in image]
            assert values[0] is not None
            full = frozenset(values) - {None}
            for v in full:
                assert owner.setdefault(v, full) == full
            for pins in product((False, True), repeat=2):
                allowed = {v for mark, v in zip(marks, values)
                           if all(not p or s > 0 for p, s in zip(pins, mark[1:]))}
                groups[full].add(frozenset(allowed) - {None})

    shapes, kinds, coverage = Counter(), Counter(), Counter()
    for full, family in groups.items():
        vertices = {frozenset([v]) for v in full}
        edges = {f for f in family if len(f) == 2 and f != full}
        assert family == vertices | edges | {full}
        degree = tuple(sorted(sum(v in e for e in edges) for v in full))
        shapes[(len(full), len(edges), degree)] += 1
        kinds.update(map(len, family))
        for a, b in combinations(family, 2):
            if a < b or b < a:
                coverage["nested"] += 1
            elif a & b:
                coverage["overlap_incomparable"] += 1
            else:
                coverage["disjoint_in_core"] += 1
    assert shapes == {(1, 0, (0,)): 24734, (2, 0, (0, 0)): 3715,
                      (3, 2, (1, 1, 2)): 348, (4, 4, (2, 2, 2, 2)): 18}
    assert kinds == {1: 33280, 2: 4483, 3: 348, 4: 18}
    assert len(owner) == kinds[1] and sum(kinds.values()) == 38129
    return dict(cores=len(groups), fibre_sizes=dict(kinds), comparisons_within_core=dict(coverage),
                shapes=[dict(types=k, proper_pairs=p, degrees=d, cores=n)
                        for (k, p, d), n in sorted(shapes.items())],
                proper_pair_vs_full=sum(p*n for (k, p, d), n in shapes.items()))


def test_reduction():
    """All possible subcollections of distinct binary cuts, up to inversion."""
    results = {}
    for k, edges in [(3, [(0, 1), (1, 2)]), (4, [(0, 1), (1, 3), (3, 2), (2, 0)])]:
        cuts = [(0,) + rest for rest in product((0, 1), repeat=k-1) if any(rest)]
        faces = [(v,) for v in range(k)] + edges + [tuple(range(k))]
        counts = Counter()
        for mask in range(1 << len(cuts)):
            tests = [t for i, t in enumerate(cuts) if mask >> i & 1]
            def response(f):
                return tuple(frozenset(t[i] for i in f) for t in tests)
            exact = len(set(map(response, faces))) == len(faces)
            vertices = len(set(map(response, faces[:k]))) == k
            nested = all(response(e) != response(faces[-1]) for e in edges)
            assert exact == (vertices and nested)
            counts["families"] += 1
            counts["vertex_separating"] += vertices
            counts["all_separating"] += exact
        results[k] = dict(counts)
    return results


if __name__ == "__main__":
    print(json.dumps(dict(census=census(), reduction=test_reduction()), indent=2, sort_keys=True))
