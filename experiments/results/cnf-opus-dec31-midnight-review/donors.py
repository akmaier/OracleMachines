"""Audit P30-25 with full-width conflict words instead of a table permutation search."""
from itertools import combinations
from importlib import import_module
from pathlib import Path
import json


def full(g, *positive):
    return tuple(i if i in (1, *positive) or (i == 5 and not g) else -i
                 for i in range(1, 7))


def flip(c):
    return tuple(l if abs(l) != 5 else -l for l in c)


def signature(rows, units):
    # At most two full clauses with three or more remaining positions.
    words = {tuple(l for l in c if -l not in units)
             for c in rows if not units.intersection(c)}
    assert all(len(w) >= 3 for w in words)
    if len(words) < 2:
        return len(words), 0
    a,b = words
    return 2, sum(x!=y for x,y in zip(a,b))


def compare(filler):
    rows = {full(0),full(1),filler}
    for g, variables in enumerate(((4,6), (3,4,6))):
        rows.update(full(g,v) for v in variables)
    missing = {c for c in rows if flip(c) not in rows}
    assert missing == {full(1,3), filler}
    agree = disagree = covered = 0
    for size in (1,2):
        for S in combinations(sorted(rows), size):
            T = [c if c in missing else flip(c) for c in S]
            for k in range(4):
                for ns in combinations(range(2,7), k):
                    u = set(ns)
                    v = set(flip(ns))
                    good = all((size==1 and k==0) or (u.intersection(c) and v.intersection(c))
                               for c in missing.intersection(S))
                    equal = signature(S,u) == signature(T,v)
                    if good:
                        assert equal
                        covered += 1
                    agree += equal
                    disagree += not equal
    assert agree + disagree == 936
    return dict(equal=agree, different=disagree, sufficient=covered)


def finite():
    """Evaluate the exact c=6 sequence in the evening note at a power-of-two ell."""
    prior = import_module("experiments.results.cnf-opus-dec30-evening-review.bands")
    ell = 8192
    n = 1 << ell
    m = 8*ell
    v = n//(32*16**4*ell**5)
    u = 2*((2*v-1)*2*m + (m+3)*v*v.bit_length())+3
    p = v//8
    f = 6*n*13//(m*ell)
    B = 8*prior.ceil(f,p)
    N, d = 1, 0
    while N*B <= p//16:
        N *= B
        d += 1
    a, s = 31*f//(32*N), p//N
    plan = prior.closable(n,m,2,u,p,f,B,d,a,s)
    assert plan and d == 116 and m < f+1 and 2*f+p <= n
    assert 2*prior.prior.entropy(p,2,m) <= u-3
    assert prior.strict_forest(p,f,2,m) <= n-m-1
    W = 0
    for level in range(d):
        h = B**level
        cut = min(B,(h*a-1)//(h*s))
        W += (N//(B*h))*(h*s*(cut*(cut+1)//2-1)+(B-cut)*(h*a-1))
    assert W == plan['returns']
    return dict(ell=ell, c=6, factor=B, levels=d, block=plan['units_per_return'],
                local=1, strict=2)


if __name__ == '__main__':
    source = Path(__file__).parent.parent / 'p30-25-transfer/transfer.json'
    archive = json.loads(source.read_text())
    old = compare(full(1,3,4))
    assert old['equal'] == archive['nodes_agree'] == 800
    assert old['different'] == archive['nodes_disagree'] == 136
    # In the morning construction fillers belong to the shortest suffix.
    new = compare(full(0,4,6))
    assert new['different'] > 0
    print(json.dumps(dict(submitted=old, shortest_suffix=new, finite=finite()), sort_keys=True, indent=2))
