"""Independent product counts, layouts and guarded refutation checks.
Run python3 -B -m experiments.results.cnf-opus-dec31-morning-review.triangles.
"""
from collections import Counter
from itertools import combinations, permutations, product
import json

from verifier.verify_certificate import check_rup
from .matching import matches, meets, support, subsets


def triangle(hub, start):
    pairs = [tuple(range(start+i,start+i+2)) for i in (0,2,4)]
    return [(hub,*a,*b) for a,b in combinations(pairs,2)]


def first_steps():
    rows = triangle(1,2)
    perms = []
    private = set(range(2,8))
    # Enumerate support automorphisms without assuming a wreath product.
    for p in permutations(private):
        image = dict(zip(sorted(private),p))
        if {frozenset(image[v] for v in c[1:]) for c in rows}=={frozenset(c[1:]) for c in rows}:
            perms.append(image)
    assert len(perms)==48
    states = [set(),{2},{2,4}]
    orbit = lambda A:{frozenset(m[v] for v in A) for m in perms}
    assert [len(orbit(A)) for A in states]==[1,6,12]
    result = []
    for old,new in zip(states,states[1:]):
        pure = private-old
        targets = {T-old for T in orbit(new) if old<=T}
        direct = list(meets(rows,pure))
        M = matches(rows,pure)
        assert all(any(A.isdisjoint(T) for T in targets) for A in M)
        assert all(any(A&T for A in M) for T in targets)
        assert all(any(A.isdisjoint(T) for T in targets) for A in direct)
        result.append(dict(single_flips=len(targets), matchings_by_image=len(M),
                           first_choice_images=len(direct), maximum=max(map(len,M))))
    return result


def pins(bits, tail, beta):
    start = len(bits)+tail+1
    units = {beta,*range(2,start)}
    rows = [(i,i+1) for i in range(1,start-1)]
    for hub,wide in enumerate(bits,1):
        a,b = start,start+6
        rows.extend(triangle(hub,a)+triangle(hub,b))
        # Narrow: one component has 0,1,2 failures and the other exactly 1.
        # Wide: 0 or 1 on A and 1 or 2 on B. In two-failure states the
        # two false literals always lie on different edges.
        units.update({a+1,a+3,a+4,a+5,-b,b+1,b+3,b+4,b+5,a+2 if wide else b+2})
        start += 12
    n = 13*len(bits)+tail
    assert start==n+1 and support(rows)==set(range(1,n+1))
    columns = Counter(tuple(i for i,row in enumerate(rows) if p in row) for p in range(2,n+1))
    assert all(mult<=len(col) for col,mult in columns.items())
    free = sorted(support(rows)-set(map(abs,units)))
    assert len(free)==2*len(bits)
    fibres = Counter()
    for signs in product((-1,1), repeat=len(free)):
        mark = units|{u*s for u,s in zip(free,signs)}
        assert len(mark)==n and all(mark.intersection(c) for c in rows)
        key = []
        for i in range(len(bits)):
            groups = []
            for j in range(2):
                block = rows[len(bits)+tail-1+6*i+3*j:][:3]
                counts = Counter(v for c in block for v in c[1:])
                assert len(counts)==6 and set(counts.values())=={2}
                bad = {v for v in counts if -v in mark}
                assert len({tuple(k for k,c in enumerate(block) if v in c) for v in bad})==len(bad)
                groups.append(len(bad))
            key.append(tuple(sorted(groups)))
        fibres[tuple(key)] += 1
    assert sum(fibres.values())==4**len(bits)
    return set(fibres)


def products():
    small = {(0,1),(1,1),(1,2)}
    large = small | {(0,2)}
    out = []
    for r in range(1,5):
        for beta,tail in product((-1,1),range(13)):
            sets = {}
            for bits in product((0,1),repeat=r):
                S = pins(bits,tail,beta)
                assert S==set(product(*(large if b else small for b in bits)))
                sets[bits] = S
            assert len(set(map(frozenset,sets.values())))==2**r
            common, union = set.intersection(*sets.values()), set.union(*sets.values())
            assert (len(common),len(union),sum(map(len,sets.values())))==(3**r,4**r,7**r)
            for a,b in combinations(sets,2):
                both = sum(x*y for x,y in zip(a,b))
                assert len(sets[a]&sets[b])==4**both*3**(r-both)
        out.append(dict(hubs=r, variables=[13*r,13*r+12], originals=len(sets),
                        assignments_per_sign=4**r, union=len(union),
                        common=len(common), incidences=sum(map(len,sets.values()))))
    return out


def scripts():
    # The four signed binary premises have no initial unit conflict.
    H = [(u,v) for u,v in product((1,-1),(8,-8))]
    C = triangle(1,2)
    stats = Counter()
    for old in (set(),{2}):
        pure = set(range(2,8))-old
        for derived in subsets(C):
            base = H+sorted(set(C)-derived)
            proof = sorted(derived)+[(1,),()]
            pins = lambda F:[(-v if v in F else v,) for v in range(2,8)]
            assert check_rup(base+pins(old),proof)[0]
            for A in meets(C,pure):
                for T in subsets(pure-A):
                    if T:
                        assert all((pure-T).intersection(c) for c in C)
                        assert check_rup(base+pins(old|T),proof)[0]
                        stats['replays'] += 1
                        stats['changed_derived'] += any(T.intersection(c) for c in derived)
    # Sole positive occurrence on a derived line. Every premise survives,
    # but the unguarded derived line has lost its only satisfying unit.
    bad = [(2,3),(1,),()]
    assert check_rup(H+[(2,),(-3,)],bad)[0]
    assert not check_rup(H+[(-2,),(-3,)],bad)[0]
    stats['unguarded_rejected'] = True
    return stats


if __name__ == '__main__':
    print(json.dumps(dict(steps=first_steps(), products=products(), scripts=scripts()),
                     sort_keys=True, indent=2))
