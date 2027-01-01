"""Audit N01-02 by explicit upper trees and necessary signatures on all splits."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import json

from experiments import claude_n01_02_dense as dense

v = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")
here = Path(__file__).parent
trees = json.loads((here / "certificates.json").read_text())
saved = json.loads((dense.OUT / "dense.json").read_text())
stats = Counter()


def check(rows, label, strict):
    key = label + ("|strict" if strict else "|local")
    units = {c[0] for c in rows if len(c) == 1}
    assert sorted(map(abs, units)) == sorted(v.mid.morning.support(rows))
    assert all(units.intersection(c) for c in rows)
    if len(rows) == 1:
        stats["single"] += 1
        return 1
    if key in trees:
        tree = trees.pop(key)
        stats["trees"] += 1
        stats["partial_inputs"] += v.mid.one(rows, tree)
        if strict:
            assert v.morning.dawn.strict_ok(rows, tree) == set()
        return 1
    lower = v.mid.morning.signature_check(rows, strict)
    assert lower["root_states"] == 0, (key, lower)
    stats["exclusions"] += 1
    stats["subsets"] += lower["subsets"]
    return 2  # matching upper from the unit-first construction


def run():
    report = {}
    for name, core in dense.CORES.items():
        out = {}
        ext = {"none": [], "padded": dense.nested(2)+[(12,)]}
        for k in (1, 2, 3):
            ext[f"nested_k{k}"] = dense.nested(k)
            ext[f"disjoint_k{k}"] = dense.disjoint(k)
        for key, extra in ext.items():
            rows = tuple(sorted(tuple(x-6 if x >= 10 else x for x in c)
                                for c in set(core+extra)))
            if len(rows) > 11:
                continue
            values = [check(rows, name+"|"+key, strict) for strict in (False, True)]
            out[key] = values
            if key != "padded":
                assert dict(records=len(rows), local=values[0], strict=values[1]) == saved["minima"][name][key]
        assert set(out)-{"padded"} == set(saved["minima"][name])
        assert out["padded"] == out["disjoint_k2"]
        report[name] = out
    assert not trees
    assert report["T1"]["nested_k2"] == [1, 1] and report["T2"]["nested_k2"] == [2, 2]
    return dict(decisions=report, checks=stats)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
