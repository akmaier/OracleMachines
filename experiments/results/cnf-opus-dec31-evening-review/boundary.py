"""Verify the boundary decoration on all one- and two-position blocks.
Run python3 -B -m experiments.results.cnf-opus-dec31-evening-review.boundary.
"""
from collections import Counter
from itertools import product, permutations, combinations
import json

from experiments.claude_k28_01_single import tab, relabel


def signed(xs, perm):
    return {s*x:s*y for x,y in zip(xs,perm) for s in (-1,1)}


def key(table,xs,fix):
    # Small undecorated tables only. The private position may change sign.
    return min(repr(relabel(table,xs,signed(xs,perm))[0])
               for order in permutations(xs)
               for perm in product(*[(i,-i) for i in order])
               if not fix or perm[0]==1)


def invariant(table,xs):
    # Necessary for signed isomorphism. Compare responses after both
    # polarities, unordered at each position, ignoring coordinate names.
    def hist():
        return Counter()
    cells = [[hist(),hist()] for _ in xs]
    full = hist()
    for a,out in zip(product((-1,0,1),repeat=len(xs)),table):
        obs = (a.count(0),-1 if out is None else len(out))
        full[obs] += 1
        for sign,pair in zip(a,cells):
            if sign:
                pair[sign>0][obs] += 1
    freeze = lambda c: tuple(sorted(c.items()))
    return freeze(full),tuple(sorted(tuple(sorted(map(freeze,pair))) for pair in cells))


def check(n):
    rows = [(1,)] if n==1 else [(1,),(2,),(1,2),(-1,2),(1,-2)]
    xs = list(range(1,n+1))
    # Every compatible partial block can be oriented this way by using
    # its supplied positive mark. The block itself may omit either unit.
    clones = list(range(n+1,3*n+1))
    guards = list(range(3*n+1,4*n+1))
    added = [(-1,z) for z in clones+guards] + [(1,-z) for z in clones]
    support = xs+clones+guards
    partitions = []
    inputs = 0
    for use in product((False,True),repeat=len(rows)):
        block = [c for c,bit in zip(rows,use) if bit]
        if {abs(l) for c in block for l in c}!=set(xs):
            continue
        old = tab(block,xs)
        new = tab(block+added,support)
        inputs += len(new)
        # Leaving all fresh coordinates unset must restore the core.
        projected = []
        for args,val in zip(product((-1,0,1),repeat=4*n),new):
            if not any(args[n:]):
                projected.append(None if val is None else tuple(l for l in val if abs(l)<=n))
        assert projected==old
        # The marker is indistinguishable from a clone even on partial inputs.
        order = list(support)
        order[0],order[n] = order[n],order[0]
        assert relabel(new,support,signed(support,order))[0]==new
        center = len(new)//2
        step = 3**(len(support)-1)
        lo,hi = new[center-step],new[center+step]
        assert hi is not None and (lo is None or len(lo)<len(hi))
        partitions.append((key(old,xs,False),key(old,xs,True),invariant(new,support)))
    for a,b in combinations(partitions,2):
        assert (a[1]==b[1]) == (a[2]==b[2])
    return dict(blocks=len(partitions),partial_inputs=inputs,
                unrooted=len({p[0] for p in partitions}), rooted=len({p[1] for p in partitions}),
                marked_invariants=len({p[2] for p in partitions}),
                missed_pairs=sum(a[0]==b[0] and a[1]!=b[1] for a,b in combinations(partitions,2)))


if __name__ == '__main__':
    print(json.dumps({n:check(n) for n in (1,2)},sort_keys=True,indent=2))
