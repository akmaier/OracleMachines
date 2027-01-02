"""Small completed records only. Obtain candidate layouts for independent replay.

States retain an exposure mask and the number of successful total inputs and
empty-input forces for every arity used. These are necessary invariants only.
We never accept a positive result without rechecking all partial inputs.
"""
from functools import lru_cache
from importlib import import_module
from itertools import combinations, product
from experiments.claude_g27_01_types import UP

check = import_module("experiments.results.cnf-opus-jan01-noon-review.prefix")
path = import_module("experiments.results.cnf-opus-jan02-midnight-review.path")


def classes(n=2, sizes=(1,2)):
    perm = {5:6,6:5,-5:-6,-6:-5}
    pool = sorted(tuple(x for x in t if x) for t in
                  product(*[(0,i,-i) for i in [1,*range(5,5+n)]])
                  if max(t)>0 and sum(bool(x) for x in t)>=2)
    for k in sizes:
        for cs in combinations(pool,k):
            if n==2:
                other = tuple(sorted(tuple(sorted((perm.get(x,x) for x in c),key=abs)) for c in cs))
                if other<cs:
                    continue
            yield cs


def record(ext, a, c):
    fresh = {(abs(l),) for row in ext for l in row if abs(l)>4}
    return sorted([(1,), (2*a,), (3,), (4*c,), (1,2), (2,3), (3,4), *fresh, *ext])


@lru_cache(None)
def bits(row,n):
    return sum(1<<j for j in range(1<<n)
               if any(bool(j & (1<<(abs(x)-1)))==(x>0) for x in row))


def crossed(rows):
    # Disjoint path ends and two extra unit positions.
    units = {abs(c[0]):i for i,c in enumerate(rows,1) if len(c)==1}

    def branch(c,order):
        t = rows.index(c)+1
        mask = set(c)
        for i in order:
            mask.add(i)
            t = [t,units[i],sorted(mask)]
        return t

    t = [branch((1,2),(3,4,5)),branch((3,4),(1,2,6)),[1,2,3,4,5,6]]
    for i,c in enumerate(rows,1):
        if len(c)>1 and c not in ((1,2),(3,4)):
            t = [t,i,[1,2,3,4,5,6]]
    t[2] = ""
    return t


def candidate(rows, strict):
    # Hidden positions have their model units inside. Each hides exactly
    # one force and has a unique extension on every successful total input.
    n = max(abs(x) for c in rows for x in c)
    assert sorted(abs(c[0]) for c in rows if len(c)==1)==sorted({abs(x) for c in rows for x in c})
    assert n<=9
    if sum(len(c)==1 for c in rows)==6 and max(map(len,rows))==2:
        return crossed(rows)
    full = (1<<len(rows))-1
    support = [0]*(full+1)
    hits = [(1<<(1<<n))-1]*(full+1)
    labels = [0]*(n+1)
    columns = [bits((i,),n) for i in range(1,n+1)]
    for i,c in enumerate(rows):
        v = 1<<i
        support[v] = sum(1<<(abs(x)-1) for x in c)
        hits[v] = bits(c,n)
        k = len(c)
        labels[k] = ((1<<k)-1,int(k==1),
                     (-1,0) if k==1 else (0,0,1,1) if k==2 else (0,)*(2*k))
    for m in range(1,full+1):
        bit = m & -m
        if bit!=m:
            support[m] = support[m-bit] | support[bit]
            hits[m] = hits[m-bit] & hits[bit]
    states = [{} for _ in range(full+1)]
    for m in range(1,full+1):
        out = states[m]
        if not m & (m-1):
            out[(support[m],tuple(labels))] = m.bit_length()
            continue
        union = support[m]
        private = union & ~support[full^m]
        good = hits[m].bit_count() >> (n-union.bit_count())
        if not any(not labels[k] or labels[k][0]==good for k in
                   range(union.bit_count()-private.bit_count(),union.bit_count()+1)):
            continue
        up = UP([list(c) for i,c in enumerate(rows) if m>>i&1])
        force = len(up.closure([]))
        # A hidden position contributes its own unit. Delete its two
        # singleton probes (one conflict and one with force-1 other forces).
        single = []
        for i in range(1,n+1):
            if union & (1<<(i-1)):
                for value in (i,-i):
                    closure = up.closure([value])
                    single.append(-1 if closure is None else len(closure)-1)
        # At each exposed coordinate count the smaller of the two totals
        # with that coordinate fixed. These counts survive signed renaming.
        shift = n-union.bit_count()
        balances = []
        for i,col in enumerate(columns):
            if (union>>i)&1:
                yes = (hits[m]&col).bit_count() >> shift
                if 0<yes<good:
                    balances.append(min(yes, good-yes))
        profile = tuple(sorted(balances))
        options = []
        hide = private
        while True:
            x = union ^ hide
            k = x.bit_count()
            h = hide.bit_count()
            outcomes = single.copy()
            for _ in range(h):
                outcomes.remove(-1)
                outcomes.remove(force-1)
            label = (good,force-h,tuple(sorted(v-h if v>=0 else v for v in outcomes)))
            if (not labels[k] or labels[k]==label) and (m!=full or not x):
                if not labels[k]:
                    label += (profile,)
                options.append((x,k,label,''.join(str(i+1) for i in range(n) if x>>i&1)))
            if hide==0:
                break
            hide = (hide-1)&private
        if not options:
            continue
        # One orientation per unordered split.
        left = (m-1)&m
        while left > (m^left):
            right = m ^ left
            if states[left] and states[right]:
                for (u,p),a in states[left].items():
                    for (v,q),b in states[right].items():
                        if p==q:
                            merged = p
                        elif any(x and y and x!=y for x,y in zip(p,q)):
                            continue
                        else:
                            merged = tuple(x or y for x,y in zip(p,q))
                        for x,k,label,name in options:
                            if strict and x & ~(u|v):
                                continue
                            if merged[k] and merged[k]!=label:
                                continue
                            tree = [a,b,name]
                            if m==full:
                                return tree
                            new = merged if merged[k] else merged[:k]+(label,)+merged[k+1:]
                            out.setdefault((x if strict else 0,new),tree)
            left = (left-1)&m
    return None
