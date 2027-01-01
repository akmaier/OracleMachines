"""Verify the L01-03 minima and two width-three separations for completed models."""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path
from experiments import claude_l01_03_prefix as sample

audit = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")
here = Path(__file__).parent
work = Counter()


def check(rows, strict, tree):
    units = {c[0] for c in rows if len(c) == 1}
    assert sorted(map(abs, units)) == sorted(audit.mid.morning.support(rows))
    assert all(units.intersection(row) for row in rows)
    if tree is None:
        lower = audit.mid.morning.signature_check(rows, strict)
        assert lower["root_states"] == 0
        work["excluded"] += 1
        work["subsets"] += lower["subsets"]
        return 2  # matching upper bound by joining all model units first
    work["trees"] += 1
    work["partial_inputs"] += audit.mid.one(rows, tree)
    if strict:
        assert audit.morning.dawn.strict_ok(rows, tree) == set()
    return 1


def prefix():
    saved = json.loads((sample.OUT / "prefix.json").read_text())
    trees = json.loads((here / "prefix-trees.json").read_text())
    out = {}
    for k in (2, 3):
        data = saved[f"k{k}"]["score_vectors"]
        assert set(data) == set(map("".join, product("+-", repeat=k)))
        for vis in ("local", "strict"):
            scores = {}
            for code, tests in data.items():
                bits = tuple(1 if i == "+" else -1 for i in code)
                for name, G in sample.CONTEXTS.items():
                    orig = sample.completion(k, bits, G)
                    # Compact the fresh labels for the single-digit mask verifier.
                    def rename(x):
                        return (abs(x)-19+k+1)*(1 if x > 0 else -1) if abs(x) >= 20 else x
                    rows = sorted(tuple(map(rename, c)) for c in orig)
                    tree = trees.pop(f"{code}|{name}|{vis}", None)
                    score = check(rows, vis == "strict", tree)
                    assert score == tests[name+"|"+vis]
                    scores[code, name] = score
            fibres = []
            for pins in product("+-*", repeat=k):
                models = [c for c in data if all(x in ("*", y) for x, y in zip(pins, c))]
                fibres.append([sorted({scores[c, name] for c in models}) for name in sample.CONTEXTS])
            out[f"{k}_{vis}"] = sum(x == y for x, y in combinations(fibres, 2))
    assert not trees and list(out.values()) == [9, 13, 351, 351]
    return out


def boundary():
    trees = [
        [[[3, [2, [6, [1, [5, [7, [4, 8, "3"], "1234"], "1235"], "12345"],
                   "12356"], "123456"], "123456"], 9, "123456"], 10, ""],
        [1, [6, [5, [9, [[3, [4, 8, "3"], "3"], [7, [2, 10, "1256"], "1256"],
                          "12356"], "156"], "16"], "1"], ""]
    ]
    out = []
    for strict, row in enumerate(((1, 5, 6), (1, -5, -6))):
        for t, y in [(-2, 4), (2, -4)]:
            rows = [(1,), (t,), (3,), (y,), (5,), (6,), (1, 2), (3, 4), (2, 3), row]
            score = check(rows, bool(strict), trees[strict] if t > 0 else None)
            out.append(dict(strict=bool(strict), records=rows, score=score))
    assert [r["score"] for r in out] == [2, 1, 2, 1]
    return out


if __name__ == "__main__":
    print(json.dumps(dict(unresolved=prefix(), width_three=boundary(), totals=work), indent=2))
