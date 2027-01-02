"""Count clausal completions and pin projections of fixed connected row sets."""
from collections import Counter
from itertools import combinations, product
import json

from .clausal import connected, criterion
from .audit import check


def covered(models):
    # A pin pattern compatible with all selected completions can pin
    # either nothing or the common sign at each unanimous position.
    return sum((-1)**(k+1) * (1 << sum(len(set(col)) == 1 for col in zip(*group)))
               for k in range(1, len(models)+1) for group in combinations(models,k))


def fixed(n, clauses):
    terminals, yes, other = {}, [], []
    for assignment in product((1,-1), repeat=n):
        oriented = [tuple(x*assignment[abs(x)-1] for x in c) for c in clauses]
        if any(max(c)<0 for c in oriented):
            continue
        rows = [(i,) for i in range(1,n+1)] + oriented
        if criterion(rows) == "one":
            roots = {j for j in range(1,n+1) if all(-j not in c for c in oriented)}
            r, = roots
            assert r not in terminals
            terminals[r] = assignment
            yes.append(assignment)
        else:
            other.append(assignment)
    hits = Counter()
    for pins in product((1,0,-1), repeat=n):
        def meets(group):
            return any(all(p in (0,x) for x,p in zip(m,pins)) for m in group)
        hits[int(meets(yes)) + 2*int(meets(other))] += 1
    total, a, b = map(covered,(yes+other,yes,other))
    assert [hits[i] for i in range(4)] == [3**n-total, total-b, total-a, a+b-total]
    return len(yes), [hits[i] for i in (0,1,3,2)]


def projections():
    ans = {}
    for n in (2,3):
        pool = [tuple(x*s for x,s in zip(sub,sign)) for j in range(2,n+1)
                for sub in combinations(range(1,n+1), j) for sign in product((1,-1),repeat=j)]
        stats = Counter()
        for k in range(1,5):
            for clauses in combinations(pool,k):
                if connected(n, clauses):
                    size, _ = fixed(n,clauses)
                    stats[size] += 1
        ans[n] = dict(stats)
    return ans


def clause(n):
    hits = Counter()
    for pins in product((1,-1,0), repeat=n):
        lo, hi = pins.count(1), n-pins.count(-1)
        hits[int(lo<=1<=hi)+2*int(hi>=2)] += 1
    values = [hits[i] for i in (0,1,3,2)]
    a = (n+2)*2**(n-1)
    assert values == [1,2*n,a-1-2*n,3**n-a]
    if n<=4:
        assert (n,values) == fixed(n,[tuple(range(1,n+1))])
    return values


def strict_positive(k,m):
    """The core x-a-b with k leaves on b, a true. Each additional leaf is
    tested both ways in the smaller examples. Append the core at full masks.
    """
    n = k+3
    for signs in product((1,-1), repeat=k):
        full = n + m
        chain = [(1,) + tuple(range(n+1,n+i+1)) for i in range(1,m+1)]
        rows = [(1,), (2,), (3,)] + [(s*j,) for j,s in enumerate(signs,4)]
        rows += [(-j,) for j in range(n+1, full+1)]
        core = [(1,2), (2,3)] + [(3,j) for j in range(4,n+1)]
        rows += core + chain
        t = len(rows)
        for i in range(2,n+1):
            t = [t, i, sorted({1} | set(range(2,i+1)) | set(range(n+1,full+1)))]
        for row in core:
            t = [t, rows.index(row)+1, list(range(1,full+1))]
        for j in range(full,n,-1):
            mask = [1] + list(range(n+1,j))
            t = [t, j, mask]
            if j>n+1:
                t = [t, rows.index(chain[j-n-2])+1, mask]
        check.check(rows, True, [t,1,""])


if __name__ == "__main__":
    check.work.clear()
    for k in range(3):
        for m in range(1,5):
            strict_positive(k,m)
    print(json.dumps(dict(single={n:clause(n) for n in range(2,11)}, roots=projections(),
                          constructions=check.work), sort_keys=True, indent=2))
