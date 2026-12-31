"""Verify the four-arm counterexample on completed witnesses.
Run python3 -B -m experiments.results.cnf-opus-dec31-noon-review.arms.
"""
from collections import Counter
from itertools import combinations, permutations, product
import json

I = tuple(range(4))
Q = [(2+2*i,3+2*i) for i in I]
C = [(10+2*i,11+2*i) for i in I]
U,V = tuple(range(18,22)),tuple(range(22,26))
states = tuple(product((1,2),repeat=2))


def core():
    rows = [(1,*(v for p in Q for v in p))]
    rows.extend((*Q[i],*C[i],U[i],-V[i]) for i in I)
    for col in (U,V):
        rows.append(col)
        rows.extend((-i,-j) for i,j in combinations(col,2))
    rows.extend((-U[i],-V[i]) for i in I)
    assert len(set(rows))==len(rows)==23
    return rows


def key(arms):
    return (*arms[:2],*sorted(arms[2:]))


def original(narrow,beta):
    # Enumerate exactly-one marks independently of the Q and C pins.
    rows = core()
    pins = {beta,-Q[0][1],C[1][1]} | {p[0] for p in Q+C}
    if narrow:
        pins.update([-U[2],-V[2]])
    free = sorted(set(range(2,18))-set(map(abs,pins)))
    assert len(free)==6
    marks = Counter()
    selectors = []
    for signs in product((-1,1), repeat=8):
        bits = {p*s for p,s in zip(U+V,signs)}
        if not any(-p in bits for p in pins) and all(bits.intersection(r) for r in rows[5:]):
            selectors.append(bits)
    assert len(selectors)==(6 if narrow else 12)
    for tags,sg in product(selectors,product((-1,1),repeat=6)):
        mark = pins|tags|{v*s for v,s in zip(free,sg)}
        assert len(mark)==len(set(map(abs,mark)))==25
        assert all(mark.intersection(r) for r in rows)
        i,j = next(a for a in I if U[a] in mark),next(a for a in I if V[a] in mark)
        p = [i,j]+sorted(set(I)-{i,j})
        arms = [(len(mark.intersection(Q[k])),len(mark.intersection(C[k]))) for k in p]
        marks[key(arms)] += 1
    return marks


def placements(y):
    return {y,(y[0],y[1],y[3],y[2])}


def availability(x):
    # Enumerate every matching on the incident true Q and C slots. Each
    # matched unit must stay true. Tags have both signs, hence are ineligible.
    # Record matched multiplicities in Q0..Q3,C0..C3. This merges symmetric
    # endpoints within each pair only.
    caps = tuple(q for q,c in x)+tuple(c for q,c in x)
    masks = {(0,)*8}
    for row in [I]+[(i,i+4) for i in I]:
        larger = set()
        for m in masks:
            for i in row:
                if m[i]<caps[i]:
                    larger.add(m[:i]+(m[i]+1,)+m[i+1:])
        masks |= larger
    all_sets = set()
    for m in masks:
        options = [tuple((a,b) for a,b in states
                         if m[i]<=a<=x[i][0] and m[i+4]<=b<=x[i][1]) for i in I]
        reachable = frozenset(key(z) for z in product(*options))
        assert x in reachable
        all_sets.add(reachable)
    return all_sets,len(masks)


def projected(arms):
    # q=1 must be placed at physical arm 1, c=2 at a different arm.
    return {(i,j) for i,j in permutations(I,2) if arms[i][0]==1 and arms[j][1]==2}


def main():
    types = {key(t) for t in product(states,repeat=4)}
    assert len(types)==160
    F = {t for t in types if any({i,j}!={2,3} for i,j in projected(t))}
    G = {t for t in types if projected(t)}
    for beta in (-1,1):
        for narrow,expect,n in [(True,F,384),(False,G,768)]:
            models = original(narrow,beta)
            assert set(models)==expect and sum(models.values())==n
    assert F<G and len(G-F)==4
    down,targets = {},{}
    counts = 0
    for t in types:
        targets[t],n = availability(t)
        counts += n
        down[t] = set.intersection(*(set(Y) for Y in targets[t]))
        # Independent reduced criterion. At most one Q pair can be
        # fully protected. Each prescribed such pair can be protected.
        assert down[t]=={y for y in types if all(any(
            z[i][0]==t[i][0] and all(a<=q and b<=c for (a,b),(q,c) in zip(z,t))
            for z in placements(y)) for i in I)}
    assert all(t in down[t] and all(down[y]<=down[t] for y in down[t]) for t in types)

    def minimal(S):
        return {t for t in S if down[t]&S=={t}}
    def maximal(S):
        return {t for t in S if not any(t in down[y] for y in S-{t})}
    def collective(S):
        return {t for t in types if all(Y&S for Y in targets[t])}
    def lower(S):
        return set.union(*(down[t] for t in S))

    assert collective(G)==collective(F) and lower(G)==lower(F)
    assert maximal(F)==maximal(G)
    X = key([(2,1),(2,1),(1,1),(2,2)])
    assert X in minimal(G)-F and not down[X]&F
    cases = []
    for t in sorted(G-F):
        assert t[:2]==((2,1),(2,1))
        choices = {key([((1,1) if i==j else a) for j,a in enumerate(t)]) for i in (0,1)}
        assert len(choices)==2 and choices<=F
        assert all(Y&choices for Y in targets[t]) and not down[t]&F
        above = key([(q,2) for q,c in t])
        assert above in F and t in down[above]
        cases.append(dict(source=t, lower_alternatives=sorted(choices), upper=above,
                          minimal=t in minimal(G)))
    return dict(models_per_sign=[384,768], types_per_sign=[len(F),len(G)],
                intersection=len(F&G), union=len(F|G), universe=len(types),
                matching_images_summed=counts, collective_closure=len(collective(F)),
                single_down_closure=len(lower(F)), minimal=[len(minimal(F)),len(minimal(G))],
                common_minimal=len(minimal(F)&minimal(G)), common_maximal=len(maximal(F)),
                extra=cases)


if __name__ == '__main__':
    print(json.dumps(main(),indent=2,sort_keys=True))
