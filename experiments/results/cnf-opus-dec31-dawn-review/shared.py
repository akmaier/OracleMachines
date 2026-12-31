"""Replay the shared-column transport and the distinct original fibres.
Run python3 -B -m experiments.results.cnf-opus-dec31-dawn-review.shared.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json

from experiments.claude_g27_01_types import relabel
from experiments.claude_k28_01_single import tab

prev = import_module("experiments.results.cnf-opus-dec31-midnight-review.private")
subsets, support = prev.subsets, prev.support


def lift(before, xs, flip):
    sigma = {v: -v if abs(v) in flip else v for x in xs for v in (x, -x)}
    after, order = relabel(before, xs, sigma)
    assert order == xs
    return tuple(after)


def nodes():
    P = frozenset(range(2, 6))
    clauses = {(b, *sorted(P)) for b in (-1, 1)}
    stats = Counter()
    for beta in (-1, 1):
        rows = clauses | {(beta,)} | {(p,) for p in P}
        for block in subsets(rows):
            if not block:
                continue
            here = support(block)
            shared = here & support(rows-block)
            units = {c[0] for c in block if len(c)==1} & P
            for extra in subsets(here-shared):
                xs = sorted(shared | extra)
                before = tab(sorted(block), xs)
                # All reductions of the four true units to two or three.
                for changed in subsets(P):
                    if len(changed) not in (1, 2):
                        continue
                    flip = changed & units
                    if clauses & block and flip and not (units-changed):
                        stats['outside_sufficient_condition'] += 1
                        continue
                    after = tab(sorted((-c[0],) if len(c)==1 and c[0] in flip else c
                                       for c in block), xs)
                    assert lift(before, xs, flip)==tuple(after)
                    stats['comparisons'] += 1
                    stats['inputs'] += len(after)
                    stats['hidden_change'] += bool(flip-set(xs))
                    stats['visible_change'] += bool(flip & set(xs))
    meetings = list(subsets(P))[1:]
    for A, B in product(meetings, repeat=2):
        if A & B and not (A <= B or B <= A):
            continue
        minima = [C for C in {A,B} if not any(D < C for D in {A,B})]
        hit = {min(C) for C in minima}
        assert hit & A and hit & B
        assert len(hit)==min(len(T) for T in subsets(P) if T & A and T & B)
        stats['meeting_pairs'] += 1
    # Redundant row with no surviving private unit. A different unit is
    # unnecessary, even with no other true literal fixed inside this block.
    xs = [1,2,3]
    R = [(1,2,3),(2,3)]
    assert lift(tab(R+[(1,)], xs), xs, {1}) == tuple(tab(R+[(-1,)], xs))
    stats['redundancy'] = True
    stats['separate_branches'] = []
    for t in range(1, 7):
        xs = list(range(1, t+2))
        row = tuple(xs)
        before, after = [tab([row,(sign,)], xs) for sign in (1,-1)]
        assert after.count(None)>before.count(None)
        stats['separate_branches'].append([t, before.count(None), after.count(None)])
    return dict(stats)


def family(bits, beta, tail):
    r = len(bits)
    n = 9*r+tail
    rows = {(i,i+1) for i in range(1,r+tail)}
    fixed = {beta, *range(2,r+tail+1)}
    for h, choice in enumerate(bits, 1):
        a,b,c,d,e,f,g,k = range(r+tail+8*h-7, r+tail+8*h+1)
        for sign in (-1,1):
            rows.update([(h*sign,a,b,c,d),(h*sign,e,f,g,k)])
        fixed.update([a,b,e,f,g,-d if choice else -k])
    assert support(rows)==set(range(1,n+1))
    occ = Counter(abs(v) for row in rows for v in row)
    assert all(occ[v]>=2 for v in range(r+tail+1,n+1))
    assert all(sum(occ[abs(v)]==1 for v in row)<=1 for row in rows)
    free = sorted(support(rows)-set(map(abs,fixed)))
    assert len(free)==2*r
    result = Counter()
    for signs in product((-1,1), repeat=len(free)):
        mark = fixed | {s*i for s,i in zip(signs, free)}
        assert len(mark)==n and all(mark.intersection(row) for row in rows)
        key = [[] for _ in bits]
        for row in rows:
            if len(row)==5 and row[0]>0:
                assert (-row[0], *row[1:]) in rows
                key[row[0]-1].append(len(mark.intersection(row[1:])))
        result[tuple(tuple(sorted(pair)) for pair in key)] += 1
    assert sum(result.values())==4**r
    return set(result)


def products():
    small = {(2,3),(3,3),(3,4)}
    big = small | {(2,4)}
    out = []
    for r in range(1,5):
        for beta, tail in product((-1,1),range(9)):
            fibres = {}
            for bits in product((0,1), repeat=r):
                S = family(bits,beta,tail)
                assert S==set(product(*(big if b else small for b in bits)))
                fibres[bits] = S
            assert len(set(map(frozenset,fibres.values())))==2**r
            union = set.union(*fibres.values())
            common = set.intersection(*fibres.values())
            assert (len(union), len(common), sum(map(len,fibres.values())))==(4**r,3**r,7**r)
            for a,b in combinations(fibres,2):
                j = sum(x*y for x,y in zip(a,b))
                assert len(fibres[a]&fibres[b])==4**j*3**(r-j)
        out.append(dict(hubs=r, sizes=[9*r,9*r+8], originals=len(fibres),
                        models_per_sign=4**r, union=len(union), common=len(common),
                        incidences=sum(map(len,fibres.values()))))
    return out


if __name__ == '__main__':
    print(json.dumps(dict(nodes=nodes(), products=products()),indent=2,sort_keys=True))
