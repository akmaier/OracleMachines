"""Completed layout certificates for the two copies of a residual clause.

Verify every exposed table by reducing actual unit rows, checking disjoint
residuals and counting free coordinates. No model search is involved.
"""
from collections import Counter
from importlib import import_module
from itertools import product
import json

prior = import_module("experiments.results.cnf-opus-jan01-afternoon-review.trees")
audit = import_module("experiments.results.cnf-opus-jan01-noon-review.prefix")


def case(s, free, m, varied=False, tiny=False):
    if tiny:
        p, g = 8, 2
        core = {(1,-3)} | {(i,i+1) for i in range(2,p+1)}
        core |= {(i,) for i in range(1,p+2)}
        anchors = ((3,4), (5,6))
    else:
        p, g = 44*s+17+len(free), 10*s+4
        A, B, Z, cells, model, pair = prior.instance(s, set(), free)
        core = {c for c in cells if all(abs(x) <= p+1 for x in c)}
        anchors = pair(A,g)
        assert len(core) == p+1 + 2*(p-1) + (5*s+1)*(4+4*g+4*s)
    r = m-g+1
    assert 1 <= r < m
    fresh = list(range(p+2,p+2+m))
    chain = [(1,*fresh[:i]) for i in range(1,m+1)]
    units = {((v if varied and i < r and i%2==0 else -v),)
             for i,v in enumerate(fresh)}
    extra = set()
    if varied:
        # Positive and negative private occurrences, repeated widths,
        # and a second row on all inner positions.
        extra = {(1,-v) for v in fresh[:r]} | {(1,*[-v for v in fresh[:r]])}
    return sorted(core | set(chain) | units | extra), anchors, chain, r


def layout(rows, anchors, chain, r):
    # Events are leaf indices or joins with a list of positions to hide.
    units = {abs(c[0]):c for c in rows if len(c)==1}
    fresh = chain[-1][1:]
    P = set(units) - set(chain[-1])
    A, B = [set(map(abs,c)) for c in anchors]
    assert A.isdisjoint(B) and len(A)==len(B) and A|B <= P
    rest = sorted(P-A-B)
    assert len(rest)//2 > r
    events = []
    left = set(rows)
    index = {c:i for i,c in enumerate(rows)}

    def leaf(c):
        left.remove(c)
        events.append(index[c])

    def append(c, hide=()):
        leaf(c)
        events.append(hide)

    leaf(chain[-1])
    for j in range(len(fresh)-1, r-1, -1):
        append(units[fresh[j]], (fresh[j],))
        if j>r:
            append(chain[j-1])
    for side, opposite in enumerate((B,A)):
        if side:
            leaf(chain[r-1])
        append(anchors[side])
        for v in sorted(opposite)+rest[side::2]:
            append(units[v])
    events.append(())
    for c in sorted(left):
        if len(c)>1 and any(abs(x)==2 for x in c):
            assert any(units[abs(x)]==(x,) and abs(x) in P for x in c)
            append(c)
    append((1,), (2,))
    for c in sorted(left):
        if len(c)>1:
            append(c)
    for v in fresh[1:r]:
        append(units[v], (v,))
    append(units[fresh[0]], None)
    assert not left
    return events


def verify(rows, events, full=False):
    assert len(set(rows)) == len(rows)
    degrees = Counter(abs(x) for c in rows for x in c)
    seen, signatures, stack = set(), {}, []
    for e in events:
        if isinstance(e,int):
            assert 0 <= e < len(rows) and e not in seen
            seen.add(e)
            c = rows[e]
            support = set(map(abs,c))
            assert len(support)==len(c)
            counts = Counter(support)
            u, clauses = ({c[0]},set()) if len(c)==1 else (set(),{c})
            E = support
            tree = e+1
        else:
            d, v, b, y, R = stack.pop()
            counts, u, clauses, x, L = stack.pop()
            counts.update(d)
            u.update(v)
            clauses.update(b)
            if e is None:
                E = set()
            else:
                assert set(e) <= x|y
                E = (x|y)-set(e)
            tree = [L,R,sorted(E) if E else ""] if full else None
        # Hidden coordinates are final, with their own model units inside.
        forced = set(map(abs,u))
        assert len(forced)==len(u)
        assert all(counts[v]==degrees[v] and v in forced for v in counts.keys()-E)
        residual = {tuple(x for x in c if -x not in u) for c in clauses if u.isdisjoint(c)}
        variables = [abs(x) for c in residual for x in c]
        assert all(len(c)>=2 for c in residual)
        assert len(set(variables))==len(variables) and set(variables)<=E-forced
        signature = (len(forced & E), tuple(sorted(map(len,residual))),
                     len(E-forced)-len(variables))
        assert signatures.setdefault(len(E),signature)==signature
        stack.append((counts,u,residual,E,tree))
    assert len(stack)==1 and seen==set(range(len(rows))) and len(events)==2*len(rows)-1
    counts, u, residual, E, tree = stack.pop()
    assert counts==degrees and not residual and not E and len(u)==len(degrees)
    if full:
        audit.check(rows,True,tree)
    return signatures


def run():
    report = []
    audit.work.clear()
    for varied in (False,True):
        rows, anchors, chain, r = case(0,(),2,varied,tiny=True)
        verify(rows,layout(rows,anchors,chain,r),full=True)
    for s, f in [(1,1),(1,2),(1,3),(2,2),(3,1),(4,1)]:
        p, g = 44*s+17+f, 10*s+4
        lo, hi = 2*g-1, p//2-2
        stats = Counter()
        for m in range(lo,hi+1):
            for varied in (False,True):
                common = None
                for free in product((-1,1), repeat=f):
                    rows, anchors, chain, r = case(s,free,m,varied)
                    events = layout(rows,anchors,chain,r)
                    tables = verify(rows,events)
                    if common is None:
                        common = tables
                    assert tables == common
                    assert max(tables)==p+r+1
                    stats.update(trees=1, nodes=len(events))
        report.append(dict(s=s,f=f,p=p,G=g,first=lo,last=hi,upper_from=p+g,**stats))
    return dict(examples=report,partial_replay=dict(audit.work),
                total_trees=sum(c["trees"] for c in report),
                total_nodes=sum(c["nodes"] for c in report))


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
