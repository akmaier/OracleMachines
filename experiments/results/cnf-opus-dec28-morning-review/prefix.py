"""Check descriptions of completed records only. No proof search.

python3 -B -m experiments.results.cnf-opus-dec28-morning-review.prefix
"""
from functools import lru_cache
from itertools import permutations, product
import json
from math import prod

from experiments.claude_g27_01_types import load
from experiments.claude_j28_03_final import tab, up_order, vs
from experiments.claude_j28_04_order import family, key
from verifier.verify_certificate import check_rup, normalize

if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def cube_examples():
    # The two fixed examples have identical full-clause records.
    cube = [tuple(s * i for i, s in enumerate(signs, 1))
            for signs in product([-1, 1], repeat=3)]
    return dict(A=cube + [(1,), (-1,)], B=cube + [(1,), (-1, 2)])


def count_trees(records):
    """Count all unordered binary shapes on ten distinct singleton leaves.

    At each cut splitting the eight full clauses, all three variables
    must be exposed. Only those cuts are scored. Other interfaces need
    not be enumerated because they cannot change these conflict counts.
    """
    assert len(records) == 10 and check_rup(records, [[]])[0]
    points = [set(c) for c in records[:8]]
    excluded = [frozenset(i for i, a in enumerate(points) if a.isdisjoint(c))
                for c in records]
    assert set(excluded[:8]) == {frozenset([i]) for i in range(8)}

    @lru_cache(None)
    def sizes(mask):
        # counts[0] counts all trees. counts[k] tests the filter {1,k}.
        if mask.bit_count() == 1:
            return (1,) * 9
        totals = [0] * 9
        low = mask & -mask
        left = (mask - 1) & mask
        while left:
            if left & low:
                a, b = sizes(left), sizes(mask ^ left)
                for k in range(9):
                    totals[k] += a[k] * b[k]
            left = (left - 1) & mask
        if 0 < (mask & 255) < 255:
            ix = [i for i in range(10) if mask & (1 << i)]
            n = len(set().union(*(excluded[i] for i in ix)))
            # Independently compare every fully assigned row of the UP table.
            rows = tab([records[i] for i in ix], [1, 2, 3])
            assert n == sum(r is None for r, a in zip(rows, product((-1, 0, 1), repeat=3))
                            if 0 not in a)
            assert n >= 2
            for k in range(1, 9):
                if k != n:
                    totals[k] = 0
        return tuple(totals)

    counts = sizes(1023)
    assert counts[0] == prod(range(1, 18, 2)) == 34459425
    return dict(all_shapes=counts[0], surviving_counts={k: counts[k] for k in range(1, 9)
                                                      if counts[k]})


def check_trace(records, small):
    # Replay the existing J28-03 witness for the final line. Each reason
    # either forces the only new variable or is the last, conflicting row.
    order = up_order(records)
    assert order and len(set(order)) == len(order)
    forced = set()
    for i, idx in enumerate(order):
        row = set(records[idx])
        assert not row & forced
        fresh = row - {-x for x in forced}
        if i == len(order) - 1:
            assert not fresh
        else:
            assert len(fresh) == 1
            forced.update(fresh)
        prefix = [records[j] for j in order[:i + 1]]
        assert vs(prefix) == {abs(x) for x in forced}
        if small:
            xs = sorted(vs(prefix))
            expected = [[x] for x in forced] if fresh else [[]]
            assert tab(prefix, xs) == tab(expected, xs)
    # After the first conflict the table is constant at every arity.
    assert tab(prefix, []) == [None] and tab(records, []) == [None]
    return dict(records=len(records), used=len(order), forced=len(forced),
                remaining=len(records)-len(order))


def observe(m):
    """Test the explicit separating contexts for J28-04 on fixed permutations."""
    F, lines, _, names = family(m)
    xs = names['x']
    a, b = names['y1'], names['y2']
    units = [(x,) for x in xs]
    tests = [units, units + [(a,)], units + [(-a, b)]]
    for x in xs:
        rest = [u for u in units if u != (x,)]
        tests += [rest + [(b,)], rest + [(b,), (-a, x)], rest + [(-x, a)]]
    assert len(tests) == 3*m + 3
    observations = {}
    for ordering in permutations(lines):
        k = key(ordering, names)
        if m > 3 and k in observations:
            continue
        vector = tuple(check_rup(F + ctx, ordering)[0] for ctx in tests)
        assert observations.setdefault(k, vector) == vector
    assert len(set(observations.values())) == len(observations) == 2**(m+1) + 2*3**m
    return dict(m=m, contexts=len(tests), named_keys=len(observations),
                all_orderings_checked=m <= 3)


def report():
    examples = cube_examples()
    shapes = {k: count_trees(v) for k, v in examples.items()}
    a, b = [set(row['surviving_counts']) for row in shapes.values()]
    assert a and a <= {4, 5, 8} and b == {7} and a.isdisjoint(b)
    traces = {k: check_trace(v, True) for k, v in examples.items()}
    # A different proof of the same original is allowed only for the
    # one-per-original statement. The two opposite unit records survive.
    for original in examples.values():
        alternate = [(1,), (-1,), ()]
        assert check_rup(original, alternate)[0]
        assert {(1,), (-1,)} <= set(normalize(original + alternate[:-1]))
    F, proof, row = load('random3__164_15')
    assert proof[-1] == [] and all(proof[:-1])
    tracked = check_trace(normalize(F + proof[:-1]), False)
    assert tracked['records'] == 9721 and tracked['used'] == 53
    # The empty clause can have two roles. Removing the proof occurrence
    # and then merging duplicates retains an empty premise.
    assert check_rup([()], [()])[0]
    assert normalize([()] + [()][:-1]) == [()]
    assert [c for c in normalize([(), ()]) if c] == []
    return dict(binary=shapes, traces=traces, archived=dict(id=row['id'],
                proof_sha256=row['proof_sha256'], **tracked),
                alternate_proofs_checked=2, empty_premise_retained=True,
                observer=[observe(m) for m in (2, 3, 4, 5)])


if __name__ == '__main__':
    print(json.dumps(report(), sort_keys=True, indent=2))
