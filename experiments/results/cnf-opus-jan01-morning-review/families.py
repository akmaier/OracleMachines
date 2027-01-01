"""One tree with surplus support, and pinned prefixes with exact overlaps.
Run python3 -B -m experiments.results.cnf-opus-jan01-morning-review.families.
"""
from collections import Counter
from itertools import permutations, product, combinations
import json

from experiments.claude_g27_01_types import UP


def support(rows):
    return {abs(l) for c in rows for l in c}


def profile(rows):
    # All rows seen so far are satisfied by the forced literals. The
    # table thus just tests the forced signs and returns the missing ones.
    result=[]
    for i in range(1,len(rows)+1):
        block=rows[:i]
        inside=support(block)
        val=UP(block).closure([])
        forced={i if flag else -i for i,flag in val.items()}
        if not all(set(c).intersection(forced) for c in block):
            return None
        result.append((len(inside & support(rows[i:])), len(inside),
                       len(inside)-len(forced)))
    return result


def path():
    a,b,c,d=1,2,3,4
    src = [(b,), (b,d), (-a,), (a,b), (a,c), (d,), (c,)]
    tgt = [(d,), (b,d), (-c,), (a,c), (a,b), (b,), (a,)]
    # At every proper join the source is a forced/free product.
    # An equal full table must have the same empty-input force count.
    s = profile(src)
    t = profile(tgt)
    assert all(l>=p and h<=q and u==v for (l,h,u),(p,q,v) in zip(s,t))
    assert t[3][1]-s[3][1]==1 and t[4][1]==s[4][1]
    counts=Counter()
    for perm in permutations(tgt):
        if any(len(r)!=len(z) for r,z in zip(perm,src)):
            continue
        counts['leaf_compatible']+=1
        for i,(l,h,u) in enumerate(s,1):
            block=perm[:i]
            inside=support(block)
            if len(inside)!=h or len(inside & support(perm[i:]))>l:
                break
            if len(UP(block).closure([]))!=h-u:
                break
        else:
            counts['surviving']+=1
    assert counts['leaf_compatible']==144 and counts['surviving']==0
    return dict(source=s,target=t,placements=counts['leaf_compatible'],
                surviving=counts['surviving'])


def chain(k):
    # 1 is the named, positive x. Index i in the proof is i+1 here.
    rows=[(1,*range(-2,-j,-1),j) for j in range(2,k+2)]
    domains=list(product((1,-1),repeat=k))
    pins=list(product((0,1,-1),repeat=k))
    assigned=[frozenset([1]+[i*s for i,s in enumerate(d,2)]) for d in domains]
    assert all(all(set(r)&A for r in rows) for A in assigned)
    # Test the row arity restriction with the x unit already reserved.
    compatible=[p for p in permutations(range(2,k+2))
                if all(j in r for r,j in zip(rows,p))]
    assert compatible==[tuple(range(2,k+2))]
    for j,r in enumerate(rows,2):
        for u in (j,-j):
            total=sum(u in A and any(l in A for l in r)
                      for A in product(*[(i,-i) for i in range(1,j+1)]))
            assert total==2**(j-1)-(u<0)
    fibres=[frozenset(i for i,A in enumerate(assigned)
                      if all(not s or s*j in A for j,s in enumerate(p,2))) for p in pins]
    assert len(set(fibres))==3**k
    assert set.union(*(set(f) for f in fibres))==set(range(2**k))
    assert sum(map(len,fibres))==4**k
    overlap=sum(not u.isdisjoint(v) for u,v in product(fibres,repeat=2))
    assert overlap==7**k
    for i,j in combinations(range(len(domains)),2):
        d=sum(a!=b for a,b in zip(domains[i],domains[j]))
        assert sum(i in f and j in f for f in fibres)==2**(k-d)
    return dict(variables=k+1,models=len(domains),families=len(fibres),
                incidences=sum(map(len,fibres)),ordered_intersecting=overlap)


if __name__=='__main__':
    print(json.dumps(dict(path=path(),chain=[chain(k) for k in range(7)]),
                     sort_keys=True,indent=2))
