"""Lift score-one tails to longer signed suffixes, then check projected classes."""
from collections import Counter
from itertools import product
import json

from .audit import I, N, P, audit, predict, tails


def lift(rows, m, strict):
    core = [r for r in rows if len(r) == 2 and abs(r[1]) == 2]
    bins = [r for r in rows if len(r) == 2 and abs(r[1]) == 3]
    s = next(r[1] for r in rows if len(r) == 3)
    chain = [(1, s) + tuple(-v for v in range(4, i+1)) for i in range(4, m+3)]
    ext = bins + chain
    assert predict(core, ext)[int(strict)] == 1
    leaves = [(v,) for v in range(1, m+3)] + core + ext
    idx = lambda row: leaves.index(row) + 1
    mask = lambda xs: "".join(map(str, xs))
    full = mask(range(1, m+3))
    tree = idx(chain[-1])
    if strict and I not in core:
        tree = [tree, 2, full]
        for row in core:
            tree = [tree, idx(row), full]
    for v in range(m+2, 3, -1):
        keep = mask([1] + list(range(3, v)))
        tree = [tree, v, keep]
        if v > 4:
            tree = [tree, idx(chain[v-5]), keep]
    if bins == [(1, -3)] and s == -3:
        tree = [[tree, idx(bins[0]), "13"], 3, "1"]
        if strict:
            end = 1 if I not in core else [1, [idx(I), 2, "1"], "1"]
            tree = [tree, end, ""]
        else:
            tree = [tree, 2, full]
            for row in core:
                tree = [tree, idx(row), full]
            tree = [tree, 1, ""]
    elif core == [I]:
        assert not strict
        tree = [tree, [1, [idx(I), 2, "1"], "1"], full]
        for row in bins:
            tree = [tree, idx(row), full]
        tree = [tree, 3, ""]
    else:
        assert not strict and core == [N] and s == 3 and bins == [(1, 3)]
        tree = [[tree, idx(bins[0]), "13"], idx(N), full]
        tree = [[[tree, 3, "12"], 1, "2"], 2, ""]
    audit.check(leaves, strict, tree)


def projection(m):
    # Core x or a, positive nested widths. First bit a, second innermost z.
    keys = list(product((1, -1), repeat=m+1))
    values = {}
    for key in keys:
        a, *z = key
        ext = [(1,) + tuple(t*i for i,t in enumerate(z[:w], 3)) for w in range(1, m+1)]
        values[key] = predict([P if a == 1 else I], ext)
        assert values[key] == [1+int(1 in z[1:] or a == z[0] == 1), 1+int(1 in z)]
    counts = [Counter(), Counter()]
    seen = set()
    for pins in product((1, 0, -1), repeat=m+1):
        fibre = frozenset(product(*[(p,) if p else (1,-1) for p in pins]))
        seen.add(fibre)
        for i in range(2):
            label = "".join(map(str, sorted({values[k][i] for k in fibre})))
            counts[i][label] += 1
    assert len(seen) == 3**(m+1) and set.union(set(), *seen) == set(keys)
    assert sum(map(len,seen)) == 4**(m+1)
    if m <= 4:
        assert sum(not a.isdisjoint(b) for a in seen for b in seen) == 7**(m+1)
    for i,(only,any_one) in enumerate([(5, 8*2**(m-1)), (3, 3*2**m)]):
        assert counts[i] == {"1": only, "12": any_one-only, "2": len(seen)-any_one}
    return dict(local=counts[0], strict=counts[1])


def main():
    for m in range(2, 7):
        for rows in tails():
            core = [r for r in rows if len(r) == 2 and abs(r[1]) == 2]
            ext = [r for r in rows if len(r) > 1 and r not in core]
            for i, score in enumerate(predict(core, ext)):
                if score == 1:
                    lift(rows, m, bool(i))
    assert audit.work["trees"] == 85
    print(json.dumps(dict(lifts=audit.work, projections={m: projection(m) for m in range(2,9)}),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
