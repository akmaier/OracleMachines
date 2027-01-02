"""Strict exclusions at the common-support threshold on completed records."""
from importlib import import_module
from itertools import product
from collections import Counter
import json
from .audit import check

clausal = import_module("experiments.results.cnf-opus-jan02-morning-review.clausal")


def run():
    check.work.clear()
    chain = [(1,)+tuple(-i for i in range(4,4+j)) for j in range(1,5)]
    other = (1,4,-5,-6,-7)
    exteriors = {
        "chain": chain,
        "true inner": [tuple(4 if x == -4 else x for x in c) for c in chain],
        "widest true": chain[:-1]+[other],
        "two widest": chain+[other],
        "swapped chain": [chain[0],(1,-4,-6),*chain[2:]],
        "crossing": [chain[0],(1,-5,-6),*chain[2:]],
    }
    scores = {}
    for name, ext in exteriors.items():
        common = set.intersection(*[{abs(i) for i in c[1:]} for c in ext if len(c)>=4])
        assert len(common)==3
        scores[name] = []
        for edge in [(2,3),(-2,3),(2,-3)]:
            rows = [(i,) for i in range(1,8)] + [(1,-2), edge] + ext
            yes = name in ("chain","swapped chain") and edge==(2,-3)
            tree = clausal.layout(rows) if yes else None
            scores[name].append(check.check(rows,True,tree))
    # Count pin patterns and common completed keys on the free tail.
    counts = {}
    for f in (1,2,3):
        originals = list(product((-1,0,1), repeat=f))
        keys = list(product((-1,1), repeat=f))
        fibres = [{k for k in keys if all(x in (0,y) for x,y in zip(o,k))}
                  for o in originals]
        assert set.union(*fibres) == set(keys)
        assert sum(map(len,fibres))==4**f
        pairs = Counter(len(a & b) for a,b in product(fibres, repeat=2))
        assert sum(pairs.values())-pairs[0]==7**f
        counts[f]=dict(originals=len(originals),keys=len(keys),
                       incidences=4**f,pair_intersections=pairs)
    return dict(strict=scores, checks=check.work, tail=counts)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
