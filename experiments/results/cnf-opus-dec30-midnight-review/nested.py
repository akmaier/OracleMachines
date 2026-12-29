"""Replay certificates on completed model records. Use the same signed table
test on every partial input and an all-grouping lower bound for null trees.

Run python3 -B -m experiments.results.cnf-opus-dec30-midnight-review.nested
from the repository root.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
from pathlib import Path
import json

from experiments.claude_n29_09_biip import equiv
from experiments.claude_n29_12_two import SEP

prior = import_module("experiments.results.cnf-opus-dec29-evening-review.squares")
morning = prior.afternoon.morning
HERE = Path(__file__).parent
CONTEXTS = {
    "V": [(1, 4, -5, 6, 7), (-1, -5, 7)],
    "W": [(-1, -4, -5, -6, 7), (4, -5, 7)],
    "Y": [(-1, -4, -5, -6, 7), (1, 4, 7), (-4, 6)],
    "H": [(1, -4, -5, 6, -7), (1, 6, -7), (4, 6, -7)],
    "G": [(1, -4, 5, -6, -7), (-1, 5, -7), (1, 4, -6)],
    "J": SEP["D"],
}
assert set(CONTEXTS).isdisjoint(prior.CONTEXTS)


def one(rows, tree):
    """Check a full local tree, including exact table transport at each arity."""
    refs = {}
    all_rows = set(rows)
    inputs = 0

    def visit(t):
        nonlocal inputs
        if isinstance(t, int):
            assert 1 <= t <= len(rows)
            block = {rows[t-1]}
            xs = sorted(morning.support(block))
        else:
            assert len(t) == 3
            left, right = visit(t[0]), visit(t[1])
            assert left.isdisjoint(right)
            block = left | right
            xs = list(map(int, t[2]))
            assert xs == sorted(set(xs))
        support = morning.support(block)
        assert support & morning.support(all_rows - block) <= set(xs) <= support
        table = morning.tab(sorted(block), xs)
        assert len(table) == 3**len(xs)
        inputs += len(table)
        if len(xs) in refs:
            other, pos = refs[len(xs)]
            assert (xs == pos and other == table) or equiv(table, xs, other, pos)
        else:
            refs[len(xs)] = table, xs
        return block

    assert visit(tree) == all_rows and tree[2] == ""
    return inputs


def verify(groups):
    counts, results = Counter(), {}
    for key, i, j, tree in json.loads((HERE / "trees.json").read_text()):
        assert 0 <= i < len(groups) and 0 <= j < 4
        t = sorted(groups[i][-1])[j]
        assert groups[i][j] == {t} and (key, t) not in results
        context = CONTEXTS[key]
        n = max(morning.support(context))
        assert not {2, 3} & morning.support(context)
        rows = [(v,) for v in range(1, n+1)] + list(t) + context
        assert all(max(c) > 0 for c in rows) and len(rows) == len(set(rows))
        if tree is None:
            checked = prior.obstruction(rows, False)
            assert checked["root"] == 0
            counts["lower_checks"] += 1
            counts["subsets"] += checked["subsets"]
            results[key, t] = 2
        else:
            counts["partial_inputs"] += one(rows, tree)
            counts["trees"] += 1
            results[key, t] = 1
    return counts, results



def distinguishes(a, b, tag, res):
    # A missing vertex gets the same value wherever it occurs in this column.
    # Enumerate at most 16 completions. A failure to distinguish proves no tie.
    missing = sorted(t for t in a | b if (tag, t) not in res)
    for bits in product((1, 2), repeat=len(missing)):
        assumed = dict(zip(missing, bits))
        def value(t):
            return assumed[t] if t in assumed else res[tag, t]
        if set(map(value, a)) == set(map(value, b)):
            return False
    return True


def coverage(groups, res):
    n = Counter()
    unresolved = []
    solved = {}
    tags = [*prior.CONTEXTS, *CONTEXTS]
    for i, g in enumerate(groups):
        for (j, a), (k, b) in combinations(enumerate(g), 2):
            kind = "nested" if a < b else "intersecting" if a & b else "disjoint"
            p = f"{i}.{j}.{k}"
            for tag in tags:
                if distinguishes(a, b, tag, res):
                    solved[p] = tag
                    n[kind] += 1
                    break
            else:
                unresolved.append(p)
    assert len(solved)+len(unresolved) == 648
    return dict(checked_by_kind=n, total=len(solved), unresolved=unresolved, witnesses=solved)


def combine(groups, stats, res):
    archive = json.loads((prior.HERE / "squares.json").read_text())
    old = set(archive["unresolved"])
    assert len(old) == 79
    known = {}
    for key, t, tree in json.loads((prior.HERE / "square-trees.json").read_text()):
        known[key, tuple(map(tuple, t))] = 2 if tree is None else 1
    pairs = prior.comparisons(groups)
    assert len(pairs) == 288
    extra, remaining = {}, []
    summary = {}
    for p, (a, b) in sorted(pairs.items()):
        index = ".".join(map(str, p))
        shape = f"{len(a)}<{len(b)}"
        row = summary.setdefault(shape, Counter())
        row["total"] += 1
        if index not in old:
            assert any(prior.separates(a, b, tag, known) for tag in prior.CONTEXTS)
            row["previous"] += 1
            continue
        for tag in CONTEXTS:
            if prior.separates(a, b, tag, res):
                extra[index] = tag
                row["extra"] += 1
                break
        else:
            remaining.append(index)
            row["remaining"] += 1
    assert len(remaining)+len(extra) == len(old)
    scores = coverage(groups, known | res)
    assert scores["checked_by_kind"]["nested"] == len(pairs)-len(remaining)
    assert scores["total"] == 628 and len(remaining) == 14
    assert len({key.split(".")[0] for key in scores["unresolved"]}) == 6
    return dict(by_shape=summary, previous=len(pairs)-len(old), extra=len(extra),
                new_witnesses=extra, extra_by_context=Counter(extra.values()),
                remaining=remaining, all_faces=scores, checks=stats)


if __name__ == "__main__":
    groups = prior.squares()
    print(json.dumps(combine(groups, *verify(groups)), sort_keys=True, indent=2))
