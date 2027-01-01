"""Audit K01-01 on a compressed domain of unit sets. The sign of x is fixed."""
from functools import lru_cache
from importlib import import_module
from itertools import permutations
import json

from experiments import claude_k01_01_nine as k

dawn = import_module("experiments.results.cnf-opus-jan01-dawn-review.exchange")


@lru_cache(None)
def relation(n, src, tgt):
    S = [i for i in range(9) if (n >> i) & 1]
    result = []
    for tail in k.TAILS.values():
        a = k.source(tail)
        b = list(tgt)+a[6:]
        assert a[:6] == list(src)
        ok = k.dawn_test(a, b, S)
        result.append(ok)
        if ok:
            # After the units, every touched row is satisfied. Verify the
            # untouched signed rows coincide, with the same free dimensions.
            forms = []
            for side in (a, b):
                rows = [side[i] for i in S]
                units = {c[0] for c in rows if len(c) == 1}
                untouched = tuple(c for c in rows if len(c)>1 and units.isdisjoint(c))
                assert all(-l not in units for c in untouched for l in c)
                forms.append((untouched, len(k.supp(rows)), len(units)))
            assert forms[0] == forms[1]
    assert len(set(result)) == 1
    return result[0]


def run():
    src = k.source(())
    moves = k.moves(src)
    masks = []
    for target in moves:
        valid = 0
        for n in range(1,512):
            # Order within the selected and unselected unit sets has no effect.
            units = iter(sorted(target[i] for i in range(6) if (n >> i) & 1))
            rest = iter(sorted(target[i] for i in range(6) if not ((n >> i) & 1)))
            canon = tuple(next(units) if (n >> i)&1 else next(rest) for i in range(6))
            valid |= int(relation(n,tuple(src[:6]),canon)) << n
        masks.append(valid)
    checks = sum(x.bit_count() for x in masks)
    distinct = set(masks)
    maximal = sum(not any(a!=b and a|b==b for b in distinct) for a in distinct)
    assert (checks, len(distinct), maximal) == (483552,2160,2058)
    direct = dawn.describe(dawn.direct())
    assert direct["failures"] == 0 and direct["trees"] == 2027025
    # In each marked pair the unit must be positive, incident, and still
    # used in another row. Thus a pendant cannot take a spoke's place.
    passing = 0
    for target in moves:
        for i,j,l in permutations(target[6:]):
            if all(u[0] in c and u[0] in k.SP for u,c in zip(target[:3], (i,j,l))):
                passing += 1
    assert not passing
    return dict(subset_moves_per_tail=checks, tails=list(k.TAILS), distinct=len(distinct),
                maximal=maximal, exact_pair_survivors=passing, independent_trees=direct)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
