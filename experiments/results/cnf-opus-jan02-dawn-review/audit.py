"""Audit P01-01 and Q02-01 independently and certify the two-position tails.

Rows are completed models. False literals have negative sign after orientation.
The signature test is used for exclusions only. For each success replay a
specific layout on all partial inputs, including strict masks where claimed.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, permutations, product
import json
from pathlib import Path

from experiments import claude_p01_01_path as path
from experiments import claude_q02_01_exceptions as exceptions

audit = import_module("experiments.results.cnf-opus-jan01-noon-review.prefix")
here = Path(__file__).parent
trees = json.loads((here / "trees.json").read_text())
P, I, N = (1, 2), (1, -2), (-1, 2)


def subsets(items):
    for k in range(1, len(items)+1):
        yield from combinations(items, k)


def tails():
    for core, s, bins in product(subsets([P, I, N]), (-3, 3), subsets([(1, 3), (1, -3)])):
        yield [(1,), (2,), (3,), (4,)] + list(core) + [(1, s, -4)] + list(bins)


def predict(core, ext):
    """Distinguish exact negative, exact positive last, and mixed binary ends."""
    layers = {}
    for row in ext:
        assert 1 in row
        layers.setdefault(len(row), []).append(set(row)-{1})
    high = max(layers)
    assert high >= 3 and set(layers) == set(range(2, high+1)) and core
    if any(len(layer) != 1 for w, layer in layers.items() if w > 2):
        return [2, 2]
    for w in range(high, 3, -1):
        big, small = layers[w][0], layers[w-1][0]
        if not small < big or max(big-small) > 0:
            return [2, 2]
    for z in layers[3][0]:
        if max(layers[3][0]-{z}) > 0 or any(set(map(abs, b)) != {abs(z)} for b in layers[2]):
            continue
        same = layers[2] == [{z}]
        strict = same and z < 0 and (I not in core or set(core) == {I})
        local = set(core) == {I} or (same and (z < 0 or set(core) == {N}))
        return [1 if local else 2, 1 if strict else 2]
    return [2, 2]


def scores(label, rows):
    assert len(set(rows)) == len(rows)
    cert = trees.pop(label, {})
    loc = audit.check(rows, False, cert.get("local"))
    if loc == 2:
        assert not cert
        return [2, 2]
    return [1, audit.check(rows, True, cert.get("strict"))]


def convert(rows, tree):
    if isinstance(tree, int):
        row = rows[tree-1]
        return [row, list(map(abs, row))]
    return [convert(rows, t) for t in tree[:2]] + [list(map(int, tree[2]))]


def deletion(ext):
    # A family of subsets can be ordered as suffixes iff it is a chain.
    for d in [()] + list(subsets([3, 4, 5])):
        kept = [set(row) - {1} - {-v for v in d} for row in ext if not set(d).intersection(row)]
        if all(all(v < 0 for v in s) for s in kept) and all(
                s <= t or t <= s for s, t in combinations(kept, 2)):
            return len(d)


def orbit(ext):
    return min(tuple(sorted(tuple(sorted(1 if l == 1 else perm[abs(l)-3]*(1 if l > 0 else -1)
                                         for l in row)) for row in ext))
               for perm in permutations([3, 4, 5]))


def review(tag, file):
    table = json.loads(file.read_text())["table"]
    seen = set()
    counts = Counter()
    for i, e in enumerate(table):
        core = list(map(tuple, e["core"]))
        assert set(core) <= {P, I, N}
        if tag == "p":
            signs = e["signs"]
            m = len(signs)
            assert 1 <= m <= 4 and set(signs) <= {-1, 1}
            rows = sorted([(1,), (2,)] + core + [(i*s,) for i, s in enumerate(signs, 3)]
                          + [(1,) + tuple(range(3, 3+j)) for j in range(1, m+1)])
            ext = [(1,) + tuple(i*s for i, s in enumerate(signs[:j], 3)) for j in range(1, m+1)]
            seen.add((frozenset(core), tuple(signs)))
            assert len(rows) == e["records"] and e["positive"] == signs.count(1)
        else:
            m = 3
            ext = list(map(tuple, e["exterior"]))
            assert sorted(map(len, ext)) == [2, 3, 4] and all(1 in r for r in ext)
            assert all(len(set(map(abs, r))) == len(r) and set(map(abs, r)) <= {1, 3, 4, 5}
                       for r in ext)
            seen.add((frozenset(core), orbit(ext)))
            rows = sorted([(j,) for j in range(1, 6)] + core + ext)
            assert deletion(ext) == e["least_deletion"]
        label = tag + str(i)
        cert = trees.get(label, {}).get("local")
        value = scores(label, rows)
        assert e["local"] == value[0]
        if value[0] == 1:
            tree = convert(rows, cert)
            if tag == "q":
                failures, k, bound, marks = exceptions.analyse(rows, tree, ext, core)
                assert not failures and k <= bound and k == e["least_deletion"]
                counts["one_with_deletion_"+str(k)] += 1
            elif m == 4:
                assert not path.claims(rows, tree, signs)
                counts["path_checks"] += 1
        counts["strict_one"] += value[1] == 1
        counts["local_one"] += value[0] == 1
        if core and m >= 2:
            assert predict(core, ext) == value, (label, rows, value)
            counts["in_theorem"] += 1
    assert len(seen) == len(table) == (240 if tag == "p" else 832)
    if tag == "q":
        layers = [[(1,)+tuple(x*s for x,s in zip(sub, signs)) for sub in combinations([3,4,5], size)
                   for signs in product([-1,1], repeat=size)] for size in (1,2,3)]
        assert len({orbit(ext) for ext in product(*layers)}) == 104
    return dict(cases=len(table), **counts)


def run():
    report = {}
    for tag, file in [("p", path.OUT/"path.json"), ("q", exceptions.OUT/"exceptions.json")]:
        report[tag] = review(tag, file)
    matrix = {}
    for i, rows in enumerate(tails()):
        core = {r for r in rows if len(r) == 2 and abs(r[1]) == 2}
        ext = [r for r in rows if len(r) > 1 and r not in core]
        value = scores("t"+str(i), rows)
        assert value == predict(core, ext)
        name = "".join(k for k, r in zip("PIN", [P, I, N]) if r in core)
        matrix.setdefault(name, []).append(value)
    assert not trees and len(matrix) == 7 and all(len(v) == 6 for v in matrix.values())
    report.update(tail_matrix=matrix, checks=audit.work)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    run()
