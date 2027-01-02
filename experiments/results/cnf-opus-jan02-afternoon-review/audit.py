"""Independent verification of Opus S02-01 and T02-01 on completed records."""
from collections import Counter
from importlib import import_module
from itertools import combinations, product, permutations
from pathlib import Path
import json

check = import_module("experiments.results.cnf-opus-jan01-noon-review.prefix")
criterion = import_module("experiments.results.cnf-opus-jan02-morning-review.clausal").criterion
here = Path(__file__).parent


def cores(m):
    pool = [tuple(x for x in t if x) for t in product(*[(0,i,-i) for i in range(1,4)])
            if sum(bool(x) for x in t) in ((2,3) if m==2 else (2,)) and max(t)>0]
    for k in (m-1,m):
        for cs in combinations(pool,k):
            if (any({2,3} <= set(map(abs,c)) for c in cs)
                    and any([x for x in c if x>0]==[1] for c in cs)):
                yield tuple(sorted(cs))


def orbit(ext,m):
    return min(tuple(sorted(tuple(sorted((1,*(p[abs(x)-4]*(1 if x>0 else -1)
                   for x in row[1:])),key=abs)) for row in ext))
               for p in permutations(range(4,4+m)))


def exteriors(m):
    if m==3:
        for i in (4,6):
            yield orbit([(1,-i),(1,-4,-5),(1,-4,-5,-6)],m)
    else:
        for n in (1,2):
            for bs in combinations([(1,i) for i in (-4,4,-5,5)],n):
                for a,b in product((4,-4),(5,-5)):
                    yield orbit([*bs,(1,a,b)],m)


def run(make=False):
    check.work.clear()
    saved = here/"trees.json"
    trees = {} if make else json.loads(saved.read_text())
    out = {}
    for m, tag in [(2,"s02-01-threshold/threshold"),(3,"t02-01-support/support")]:
        rows0 = [(i,) for i in range(1,m+4)]
        table = json.loads((here.parent/(tag+".json")).read_text())["table"]
        observed, stats = set(), Counter()
        nested = orbit([(1,*range(-4,-4-i,-1)) for i in range(1,m+1)],m)
        expected = {(c,e) for c in cores(m) for e in set(exteriors(m))
                    if m==2 or e==nested or criterion(rows0[:3]+list(c))=="one"}
        for n,item in enumerate(table):
            c = tuple(sorted(map(tuple,item["core"])))
            e = list(map(tuple,item["exterior"]))
            observed.add((c,orbit(e,m)))
            rows = sorted(rows0+list(c)+e)
            key = f"{m}/{n}"
            if make and item["strict"]==1:
                trees[key] = check.audit.morning.strict_tree(rows)
            score = check.check(rows,True,trees.get(key))
            assert score==item["strict"],key
            pred = 1 if criterion(rows)=="one" else 2
            assert pred==item["predicted"] and pred>=score
            assert (criterion(rows0[:3]+list(c))=="one")==item["core_clausal"]
            stats[f"predicted {pred}, actual {score}"] += 1
            if score < pred:
                assert (1,-2,-3) in c
        assert observed==expected and len(observed)==len(table)
        out[tag]=stats
    assert len(trees)==check.work["trees"]
    if make:
        saved.write_text(json.dumps(trees,sort_keys=True, separators=(",",":"))+"\n")
    return dict(cases=out, checks=check.work)


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=2))
