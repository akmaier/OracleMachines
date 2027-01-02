"""Check P01-02, including the particular splices and independent local scores."""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

from experiments import claude_p01_02_negative as sample

check = import_module("experiments.results.cnf-opus-jan01-noon-review.prefix")
here = Path(__file__).parent


def local_end(rows, n, m, r):
    """x = 1, n core positions, m exterior positions. The outer m-r units
    falsify their chain literals. Change the exposure to save r arities.
    """
    assert 1 <= r < n-1 and m >= 2*r and max(map(len, rows)) <= m+1
    units = {abs(c[0]): i for i, c in enumerate(rows, 1) if len(c) == 1}
    full = set(units)
    assert full == set(range(1, n+m+1)) and (1,) in rows

    def join(t, leaf, keep):
        return [t, leaf, sorted(keep) if keep else ""]

    def chain(i):
        return rows.index((1,) + tuple(range(n+1, n+i+1))) + 1

    t = chain(m)
    for i in range(m, r, -1):
        assert (-n-i,) in rows
        keep = {1} | set(range(n+1, n+i))
        t = join(t, units[n+i], keep)
        if i > r+1:
            t = join(t, chain(i-1), keep)
    for j in range(1, n):
        # Expose W+1 through W+n-1-r. Only already forced outer positions are omitted.
        keep = set(range(1, j+2)) | set(range(n+1, n+m+1-min(j-1, r)))
        t = join(t, units[1+j], keep)
    t = join(t, units[1], set(range(1, n+m+2-r)))
    consumed = {chain(i) for i in range(r+1, m+1)}
    for i, row in enumerate(rows, 1):
        if i not in consumed and len(row) > 1:
            assert max(map(abs, row)) <= n+r
            assert 1 in row or set(row).intersection(rows[units[j]-1][0] for j in range(1, n+1))
            t = join(t, i, set(range(1, n+m+2-r)))
    for i in range(1, r):
        t = join(t, units[n+i], set(range(1, n+m+2-r+i)))
    return join(t, units[n+r], set())


def splices(core, saved, stats):
    """Rebuild only the submitted core witness. Classify exposed tables by
    their number of conflicting totals, sufficient for a clause after units.
    """
    tree = sample.witness(core)
    assert tree is not None

    def inspect(node):
        if len(node) == 2:
            block, mask = [node[0]], node[1]
        else:
            block = inspect(node[0]) + inspect(node[1])
            mask = node[2]
        if len(mask) >= 2:
            hidden = {c[0] for c in block if len(c) == 1 and abs(c[0]) not in mask}
            active = {frozenset(l for l in c if -l not in hidden)
                      for c in block if hidden.isdisjoint(c)}
            if len(active) != 1 or set(map(abs, next(iter(active)))) != set(mask):
                bad.add(len(mask))
        return block

    bad = set()
    assert sorted(inspect(tree)) == core
    for m in range(1, 4):
        rows, e = saved[(-1,)*m]
        hypothesis = not any(w <= m+1 for w in bad)
        local, strict = sample.check_tree(rows, sample.splice(tree, m))
        assert e["hypothesis"] == hypothesis == local
        assert e["spliced"] == [local, strict]
        stats["hypothesis"] += hypothesis
        stats["strict"] += strict
        stats["splices"] += 1


def audit():
    data = json.loads((sample.OUT/"negative.json").read_text())
    trees = json.loads((here/"trees.json").read_text())
    units = [(1,), (2,), (3,)]
    choices = [tuple(x*s for x,s in zip(sub, signs)) for k in (2, 3)
               for sub in combinations(range(1, 4), k)
               for signs in product((1, -1), repeat=k) if 1 in signs]
    cores = [c for k in range(3) for c in combinations(choices, k)]
    assert len(cores) == 137 and len(data["table"]) == 9*len(cores)
    check.work.clear()
    stats = Counter()
    groups = Counter()
    for j, core in enumerate(cores):
        base = sorted(units + list(core))
        b = check.check(base, False, trees.pop("c"+str(j), None))
        stats["base_one"] += b == 1
        saved = {}
        for i in range(9*j, 9*j+9):
            e = data["table"][i]
            signs = tuple(e["signs"])
            m = len(signs)
            assert tuple(map(tuple, e["core"])) == core and e["core_local"] == b
            assert 1 <= m <= 3 and set(signs) <= {-1, 1} and signs.count(1) <= 1
            assert signs not in saved
            rows = sorted(base + [(v*s,) for v, s in enumerate(signs, 4)] +
                          [(1,)+tuple(range(4, i+4)) for i in range(1, m+1)])
            saved[signs] = rows, e
            if m >= 2 and 1 not in signs[1:]:
                t = local_end(rows, 3, m, 1)
                stats["general_construction"] += 1
            else:
                t = trees.pop(str(i), None)
            v = check.check(rows, False, t)
            assert e["local"] == v
            if 1 not in signs:
                groups[f"negative_m{m}_from{b}_to{v}"] += 1
            else:
                groups[f"m{m}_z{signs.index(1)+1}_score{v}"] += 1
            stats["decisions"] += 1
        if b == 1:
            splices(base, saved, stats)
    assert stats == dict(splices=156, hypothesis=102, strict=30, base_one=52,
                         general_construction=548, decisions=1233) and not trees
    return dict(recheck=stats, scores=groups, certificates=dict(check.work))


def additional():
    check.work.clear()
    for n, m, r in [(4, 4, 2), (5, 6, 3)]:
        for i, signs in enumerate(product((1, -1), repeat=r)):
            if r == 3 and i not in (0, 7):
                continue
            core = [(j,) for j in range(1, n+1)] + [(1, -2), (2, 3), (-3, 4)]
            units = [(v*s,) for v, s in enumerate(signs+(-1,)*(m-r), n+1)]
            start = [(1, n+1), (1, -n-1), (1, n+2, -n-1)]
            rows = core + units + start + [(1,) + tuple(range(n+1, n+k+1))
                                           for k in range(r+1, m+1)]
            check.check(rows, False, local_end(rows, n, m, r))
    return dict(check.work)


if __name__ == "__main__":
    print(json.dumps(dict(submission=audit(), larger=additional()), sort_keys=True, indent=2))
