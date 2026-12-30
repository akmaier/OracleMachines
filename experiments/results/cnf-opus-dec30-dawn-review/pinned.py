"""Replay the attachment separating seven pairs of faces.

Run python3 -B -m experiments.results.cnf-opus-dec30-dawn-review.pinned
from the repository root. All inputs are marked models. Compare stdout
with pinned.json. Upper trees use the leaf order in check() below.
"""
from collections import Counter
from importlib import import_module
from itertools import product
from pathlib import Path
import json

mid = import_module("experiments.results.cnf-opus-dec30-midnight-review.nested")
HERE = Path(__file__).parent
CELLS = [(3, 1), (3, 2), (3, 3), (13, 0), (13, 1)]
R = [(1, 4, 5), (-1, 4, 5)]
EXTRA = {"R": R, "plus": R + [(1, 4)], "minus": R + [(1, -4)]}
# Lowercase positive, uppercase negative. U denotes a fresh isolated unit.
SINGLE = {
    "xa": (1, 4), "xA": (1, -4), "Xa": (-1, 4),
    "ab": (4, 5), "aB": (4, -5),
    "xab": (1, 4, 5), "xaB": (1, 4, -5), "xAB": (1, -4, -5),
    "Xab": (-1, 4, 5), "XaB": (-1, 4, -5),
}


def contexts():
    yield "empty", 3, []
    possible = [(1, 4), (1, -4), (-1, 4)]
    for mask in range(8):
        yield f"one_{mask}", 4, [c for j, c in enumerate(possible) if mask >> j & 1]
    yield "UU", 5, []
    # Verify completeness up to swapping the two fresh variables.
    actual = {tuple(t for t in (a, b, c) if t)
              for a, b, c in product((0, -1, 1), (0, -4, 4), (0, -5, 5))
              if sum(bool(t) for t in (a, b, c)) >= 2 and max(a, b, c) > 0}
    def swap(row):
        return tuple(sorted((x if abs(x) == 1 else (9-abs(x))*(1 if x > 0 else -1)
                             for x in row), key=abs))
    assert len(actual) == 16 and len({min(c, swap(c)) for c in actual}) == len(SINGLE)
    assert actual == set(SINGLE.values()) | {swap(c) for c in SINGLE.values()}
    for key, row in SINGLE.items():
        yield key, 5, [row]
    yield "UUU", 6, []
    for key, ctx in EXTRA.items():
        yield key, 5, ctx


def lower(rows, strict, counts):
    result = mid.morning.signature_check(rows, strict)
    assert result["root_states"] == 0
    counts["strict_lower" if strict else "local_lower"] += 1
    counts["nonempty_subsets"] += result["subsets"]


def check(groups):
    trees = json.loads((HERE / "trees.json").read_text())
    counts = Counter()
    table = {}
    for key, n, context in contexts():
        row = {"local": "", "strict": ""}
        certs = trees.pop(key, [None]*5)
        assert len(certs) == len(CELLS)
        for (i, j), tree in zip(CELLS, certs):
            records = sorted(groups[i][-1])[j]
            rows = [(v,) for v in range(1, n+1)] + list(records) + context
            assert len(set(rows)) == len(rows) and all(max(c) > 0 for c in rows)
            if key == "UUU":
                # Collect two isolated units at the first core unit, then
                # re-expose them at arity four. All nonunits have width 2 or 3.
                tree = [[1, 4, "1"], 5, "1"]
                for leaf in [2, 3, 6, *range(7, len(rows)+1)]:
                    exposed = {2: "1245", 3: "12345"}.get(leaf, "123456")
                    tree = [tree, leaf, exposed if leaf < len(rows) else ""]
            if tree is None:
                lower(rows, False, counts)  # strict trees are also local
                row["local"] += "2"
                row["strict"] += "2"
            else:
                result = mid.prior.afternoon.replay(rows, tree)
                assert mid.one(rows, tree) == result["partial_inputs"]
                counts["trees"] += 1
                counts["partial_inputs"] += result["partial_inputs"]
                row["local"] += "1"
                if not result["strict"]:
                    lower(rows, True, counts)
                row["strict"] += "1" if result["strict"] else "2"
        if key in ("R", "plus"):
            assert row["local"] == row["strict"] == "21212"
        else:
            assert len(set(row["local"])) == 1 and row["strict"] == "22222"
        table[key] = row
    assert not trees and len(table) == 24
    return table, counts


def controls():
    # The three contexts have the same complete interface behavior on
    # every partial input. Their own one-table lower checks agree too.
    tables = []
    sizes = Counter()
    for context in EXTRA.values():
        rows = [(1,), (4,), (5,)] + context
        tables.append(mid.morning.tab(rows, [1, 4, 5]))
        lower(rows, False, sizes)
    assert len(tables[0]) == 27 and tables[0] == tables[1] == tables[2]
    assert [tuple(map(abs, c)) for c in EXTRA["plus"]] == [
        tuple(map(abs, c)) for c in EXTRA["minus"]]
    sizes["inputs_per_context"] = 27
    return sizes


def extend(groups, table):
    archive = json.loads((mid.HERE / "nested.json").read_text())
    unresolved = set(archive["all_faces"]["unresolved"])
    assert len(unresolved) == 20
    results = {}
    for (i, j), v in zip(CELLS, table["R"]["local"]):
        t = sorted(groups[i][-1])[j]
        assert groups[i][j] == {t}
        results["R", t] = int(v)
    gains = {}
    for index in sorted(unresolved):
        i, a, b = map(int, index.split("."))
        f, g = groups[i][a], groups[i][b]
        if mid.distinguishes(f, g, "R", results):
            gains[index] = "nested" if f < g else "overlap" if f & g else "disjoint"
    assert set(gains) == {"3.2.3", "3.2.7", "3.3.7", "3.6.8",
                          "13.0.1", "13.0.4", "13.1.4"}
    rest = sorted(unresolved - set(gains))
    by_kind = Counter(archive["all_faces"]["checked_by_kind"]) + Counter(gains.values())
    assert sum(by_kind.values()) == 648 - len(rest) == 635
    closed = 18 - len({k.split(".")[0] for k in rest})
    assert closed == 14
    return dict(new=gains, remaining=rest, by_kind=by_kind, complete_squares=closed)


if __name__ == "__main__":
    groups = mid.prior.squares()
    table, counts = check(groups)
    result = dict(cells=CELLS, table=table, checks=counts, controls=controls(),
                  local_coverage=extend(groups, table))
    print(json.dumps(result, sort_keys=True, indent=2))
