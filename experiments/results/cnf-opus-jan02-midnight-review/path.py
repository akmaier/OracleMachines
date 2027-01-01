"""Audit N01-03 and check four additional attachments on the four-position path."""
from importlib import import_module
from itertools import product, combinations
import json
from pathlib import Path

check = import_module("experiments.results.cnf-opus-jan01-noon-review.prefix")
here = Path(__file__).parent
base = {
    "none": [],
    "(x v z)": [(1, 5)],
    "(x v z v w)": [(1, 5, 6)],
    "(x v -z v -w)": [(1, -5, -6)],
    "nested {2,3}": [(1, 5), (1, 5, 6)],
    "nested {3,4}": [(1, 5, 6), (1, 5, 6, 7)],
    "disjoint {2,3}": [(1, 5), (1, 6, 7)],
}
more = {
    "read-c": [(-1, 5), (1, 5, 6)],
    "local": [(-1, 5, 6)],
    "min": [(5, 6), (1, -5, -6)],
    "max": [(1, -5), (1, -5, -6)],
}
models = list(product((1, -1), repeat=2))
fibres = {pins: [m for m in models if all(p in (0, v) for p, v in zip(pins, m))]
          for pins in product((1, -1, 0), repeat=2)}


def key(m, name):
    return ("+" if m[0] == 1 else "-")+"a"+("+" if m[1] == 1 else "-")+"c|"+name


def verify():
    trees = json.loads((here / "trees.json").read_text())
    out = {}
    check.work.clear()
    for name, ext in (base | more).items():
        fresh = {(abs(l),) for c in ext for l in c if abs(l) > 4}
        for a, c in models:
            rows = sorted([(1,), (2*a,), (3,), (4*c,), (1, 2), (2, 3), (3, 4)]
                          + list(fresh) + ext)
            k = key((a, c), name)
            out[k] = [check.check(rows, i == 1, trees.pop(k+"|"+v, None))
                      for i, v in enumerate(("local", "strict"))]
    assert not trees
    return out


def compare(scores, suite, i):
    def observation(pins):
        return [sorted({scores[key(m, name)][i] for m in fibres[pins]}) for name in suite]
    obs = {p: observation(p) for p in fibres}
    unresolved = [[list(p), list(q)] for p, q in combinations(obs, 2) if obs[p] == obs[q]]
    def separated(op):
        return sum(list(map(op, x)) != list(map(op, y)) for x, y in combinations(obs.values(), 2))
    return dict(pairs=36, least=separated(min), greatest=separated(max),
                unresolved=len(unresolved), first=unresolved[:4])


def run():
    scores = verify()
    saved = json.loads((here.parent / "n01-03-patterns/patterns.json").read_text())
    assert {key(m, n): scores[key(m, n)] for n in base for m in models} == saved["scores"]
    suites = {"dense": list(base)[-3:], "all": list(base), "extended": list(base | more),
              "two": ["(x v -z v -w)", "read-c"]}
    pairs = {k+"_"+v: compare(scores, names, i)
             for k, names in suites.items() for i, v in enumerate(("local", "strict"))}
    assert {k: pairs[k] for k in saved["pin_pairs"]} == saved["pin_pairs"]
    for m in models:
        for i, n in enumerate(suites["two"]):
            assert scores[key(m, n)][1] == 1 + int(m[i] == (-1 if i == 0 else 1))
    assert pairs["two_strict"]["unresolved"] == 0
    assert sum(map(len, fibres.values())) == 16
    assert sum(bool(set(a) & set(b)) for a in fibres.values() for b in fibres.values()) == 49
    return dict(scores=scores, comparisons=pairs, checks=check.work)


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
