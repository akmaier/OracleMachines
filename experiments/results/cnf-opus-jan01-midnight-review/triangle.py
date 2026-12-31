"""Seven-slot exchange including all binary refinements and partial inputs.
Run python3 -B -m experiments.results.cnf-opus-jan01-midnight-review.triangle.
"""
from collections import Counter
from functools import lru_cache
import json

from experiments.claude_k28_01_single import relabel, tab

# h=1, spokes 2,3,4. The last three slots omit 2,3,4 respectively.
SPOKES = (2,3,4)
CENTER = 1
FULL = 127
MOVES = [(i,swap) for swap in (False,True) for i in SPOKES]


def records(tail):
    return [(v,) for v in range(1,5)] + [
        tuple(v for v in range(1,5) if v!=i)+tail for i in SPOKES]


def take(rows, m):
    return [c for j,c in enumerate(rows) if m>>j&1]


def support(rows):
    return {abs(l) for c in rows for l in c}


def split(block):
    units = {c[0] for c in block if len(c)==1}
    remaining = [c for c in block if len(c)>1 and not units.intersection(c)]
    return units,remaining


def options(tail):
    rows = records(tail)
    valid = [0]*128
    census = Counter()
    for r,(i,swap) in enumerate(MOVES):
        new = rows.copy()
        new[i-1] = (-i,)
        if swap:
            new[0],new[i-1] = new[i-1],new[0]
        for m in range(128):
            old,after = take(rows,m),take(new,m)
            x,y = sorted(support(old)),sorted(support(after))
            if len(x)!=len(y) or len(support(take(rows,FULL^m)))!=len(support(take(new,FULL^m))):
                continue
            U,C = split(old)
            V,D = split(after)
            if C!=D or support(D)&{abs(l) for l in V}:
                continue
            # Map unit values and keep the surviving disjunctions fixed.
            img = dict(zip(sorted(U),sorted(V)))
            free = support(C) | set(map(abs,tail)).intersection(x)
            img.update({j:j for j in free})
            unused = sorted(set(y)-set(map(abs,img.values())))
            img.update(zip(sorted(set(x)-set(img)),unused))
            assert sorted(map(abs,img.values()))==y
            sigma = {s*j:s*img[j] for j in x for s in (-1,1)}
            table = tab(old,x)
            changed,xs = relabel(table,x,sigma)
            assert xs==y and changed==tab(after,y)
            census['inputs'] += len(table)
            census['maps'] += 1
            valid[m] |= 1<<r
    return valid,census


@lru_cache(None)
def trees(m):
    if not m&(m-1):
        return [(m,)]
    a = (m-1)&m
    out = []
    while a:
        b = m^a
        if a<b:
            out.extend((m,)+s+t for s in trees(a) for t in trees(b))
        a = (a-1)&m
    return out


def arm(m):
    return {i for i in SPOKES if m>>(i+2)&1}


def analytic(tree):
    # A row j with just one incident unit i at a node blocks direct
    # reversal of i. Return the moves certified by the cut argument.
    blocked = {}
    for m in tree:
        u = {i for i in range(1,5) if m>>(i-1)&1}
        for j in arm(m):
            incident = u-{j}
            if len(incident)==1 and CENTER not in incident:
                i, = incident
                assert blocked.setdefault(j,i)==i
    if set(blocked.values())!=set(SPOKES):
        return {i for i in SPOKES if i not in blocked.values()},False
    dest = {i:j for j,i in blocked.items()}
    paired = {i for i in SPOKES if any(arm(m)=={i,dest[i]} for m in tree)}
    with_h = {i for i in SPOKES if any(arm(b)=={i} and b&1
               for m in tree for b in (m,m^FULL))}
    assert len(paired)<=1 and len(with_h)<=1
    return set(SPOKES)-paired-with_h,True


def verify():
    totals = {}
    for tail in [(),(5,),(5,6)]:
        valid,stats = options(tail)
        if totals:
            assert valid==base
        else:
            base = valid
        totals[len(tail)] = stats
    hist = Counter()
    for tree in trees(FULL):
        assert len(tree)==13
        moves = 63
        for m in tree:
            moves &= base[m]
        chosen,swap = analytic(tree)
        assert chosen and all(moves>>MOVES.index((i,swap))&1 for i in chosen)
        assert swap == (moves&7==0)
        hist[moves]+=1
    assert sum(hist.values())==10395 and hist[0]==0
    assert sum(n for k,n in hist.items() if not k&7)==102
    return dict(by_tail_length=totals,trees=sum(hist.values()),swap_only=102,
                valid_move_masks=dict(hist))


if __name__=="__main__":
    print(json.dumps(verify(),sort_keys=True,indent=2))
