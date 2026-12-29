"""Independent check of the nested comparisons for the 18 four-type fibres."""
from collections import Counter
from itertools import product
import json
from pathlib import Path

from .spokes import afternoon, obstruction

HERE = Path(__file__).parent
CONTEXTS = {
    "X": (3, []),
    "A": (5, [(1, 4, 5)]),
    "C1": (6, [(1, 4, 5, -6), (1, 5)]),
    "C2": (6, [(1, -4, -5, -6), (1, 4, 6)]),
    "D": (5, [(1, 4, 5), (1, -4, 5)]),
    "E": (5, [(1, 4), (-1, -4, 5)]),
    "Z": (4, []),
}


def squares():
    # A full square realizes all four private signs, so every nonunit
    # contains +1. There are exactly eight such nonunits.
    clauses = [(1,) + tuple(x for x in yz if x)
               for yz in product((-2, 0, 2), (-3, 0, 3)) if any(yz)]
    marks = list(product((1, -1), repeat=2))

    def image(core, mark):
        def renaming(mapping):
            return tuple(sorted(tuple(sorted((mapping[abs(i)-1]*(1 if i > 0 else -1)
                                              for i in c), key=abs)) for c in core))
        u, v = mark
        return min(renaming((1, 2*u, 3*v)), renaming((1, 3*u, 2*v)))

    groups = {}
    for mask in range(256):
        core = [c for i, c in enumerate(clauses) if mask >> i & 1]
        mapping = {m: image(core, m) for m in marks}
        if len(set(mapping.values())) != 4:
            continue
        faces = {frozenset(t for m, t in mapping.items()
                           if all(not p or p == bit for p, bit in zip(pin, m)))
                 for pin in product((0, -1, 1), repeat=2)}
        key = tuple(sorted(mapping.values()))
        assert groups.setdefault(key, faces) == faces and len(faces) == 9
    assert len(groups) == 18 and len(set().union(*groups)) == 72
    return [sorted(groups[k], key=lambda f: (len(f), sorted(f))) for k in sorted(groups)]


def comparisons(groups):
    return {(i, j, k): (a, b) for i, g in enumerate(groups)
            for j, a in enumerate(g) for k, b in enumerate(g) if a < b}


def manifest(groups):
    path = HERE.parent / "n29-13-fibres" / "fibres.json"
    original = json.loads(path.read_text())
    assignments, values = {}, {}
    # Recover the exact nested pairs from the source witness keys. Check
    # membership again against the independent list of nine faces per core.
    from experiments.claude_n29_13_fibres import WITNESS
    keys = sorted((tuple(map(int, row.split(".")[:3])), row.split(".")[3])
                  for row in WITNESS.split())
    pairs = comparisons(groups)
    assert len(pairs) == 288 and len(keys) == len(original["witnesses"]) == 146
    for (p, tag), entry in zip(keys, original["witnesses"]):
        a, b = pairs[p]
        assert tag == entry["context"] and p[0] == entry["fibre"]
        assert a == frozenset(tuple(map(tuple, r)) for r in entry["smaller"])
        extra = tuple(map(tuple, entry["added"]))
        assert extra in b-a
        for t in a | {extra}:
            result = entry["constant"] if t in a else 3-entry["constant"]
            assert values.setdefault((tag, t), result) == result
        assert p not in assignments
        assignments[p] = tag
    assert len(values) == 88
    return assignments, values


def separates(a, b, tag, values):
    small = {values.get((tag, t)) for t in a}
    return None not in small and len(small) == 1 and any(
        values.get((tag, t)) == 3-next(iter(small)) for t in b-a)


def isolated(groups, results):
    # For q >= 2 the general width bound gives one. Replay its q = 2
    # construction here on every vertex, then count the exact thresholds.
    counts = Counter()
    cells = 0
    for t in sorted(set().union(*(g[-1] for g in groups))):
        assert all(len(c) in (2, 3) for c in t)
        rows = [(i,) for i in range(1, 6)] + list(t)
        tree = ((((1, 4, "1"), 5, "1"), 2, "1245"), 3, "12345")
        for i in range(6, len(rows)+1):
            tree = (tree, i, "" if i == len(rows) else "12345")
        detail = afternoon.replay(rows, tree)
        assert not detail["strict"]
        cells += detail["partial_inputs"]
        word = results["X", t], results["Z", t], 1
        assert tuple(sorted(word, reverse=True)) == word
        counts[word.index(1)] += 1
    assert counts == {0: 1, 1: 17, 2: 54}
    return dict(thresholds=counts, partial_inputs=cells)


def replay():
    groups = squares()
    pairs = comparisons(groups)
    old, source = manifest(groups)
    counts, results = Counter(), {}
    evidence = json.loads((HERE / "square-trees.json").read_text())
    for tag, encoded, tree in evidence:
        t = tuple(map(tuple, encoded))
        assert t in set().union(*(g[-1] for g in groups))
        n, context = CONTEXTS[tag]
        rows = [(i,) for i in range(1, n+1)] + list(t) + context
        assert all(max(c) > 0 for c in rows) and len(rows) == len(set(rows))
        assert (tag, t) not in results
        if tree is None:
            stats = obstruction(rows, False)
            counts["lower_checks"] += 1
            counts["subsets"] += stats["subsets"]
            results[tag, t] = 2
        else:
            report = afternoon.replay(rows, tree)
            counts["trees"] += 1
            counts["partial_inputs"] += report["partial_inputs"]
            results[tag, t] = 1
    assert all(results[k] == val for k, val in source.items())
    assert all(separates(*pairs[p], tag, results) for p, tag in old.items())
    summary, new, remaining = {}, {}, []
    for p, (a, b) in pairs.items():
        name = f"{len(a)}<{len(b)}"
        row = summary.setdefault(name, Counter())
        row["total"] += 1
        if p in old:
            row["previous"] += 1
            continue
        key = ".".join(map(str, p))
        for tag in CONTEXTS:
            if separates(a, b, tag, results):
                new[key] = tag
                row["extra"] += 1
                break
        else:
            remaining.append(key)
            row["remaining"] += 1
    assert len(remaining)+len(new)+len(old) == 288
    for key in remaining:
        a, b = pairs[tuple(map(int, key.split(".")))]
        for tag in ("X", "Z"):
            assert {results[tag, t] for t in a} == {results[tag, t] for t in b}
    return dict(isolated=isolated(groups, results),
                cells=len(results), checks=counts, verified_claims=len(old),
                original_cells=len(source), extra=len(new), additional_witnesses=new,
                additional_by_context=Counter(new.values()), remaining=len(remaining),
                unresolved=remaining, by_shape=summary)


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
