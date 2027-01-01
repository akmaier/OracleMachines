"""Count labelled completions and typed intersections of the two originals.
Run python3 -B -m experiments.results.cnf-opus-jan01-dawn-review.arms.
"""
from collections import Counter
from itertools import combinations, permutations, product
import json
from pathlib import Path

X, Q = 1, 2
ARMS = [tuple(range(a,a+13)) for a in (3,16,29)]
W = [r[0] for r in ARMS]


def groups():
    for arm in ARMS:
        for i in (1,7):
            tail = (arm[0],) if i==1 else (arm[0],X)
            yield arm[i:i+6], tail


def rows():
    yield X,Q
    yield tuple(W)
    for u,v in combinations(W,2):
        yield -u,-v
    for w in W:
        yield X,Q,w
    for g,tail in groups():
        for i in range(3):
            yield (*[v for j,v in enumerate(g[:3]) if j!=i], g[3+i], *tail)


def families(sign):
    nonunits = list(rows())
    assert len(nonunits)==len({frozenset(map(abs,c)) for c in nonunits})==26
    fixed = {sign,Q,ARMS[0][3],-ARMS[1][9]}
    for g,_ in groups():
        fixed.update((*g[:2],*g[3:]))
    free = sorted(set(range(1,42))-set(map(abs,fixed)))
    assert len(free)==7
    F,G = Counter(),Counter()
    for assignment in product(*[(i,-i) for i in free]):
        units = fixed.union(assignment)
        if not all(units.intersection(c) for c in nonunits):
            continue
        marked, = [i for i,w in enumerate(W) if w in units]
        states = [(len(units.intersection(r[1:4])),len(units.intersection(r[7:10])))
                  for r in ARMS]
        key = states.pop(marked),tuple(sorted(states))
        G[key] += 1
        if -W[2] in units:
            F[key] += 1
    assert (sum(F.values()),sum(G.values()),len(F),len(G))==(32,48,23,27)
    return F,G


def pair_counts(width):
    # Evaluate a full row and an incident unit on each total input.
    return tuple(sum(bits[0]==s and any(bits)
                     for bits in product((0,1), repeat=width)) for s in (0,1))


def obstruction():
    # Test every possible incident unit against exact complement support.
    # Rows are grouped by their singleton table (width and x presence).
    tags = [{X,Q,w} for w in W]
    records = [set(map(abs,r)) for r in rows()]
    units = set(range(1,42))
    taken = {X}
    for r in [{X,Q}]+tags:
        assert len(r-taken)==1
        taken |= r
    arms = []
    for width in (4,5):
        allowed = [r for r in records if len(r)==width]
        for r in allowed:
            pairable = {u for u in units-taken if len(r|{u})==width and
                        u in set.union(*(c for c in records if c!=r))}
            assert pairable==set(list(sorted(r-taken))[:2])
            assert len(pairable)==2
        # A block of three pairs can only align with a single group.
        supports = [set.union(*triple) for triple in combinations(allowed,3)
                    if len(set.union(*triple))==width+3]
        assert len(supports)==3
        assert all(len(s & set(W))==1 for s in supports)
        arms.append(supports)
    aligned = [(a,b,t) for a,b,t in product(*arms,tags)
               if len(a|b)==14 and len(a|b|t)==15]
    assert len(aligned)==3 and all(a & b & t & set(W) for a,b,t in aligned)
    counts = {w:pair_counts(w) for w in (3,4,5)}
    assert all(c==(2**(w-1)-1,2**(w-1)) for w,c in counts.items())
    # All possible target permutations for the prefix alignment in products.
    for k in range(1,8):
        links = {frozenset((i,i+1)) for i in range(k-1)}
        fits = []
        for perm in permutations(range(k)):
            if perm[0]!=0:
                continue
            unused = links.copy()
            for j in range(2,k+1):
                avail = {edge for edge in unused if edge<=set(perm[:j])}
                if not avail:
                    break
                assert len(avail)==1
                unused -= avail
            else:
                fits.append(perm)
        assert fits==[tuple(range(k))]
    return counts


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
    old = Path(__file__).parent.parent/'cnf-opus-jan01-midnight-review/arms.json'
    assert json.loads(json.dumps(sorted(G-F)))==json.loads(old.read_text())['extras']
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
