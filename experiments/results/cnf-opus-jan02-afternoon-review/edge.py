"""New equality cases and a check of the counting argument on small walks."""
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import product
import json
from .audit import check, cores, criterion

clausal = import_module("experiments.results.cnf-opus-jan02-morning-review.clausal")


def threshold():
    check.work.clear()
    totals = Counter()
    units = [(i,) for i in range(1,7)]
    sample = []
    for core in cores(3):
        if criterion(core)!="one":
            sample.append(("new crossing",core,[(1,-4),(1,-5,-6),(1,-4,-5,-6)]))
    # Every sign choice on one nested support chain. The all-false case
    # already appears in the independent replay. Test extra rows separately.
    core = ((1,-2),(2,-3))
    for signs in product((-1,1), repeat=6):
        if max(signs)<0:
            continue
        a,b,c,d,e,f = signs
        sample.append(("signed",core,[(1,4*a),(1,4*b,5*c),(1,4*d,5*e,6*f)]))
    base = [(1,-4),(1,-4,-5),(1,-4,-5,-6)]
    for extra in [(1,5),(1,4,-5),(1,-4,5),(1,4,-5,-6),(1,-4,-5,6)]:
        sample.append(("additional row",core,base+[extra]))
    for tag,c,ext in sample:
        rows = units+list(c)+ext
        assert len(set(rows))==len(rows)
        supports = [{abs(x) for x in row[1:]} for row in ext]
        sizes = [len(set.intersection(*(s for s in supports if len(s)>=k))) for k in (2,3)]
        assert sizes==[2,3]
        assert clausal.criterion(rows)!="one"
        assert check.check(rows,True,None)==2
        totals[tag]+=1
    return dict(cases=totals,checks=check.work)


def walks():
    # Count distinct-arity paths above T ending at u=0 in one final step.
    # Shift T to 0. Include one exceptional -2 step anywhere. Ignore all
    # other table constraints. Forbid positive arity gain on this step.
    report = []
    for h in range(1,9):
        @lru_cache(None)
        def walk(a,u,used,bonus):
            if u==0:
                return 1
            if u>h-used.bit_count()+1+bonus:
                return 0
            ways = 0
            for d in range(-1-bonus,h+2-u):
                if u+d<0:
                    continue
                if u+d==0:
                    ways+=1
                    continue
                for b in range(1,min(h,a+max(0,d+1))+1):
                    bit = 1 << (b-1)
                    if used&bit:
                        continue
                    ways+=walk(b,u+d,used|bit,bonus-int(d==-2))
            return ways
        for bonus in (0,1):
            counts = [[walk(a,u,1<<(a-1),bonus) for u in range(1,h+3)]
                      for a in range(1,h+1)]
            maximum = [max(i+1 for i,t in enumerate(row) if t) for row in counts]
            assert maximum==list(range(1+bonus,h+1+bonus))
            report.append(dict(height=h,exception=bonus,maximum=maximum,
                               paths=sum(map(sum,counts))))
    return report


if __name__=="__main__":
    print(json.dumps(dict(threshold=threshold(),walks=walks()),indent=2,sort_keys=True))
