"""Check the unit exchange and the endpoint example.
Run python3 -B -m experiments.results.cnf-opus-dec31-evening-review.units.
"""
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import combinations, permutations, product
import json

from experiments.claude_k28_01_single import tab, relabel

# a,b,p as 1,2,3. Test the two distinct tails used by the arms.
def exchange(left,right):
    rows = [(1,2,3,*left),(1,2,-3,*right),(1,),(2,),(3,)]
    valid = {}
    inputs = 0
    for m in range(1,32):
        A,B,a,b,p = [bool(m & (1<<i)) for i in range(5)]
        take = lambda data: [r for i,r in enumerate(data) if m>>i&1]
        xs = sorted({abs(l) for c in take(rows) for l in c})
        old = tab(take(rows),xs)
        valid[m] = 0
        # Try both labellings. Either reverse the spare unit, or put
        # the p unit in its slot and the reversed unit in the p slot.
        for j,(kept,moved) in enumerate(((a,b),(b,a))):
            v = 2-j
            for swap in (False,True):
                new = list(rows)
                if swap:
                    # In aligned coordinates the target's B exchanges
                    # the signs on v,p and the last unit is now negative.
                    if B and not kept and (A or moved):
                        continue
                    if A and p and not (a or b):
                        continue
                    new[1] = tuple(-x if abs(x) in (v,3) else x for x in new[1])
                    new[4] = (-3,)
                    flips = {v,3} if B and not kept else ({3} if p else set())
                else:
                    if moved and not kept and (B or (A and not p)):
                        continue
                    new[1+v] = (-v,)
                    flips = {v} if moved else set()
                sigma = {s*x: s*x*(-1 if x in flips else 1) for x in xs for s in (-1,1)}
                assert relabel(old,xs,sigma)[0] == tab(take(new),xs), (m,v,swap)
                inputs += len(old)
                valid[m] |= 1 << (j+2*swap)

    @lru_cache(None)
    def trees(m):
        if not m & (m-1):
            return Counter({valid[m]:1})
        out = Counter()
        a = (m-1)&m
        while a:
            b = m^a
            if a<b:
                for x,u in trees(a).items():
                    for y,v in trees(b).items():
                        out[valid[m]&x&y] += u*v
            a = (a-1)&m
        return out

    d = trees(31)
    assert sum(d.values())==105 and not d[0]
    return dict(blocks=len(valid),partial_inputs=inputs,trees=sum(d.values()),
                masks=dict(sorted(d.items())),need_swap=sum(v for k,v in d.items() if not k&3))


def separator():
    audit = import_module("experiments.results.cnf-opus-dec31-afternoon-review.audit")
    # Negative x in both clauses. X itself is assigned true.
    high = [(-1,2,3,4),(-1,2,3,-4),(1,),(2,),(3,),(4,),(5,),(-1,5)]
    low = high.copy()
    low[4] = (-3,)
    tree = [[[[[[[8,6,'145'],2,'12345'],1,'12345'],3,'235'],7,'235'],5,'2'],4,'']
    assert audit.morning.dawn.strict_ok(low,tree)==set()
    count = audit.mid.one(low,tree)
    excluded = audit.mid.morning.signature_check(high,False)
    assert not excluded['root_states']
    return dict(rows=low,strict_tree=tree,partial_inputs=count,local_exclusion_high=excluded)


def pinned_fibres():
    # x is pinned true in (-x,a,b,+/-p). The new tail has no symmetry
    # requirement beyond interchanging the two equal-support nonunits.
    models = [(a,b,p) for a,b,p in product((-1,1),repeat=3)
              if max(a,b,p)==max(a,b,-p)==1]
    fibres,counts = [],Counter()
    for pins in product((-1,0,1),repeat=3):
        kinds = [1+int(a==b==1) for a,b,p in models
                 if all(u in (0,v) for u,v in zip(pins,(a,b,p)))]
        counts.update(kinds)
        fibres.append(set(kinds))
    hist = Counter(tuple(sorted(f)) for f in fibres)
    assert hist=={():3,(1,):12,(2,):3,(1,2):9}
    overlap = sum(bool(a&b) for a,b in combinations(fibres,2))
    assert overlap==240 and counts=={1:32,2:16}
    return dict(models=len(models),types=dict(counts),pairs_sharing_type=overlap,
                fibres={str(k):v for k,v in hist.items()})


