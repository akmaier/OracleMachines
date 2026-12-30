"""Verify local table certificates for two supplied completed spoke pairs.

Run python3 -B -m experiments.results.cnf-opus-dec30-morning-review.spokes
from the repository root. See the morning note for the interval argument.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, permutations, product
import json
from pathlib import Path

from experiments import claude_n29_20_spokes as op

mid = import_module("experiments.results.cnf-opus-dec30-midnight-review.nested")
support = mid.morning.support
HERE = Path(__file__).parent
CORES = [op.F1, op.F2]
assert CORES == [[(1,), (2,), (3,), (1, 2), (1, -3)],
                 [(1,), (2,), (3,), (1, -2), (-1, 3)]]


def clauses(xs):
    return [tuple(x*s for x, s in zip(part, signs))
            for k in range(2, len(xs)+1) for part in combinations(xs, k)
            for signs in product((1, -1), repeat=k) if 1 in signs]


C = clauses((1, 4, 5))
assert list(map(len, C)) == [2]*9 + [3]*7


def interval(i, base, top, tree):
    """Locate legal insertions and check both end trees on all partial inputs."""
    assert 512 <= base <= top < 65536 and base & top == base
    rows = CORES[i] + [(4,), (5,)] + [c for j, c in enumerate(C) if base >> j & 1]
    inputs = mid.one(rows, tree)
    extra = {c for j, c in enumerate(C) if (top ^ base) >> j & 1}

    def visit(t):
        if isinstance(t, int):
            return {rows[t-1]}, set(), t
        left, hidden_l, a = visit(t[0])
        right, hidden_r, b = visit(t[1])
        block = left | right
        seen = set(map(int, t[2]))
        hidden = hidden_l | hidden_r | (support(block) - seen)
        out = [a, b, t[2]]
        forced = set(mid.morning.UP(block).closure([]))
        reduced = [set(c) - {-x for x in forced} for c in block if not forced.intersection(c)]
        for c in sorted(extra):
            if support([c]) <= seen-hidden and (
                    forced.intersection(c) or any(row <= set(c) for row in reduced)):
                rows.append(c)
                extra.remove(c)
                out = [out, len(rows), t[2]]
        return block, hidden, out

    _, _, expanded = visit(tree)
    assert not extra and len(rows) == 7 + top.bit_count()
    return inputs + mid.one(rows, expanded)


def binaries(i):
    # All binary masks use this same tree with the chosen binary leaves appended.
    y, z, imp, other = [(3, 2, 5, 4), (2, 3, 4, 5)][i]
    t = [[[[[[imp, y, "1"], 1, "1"], z, "123"], other, "123"], 6, "1234"], 7, "12345"]
    for j in range(9):
        t = [t, 8+j, "12345"]
    t[2] = ""
    return mid.one(CORES[i] + [(4,), (5,)] + C[:9], t)


def two(covers):
    seen = [set(range(512)), set(range(512))]
    inputs = sum(binaries(i) for i in range(2))
    sizes = Counter()
    for i, a, b, t in covers:
        inputs += interval(i, a, b, t)
        sizes[i] += 1
        mask = b ^ a
        while True:
            seen[i].add(a | mask)
            if not mask:
                break
            mask = (mask-1) & (b ^ a)
    assert seen[0] == seen[1] == set(range(65536))
    return dict(intervals=[sizes[i] for i in range(2)], masks=len(seen[0]),
                binary_masks=512, partial_inputs=inputs)


def three(cells):
    xs = (1, 4, 5, 6)
    freq = Counter()

    def rename(group, perm):
        p = dict(zip(xs, (1, *perm)))
        return tuple(sorted(tuple(sorted((p[abs(x)] if x > 0 else -p[-x] for x in c),
                                         key=abs)) for c in group))

    for k in (1, 2):
        for g in combinations(clauses(xs), k):
            if support(g) == set(xs):
                freq[min(rename(g, p) for p in permutations(xs[1:]))] += 1
    assert len(freq) == 303 and sum(freq.values()) == 1383
    inputs = upper = lower = 0
    tally, orbits = Counter(), Counter()
    first_two = None
    for data, mult, t0, t1 in cells:
        g = tuple(map(tuple, data))
        assert freq.pop(g) == mult
        pair = []
        for core, tree in zip(CORES, (t0, t1)):
            rows = core + [(4,), (5,), (6,)] + list(g)
            if tree is None:
                assert mid.morning.signature_check(rows, False)["root_states"] == 0
                lower += 1
                pair.append("2")
            else:
                inputs += mid.one(rows, tree)
                upper += 1
                pair.append("1")
        key = ",".join(pair)
        if key == "2,2" and first_two is None:
            first_two = data
        orbits[key] += 1
        tally[key] += mult
    assert not freq and tally == {"1,1": 1281, "2,2": 102}
    return dict(minima=tally, orbits=orbits, first_two=first_two, upper=upper,
                lower=lower, partial_inputs=inputs)


def original(named):
    saved = json.loads((HERE.parent / "n29-20-spokes/spokes.json").read_text())
    seen = set()
    inputs = 0
    for tag, i, t in named:
        ctx = op.NAMED[tag]
        rows = CORES[i] + [(x,) for x in sorted(support(ctx)-{1})] + ctx
        inputs += mid.one(rows, t)
        assert saved["summary"]["named"][tag][i] == 1
        seen.add((tag, i))
    assert seen == set(product(op.NAMED, range(2))) and len(seen) == 32
    assert len(saved["rows"]) == 675
    for row, ctx in zip(saved["rows"], op.contexts(), strict=True):
        assert ctx == list(map(tuple, row["context"])) and set(ctx) <= set(C)
        assert row["minima"] == [1, 1]
    return dict(named=len(op.NAMED), partial_inputs=inputs, small=len(saved["rows"]))


if __name__ == "__main__":
    named, covers, cells = json.loads((HERE / "trees.json").read_text())
    print(json.dumps(dict(original=original(named), two=two(covers), three=three(cells)),
                     indent=2, sort_keys=True))
