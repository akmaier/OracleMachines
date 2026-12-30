"""Late P30-07 submission. Replay the two small examples, independently
of the submitted table search. The 269 exploratory originals are excluded.
Run python3 -B -m experiments.results.cnf-opus-dec30-morning-review.weak
from the repository root.
"""
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

from experiments import claude_p30_07_gray as op

mid = import_module("experiments.results.cnf-opus-dec30-midnight-review.nested")
records = json.loads((Path(__file__).parent / "weak-trees.json").read_text())
saved = json.loads((op.OUT / "gray.json").read_text())
cells = {(name, key, j): (inputs, tree) for name, key, j, inputs, tree in records}
assert len(cells) == len(records) == 20
inputs = lower = 0
for name in ("W1", "W2"):
    source = saved[name]
    clauses = list(map(tuple, source["nonunits"]))
    assert all(1 in c for c in clauses)
    ts = {}
    for a, b in product((0, 1), repeat=2):
        key = f"{a}{b}"
        q = ts[key] = source["thresholds"][key]
        assert q == op.EXPECT[name][a, b]
        # Send each mark to all-positive units. The private renaming
        # leaves x and the context fixed.
        signs = [0, 1, 2*a-1, 2*b-1, 1, 1]
        core = [(1,), (4,), (5,), (2,), (3,)] + [
            tuple(x*signs[abs(x)] for x in c) for c in clauses]
        if q:
            # One at any earlier count would persist at q-1.
            rows = core + [(6+j,) for j in range(q-1)]
            assert mid.morning.signature_check(rows, False)["root_states"] == 0
            lower += 1
        tests = [[(6+j,) for j in range(q)]]
        if name == "W1":
            for context in saved["W1_contexts"]:
                assert context["minima"][key] == 1
                tests.append([(6,), (7,)] + list(map(tuple, context["context"])))
        for j, ctx in enumerate(tests):
            count, tree = cells.pop((name, key, j))
            assert mid.one(core + ctx, tree) == count
            inputs += count
    edges = [(v, w) for v, w in combinations(ts, 2)
             if sum(x != y for x, y in zip(v, w)) == 1
             and {ts[v], ts[w]} == {min(ts.values()), max(ts.values())}]
    assert len(edges) == 2 and len(set(ts.values())) == 2
    assert edges == [tuple("".join(map(str, v)) for v in edge)
                     for edge in source["colliding_edges"]]
    print(name, ts, edges)
assert not cells and lower == 7
print(len(records), "trees,", inputs, "partial inputs,", lower, "lower checks")
