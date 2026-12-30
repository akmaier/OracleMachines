"""Replay the numerical claims in P30-03 and P30-04 on completed records.
Run python3 -B -m experiments.results.cnf-opus-dec30-noon-review.columns
from the repository root and compare stdout to columns.json.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

from experiments import claude_p30_04_pairs as pairs
from experiments import claude_p30_03_edge as edge

mid = import_module("experiments.results.cnf-opus-dec30-midnight-review.nested")
support = mid.morning.support
HERE = Path(__file__).parent


def representative(group):
    def send(mapping):
        return tuple(sorted(tuple(sorted((mapping[abs(x)] * (1 if x > 0 else -1)
                                         for x in c), key=abs)) for c in group))
    return min(send((0, 1, 2, 3, 4, 5)), send((0, 1, 2, 3, 5, 4)))


def main():
    saved = json.loads((edge.OUT / "edge.json").read_text())
    others = json.loads((pairs.OUT / "pairs.json").read_text())
    data = json.loads((HERE / "column-trees.json").read_text())
    trees = {(sq, v, tuple(map(tuple, g))): t for sq, v, g, t in data}
    assert len(trees) == len(data) == 298
    contexts = pairs.contexts()
    singles = {tuple(x for x in xyz if x) for xyz in product((0, 1, -1), (0, 4, -4), (0, 5, -5))
               if sum(bool(x) for x in xyz) >= 2 and max(xyz) > 0}
    assert len(singles) == 16 and len(contexts) == 143
    assert {frozenset(cs) for cs in contexts.values() if len(cs) == 2} == {
        frozenset(cs) for cs in combinations(singles, 2)}
    assert {cs[0] for cs in contexts.values() if len(cs) == 1} == singles
    reps = {representative(g) for g in contexts.values()}
    assert len(reps) == 79
    inputs = lower = subsets = 0
    results = {}
    groups = mid.prior.squares()
    for sq, idx in [(2, (0, 1)), (8, (0, 1)), (5, (2, 3)), (16, (0, 1, 2, 3))]:
        group = groups[sq]
        verts = [next(iter(group[i])) for i in idx]
        assert all(len(group[i]) == 1 for i in idx)
        if sq == 16:
            assert group[5] == group[0] | group[2] and group[8] == frozenset(verts)
            record = saved
            claims = {k: v["minima"] for k, v in saved["columns"].items()}
        else:
            record = others["%d.%d.%d" % (sq, *idx)]
            claims = record["columns"]
        assert verts == [tuple(map(tuple, rows)) for rows in record["vertices"]]
        values = {}
        for g in sorted(reps):
            word = []
            for v, core in zip(idx, verts):
                rows = [(1,), (2,), (3,)] + list(core) + [(x,) for x in sorted(support(g)-{1})] + list(g)
                t = trees.pop((sq, v, g), None)
                if t is None:
                    assert mid.morning.signature_check(rows, False)["root_states"] == 0
                    lower += 1
                    subsets += (1 << len(rows))-1
                    word.append(2)
                else:
                    inputs += mid.one(rows, t)
                    word.append(1)
            assert word[-1] == word[-2]
            if sq == 16:
                assert set(word) == set(word[::2]) and word[0] == word[1]
            values[g] = word
        expanded = {key: values[representative(g)] for key, g in contexts.items()}
        assert expanded == claims
        results[sq] = dict(Counter("".join(map(str, word)) for word in expanded.values()))
    assert not trees and lower == 492
    print(json.dumps(dict(columns=len(contexts), distinct=len(set(map(frozenset, contexts.values()))),
                          fresh_orbits=len(reps), upper=len(data), lower=lower, partial_inputs=inputs,
                          lower_subsets=subsets, patterns=results), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
