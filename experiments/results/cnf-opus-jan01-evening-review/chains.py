"""Completed nested chains. Direct partial tables on upper layouts and
necessary signatures across all binary singleton layouts for lower bounds."""
from collections import Counter
from importlib import import_module
from itertools import product
import json

from experiments.claude_k28_01_single import tab

checker = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")
stats = Counter()


def series(signs, start=2):
    vs = tuple(range(start, start+len(signs)))
    return [(1,)+vs[:i+1] for i in range(len(vs))], [(v*t,) for v,t in zip(vs, signs)]


def branch(signs, start, incoming, binary):
    rows, units = series(signs, start)
    t = rows[-1]
    for i in range(len(signs)-1, -1, -1):
        keep = rows[i][:-1]
        if binary:
            assert signs[i] == -1
            t = (keep, [t, units[i]])
            if i:
                t = (keep, [t, rows[i-1]])
        else:
            t = (keep, [t, units[i], rows[i-1] if i else incoming])
    return t


def check(sequences, binary):
    records, tree, start = {(1,)}, (1,), 2
    for signs in sequences:
        rows, units = series(signs, start)
        records.update(rows+units)
        tree = branch(signs, start, tree, binary)
        start += len(signs)
    if binary:
        assert len(sequences) == 1
        tree = ((), [tree, (1,)])
    expected = {}

    def visit(t):
        if isinstance(t[-1], int):
            xs, block = tuple(map(abs, t)), {t}
        else:
            xs, children = t
            assert len(children) == (2 if binary else 3)
            block, available = set(), set()
            for child in children:
                rows, exposed = visit(child)
                assert rows.isdisjoint(block)
                block.update(rows)
                available.update(exposed)
            assert set(xs) <= available
        outside = {abs(l) for c in records-block for l in c}
        support = {abs(l) for c in block for l in c}
        assert support & outside <= set(xs) <= support
        # Every nonsingleton-arity table in this example is exactly one
        # positive clause, including its response to all partial inputs.
        actual = tab(block, xs)
        if len(xs) >= 2:
            if xs not in expected:
                expected[xs] = tab([xs], xs)
            assert actual == expected[xs]
        elif not xs:
            assert actual == tab([], [])
        else:
            assert actual in (tab([xs], xs), tab([(-xs[0],)], xs))
        stats["table_inputs"] += len(actual)
        return block, xs

    assert visit(tree)[0] == records
    stats["binary_trees" if binary else "ternary_trees"] += 1


def main():
    overlap = {}
    for k in range(1, 6):
        keys = set(product((-1, 1), repeat=k))
        for signs in sorted(keys):
            check([signs], False)
            if 1 in signs:
                rows, units = series(signs)
                audit = checker.mid.morning.signature_check(rows+units+[(1,)], False)
                assert audit["root_states"] == 0
                stats["binary_exclusions"] += 1
                stats["subsets"] += audit["subsets"]
            else:
                check([signs], True)
        fibres = [{a for a in keys if all(x in (0,y) for x,y in zip(p,a))}
                  for p in product((-1, 0, 1), repeat=k)]
        counts = Counter(tuple(sorted({1+int(1 in a) for a in f})) for f in fibres)
        assert counts == {(1,):1, (2,):3**k-2**k, (1,2):2**k-1}
        assert len(set(map(frozenset, fibres))) == 3**k
        assert set.union(*fibres) == keys
        assert sum(len(f) for f in fibres) == 4**k
        assert sum(bool(f & g) for f in fibres for g in fibres) == 7**k
        overlap[k] = {"one": counts[1,], "two": counts[2,], "both": counts[1,2]}
    for signs in product((-1, 1), repeat=5):
        check([signs[:2], signs[2:]], False)
    print(json.dumps(dict(stats=stats, original_spectra=overlap), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
