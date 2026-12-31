"""Count labelled completions and typed intersections of the two originals.
Run python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.arms.
"""
from collections import Counter
from itertools import combinations, permutations, product
import json
from pathlib import Path

ARMS = [tuple(range(a,a+9)) for a in (2,11,20)]
W = [r[0] for r in ARMS]


def rows():
    yield tuple(W)
    for u,v in combinations(W,2):
        yield -u,-v
    for w,h,a,b,c,k,d,e,f in ARMS:
        for i,j in combinations((a,b,c),2):
            yield h,i,j,w
        for i,j in combinations((d,e,f),2):
            yield k,i,j,w,1


def families(sign):
    nonunits = list(rows())
    assert len(nonunits)==len({frozenset(map(abs,c)) for c in nonunits})==22
    fixed = {sign,ARMS[0][4],-ARMS[1][8]}
    for w,h,a,b,c,k,d,e,f in ARMS:
        fixed.update([h,a,b,k,d,e])
    free = sorted(set(range(1,29))-set(map(abs,fixed)))
    assert len(free)==7
    F,G = Counter(),Counter()
    for assignment in product(*[(i,-i) for i in free]):
        units = fixed.union(assignment)
        if not all(units.intersection(c) for c in nonunits):
            continue
        marked, = [i for i,w in enumerate(W) if w in units]
        states = [(len(units.intersection(r[2:5])),len(units.intersection(r[6:9])))
                  for r in ARMS]
        key = states.pop(marked),tuple(sorted(states))
        G[key] += 1
        if -W[2] in units:
            F[key] += 1
    assert (sum(F.values()),sum(G.values()),len(F),len(G))==(32,48,23,27)
    return F,G


def obstruction():
    # Pair each spoke unit to an incident row in cyclic order.
    # Record the success count on all inputs for each local state and
    # every permutation of the three positions under incidence alignment.
    stats = {}
    for size in (4,5):
        cases = {}
        for state in (2,3):
            values = set()
            for order in permutations((1,2,3)):
                vector = []
                for i,j in zip(order,order[1:]+order[:1]):
                    row = (i,j,*range(4,size+2))
                    unit = i if i<=state else -i
                    vector.append(sum(unit in bits and bool(set(bits).intersection(row))
                                      for bits in product(*[(v,-v) for v in row])))
                values.add(tuple(sorted(vector)))
            assert len(values)==1
            cases[state] = values.pop()
        assert cases[2]!=cases[3]
        stats[size]=cases
    return stats


def audit():
    f,g = families(1)
    assert (f,g)==families(-1)
    F,G = set(f),set(g)
    states = list(product((2,3),repeat=2))
    universe = {(a,tuple(sorted((b,c)))) for a,b,c in product(states,repeat=3)}
    assert len(universe)==40
    for a,blank in universe:
        row = (a,*blank)
        marks = {p.index(0) for p in permutations(range(3))
                 if row[p[0]][0]==3 and row[p[1]][1]==2}
        assert bool(marks)==((a,blank) in G)
        assert bool(marks-{2})==((a,blank) in F)
    assert F<G
    for a,blank in G-F:
        assert a==(2,3) and ((2,2),blank) in F and ((3,3),blank) in F
    # Compare both box constructions against the enumerations, including
    # the 11,22 blank pair in the corrected December 31 evening note.
    old = Path(__file__).parent.parent/'cnf-opus-dec31-evening-review/units.json'
    older = json.loads(old.read_text())['per_sign']['extra']
    assert [[[x-1 for x in t], [[x-1 for x in p] for p in b]]
            for t,b in sorted(G-F)]==older
    k = 3
    families3 = [set(product(*chosen)) for chosen in product((F,G),repeat=k)]
    assert len(set.union(*families3))==27**k
    assert len(set.intersection(*families3))==23**k
    assert sum(map(len,families3))==50**k
    for i,A in enumerate(families3):
        for j,B in enumerate(families3):
            h = (i&j).bit_count()
            assert len(A&B)==27**h*23**(k-h)
    pairs = [set(product(*chosen)) for chosen in product((F,G),repeat=2)]
    occurrences = {t:sum(1<<j for j,A in enumerate(pairs) if t in A)
                   for t in product(G,repeat=2)}
    for t,u in product(occurrences,repeat=2):
        r = sum(a not in F or b not in F for a,b in zip(t,u))
        assert (occurrences[t]&occurrences[u]).bit_count()==2**(2-r)
    return dict(models_per_sign=[sum(f.values()),sum(g.values())],
                types_per_sign=[len(F),len(G)],extras=sorted(G-F),
                multiplicities=[dict(Counter(z.values())) for z in (f,g)],
                key_pairs_checked=len(occurrences)**2,original_pairs_checked=len(families3)**2,
                support_obstructions=obstruction())


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2))
