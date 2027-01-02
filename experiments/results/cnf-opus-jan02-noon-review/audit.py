"""Recheck Opus R02-01 via separate certificates, including strict exclusions."""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path

here = Path(__file__).parent
dawn = import_module("experiments.results.cnf-opus-jan02-dawn-review.audit")
check = dawn.audit
core = {"P": (1, 2), "I": (1, -2), "N": (-1, 2)}


def canon(rows):
    return tuple(sorted(tuple(sorted(c, key=abs)) for c in rows))


def orbit(rows):
    return min(canon(rows), canon([(1,)+tuple((7-abs(x))*(1 if x>0 else -1)
                                         for x in c[1:]) for c in rows]))


def expected_two():
    bs = [(1,i) for i in (3,4,-3,-4)]
    ts = [(1,i,j) for i,j in product((3,-3), (4,-4))]
    choices = lambda a: [s for k in range(1,4) for s in combinations(a,k)]
    return {orbit(b+t) for b,t in product(choices(bs), choices(ts))}


def expected_three():
    # Keep multiplicities. A second widest row can be reached from two bases.
    pool = [(1,)+tuple(i*s for i,s in enumerate(signs,3) if s)
            for signs in product((0,-1,1), repeat=3) if any(signs)]
    out = Counter()
    for last, bins in product((5,-5), dawn.subsets([(1,5),(1,-5)])):
        top, mid = (1,-3,-4,last), (1,-4,last)
        base = [top, mid, *bins]
        out["base",canon(base)] += 1
        for c in pool:
            if len(c) == 4 and c != top:
                out["extra widest",canon(base+[c])] += 1
            if len(c) == 3 and c != mid:
                out["other width three",canon([top,c,*bins])] += 1
            if len(c) == 2 and abs(c[1]) != 5:
                out["extra binary",canon(base+[c])] += 1
    return out


def verify():
    trees = json.loads((here/"trees.json").read_text())
    check.work.clear()
    totals = {}
    for m, tag in [(2,"reduction"), (3,"three")]:
        data = json.loads((here.parent/("r02-01-"+tag)/(tag+".json")).read_text())
        stats, observed = Counter(), Counter()
        for i,e in enumerate(data["table"]):
            k = e["core"]
            ext = list(map(tuple,e["exterior"]))
            assert len(ext) == len(set(ext))
            key = orbit(ext) if m == 2 else (e["kind"],canon(ext))
            observed[k,key] += 1
            cs = [core[c] for c in k]
            rows = [(j,) for j in range(1,3+m)] + cs + ext
            t = trees.pop(tag+str(i),None)
            if t is None:
                local = strict = check.check(rows, False, None)
            else:
                strict_ok = check.audit.morning.dawn.strict_ok(rows,t) == set()
                local = check.check(rows, strict_ok, t)
                strict = local if strict_ok else check.check(rows, True, None)
                assert e["tree_checked"]
            assert [local,strict] == [e["local"],e["strict"]] == e["predicted"] == dawn.predict(cs,ext)
            if m == 2:
                triples = [c for c in ext if len(c)==3]
                end = len(triples)==1 and any(-i in triples[0] and
                    all(abs(c[1])!=i for c in ext if len(c)==2) for i in (3,4))
                assert end == e["end"]
                stats["ends"] += end
                stats["multiple_widest"] += len(triples)>1
            stats["local_one"] += local==1
            stats["strict_one"] += strict==1
            stats["rows"] += 1
        expected = Counter(expected_two()) if m == 2 else expected_three()
        assert observed == Counter({("".join(sorted(s)),key):n
                                   for s in dawn.subsets(list(core)) for key,n in expected.items()})
        totals[tag] = dict(stats, distinct=len({(k,key if m==2 else key[1]) for k,key in observed}))
    assert not trees
    return dict(submission=totals, certificates=check.work)


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2, sort_keys=True))