def obstruction():
    # A,B plus one unit. Losing the negative common variable increases
    # successful total inputs even if the mixed position is used instead.
    hits = {}
    for tails in [((4,),()),((4,5),(5,))]:
        a,b = tails
        xs = list(range(1,4+len(a)))
        result = []
        for u in (-2,1,2,3,-3):
            block = [(1,2,3,*a),(1,2,-3,*b),(u,)]
            result.append(sum(all(set(c).intersection(bits) for c in block)
                              for bits in product(*[(i,-i) for i in xs])))
        assert result[0]<min(result[1:])
        hits[len(xs)] = result
    return hits


def marked(sign):
    arms = [list(range(2+7*i,9+7*i)) for i in range(3)]
    W = [v[-1] for v in arms]
    rows = [tuple(W)] + [(-x,-y) for x,y in combinations(W,2)]
    fixed = {sign,arms[0][1],-arms[1][4]}
    for a,b,p,c,d,q,w in arms:
        rows.extend([(a,b,p,w),(a,b,-p),(c,d,q,w,1),(c,d,-q,1)])
        fixed.update((a,c,p,q))
    assert len(rows)==len({frozenset(map(abs,row)) for row in rows})==16
    free = sorted(set(range(1,23))-set(map(abs,fixed)))
    assert len(free)==7
    # Each type keeps the marked state and an unordered pair of blanks.
    F,G = Counter(),Counter()
    for vals in product(*[(i,-i) for i in free]):
        mark = fixed.union(vals)
        if not all(mark.intersection(r) for r in rows):
            continue
        i, = [j for j,w in enumerate(W) if w in mark]
        states = [(1+int(b in mark),1+int(d in mark)) for a,b,p,c,d,q,w in arms]
        key = states.pop(i),tuple(sorted(states))
        G[key] += 1
        if -W[2] in mark:
            F[key] += 1
    assert (sum(F.values()),sum(G.values()))==(32,48)
    return F,G


def families():
    f,g = marked(1)
    assert (f,g)==marked(-1)
    F,G = set(f),set(g)
    states = list(product((1,2),repeat=2))
    universe = {(a,tuple(sorted((b,c)))) for a,b,c in product(states,repeat=3)}
    for t,bs in universe:
        row = (t,*bs)
        places = {p.index(0) for p in permutations(range(3))
                  if row[p[0]][0]==2 and row[p[1]][1]==1}
        assert bool(places) == ((t,bs) in G)
        assert bool(places-{2}) == ((t,bs) in F)
    assert F<G
    for t,bs in G-F:
        assert t==(1,2)
        assert ((2,2),bs) in F and ((1,1),bs) in F

    # Expanded relation under unsigned incidence alignment, derived
    # independently by the two-move proof and the one-unit obstructions.
    def reaches(src,dst):
        a,b = src
        c,d = dst
        return any(all(x>=y for s,t in zip((a,*b),(c,*p)) for x,y in zip(s,t))
                   for p in permutations(d))

    def hulls(family):
        return ({t for t in universe if any(reaches(t,s) for s in family)},
                {t for t in universe if any(reaches(s,t) for s in family)})
    C,D = hulls(F)
    assert (C,D)==hulls(G)
    assert all(t in C&D for t in G)
    k = 3
    families = [set(product(*row)) for row in product((F,G),repeat=k)]
    assert len(set.union(*families))==len(G)**k
    assert len(set.intersection(*families))==len(F)**k
    assert sum(map(len,families))==(len(F)+len(G))**k
    for i,S in enumerate(families):
        for j,T in enumerate(families):
            a = (i&j).bit_count()
            assert len(S&T)==len(G)**a*len(F)**(k-a)
    return dict(ambient=len(universe),models=[sum(f.values()),sum(g.values())],
                types=[len(F),len(G)],extra=sorted(G-F),
                relaxed_box_closures=[len(C),len(D)],
                relaxed_order_pairs=sum(reaches(x,y) for x,y in product(universe,repeat=2)),
                product_copies=k)


if __name__ == '__main__':
    print(json.dumps(dict(exchange=[exchange((4,),()),exchange((4,5),(5,))],
                          reversed_control=obstruction(), separator=separator(),
                          pins=pinned_fibres(),per_sign=families()),indent=2,sort_keys=True))
