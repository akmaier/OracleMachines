"""Finite accounting checks for the one-clause comparison on completed records.
All theorem bounds and construction checks use integers. Rounded
ratios are only for presentation.
"""
from importlib import import_module
import json

prior = import_module("experiments.results.cnf-opus-dec30-afternoon-review.growth")
ceil = prior.ceil


def steps(B, d, a, s):
    """Sum min(j*h*s,h*a-1) for the joins in the proof, without expanding a tree."""
    assert B >= 2 and d >= 1 and 1 <= s < a
    N = B**d
    c = min(B, (a-1)//s)
    tail = B-c
    per = s*(c*(c+1)//2-1) + tail*a
    return d*(N//B)*per - tail*((N-1)//(B-1))


def blocked(p, f, D, m, j):
    """Sufficient weight bound at the first crossing, including small children."""
    q = p+f
    A = (D-1)*m
    ell = (q-1).bit_length()
    if p == 0:
        visits = 4*q
    else:
        visits = 4*q+p*(1+ell+(1 << j)*ell)+ceil(q*ell, j)
    return ((2*q+1)*D*m + D*m + 2*A + 2*(A+3)*q
            + (A+1)*visits + q)


def strict_forest(p, f, D, m):
    q = p+f
    # Small children, terminals and branches, then entry and permanent drop events.
    return (2*q+2)*D*m + (D-1)*m*(4*q+2*f+1) + 1


def closable(n, m, D, u, p, f, B, d, a, s):
    """A sufficient test using only the actual finite tree counts."""
    assert m < f+1 <= n and f+p < n
    N = B**d
    if not (N <= u-2 and N*a <= f and 0 < N*s <= p and a > s):
        return None
    W = steps(B, d, a, s)
    b, rem = divmod(n-N, W)
    if not (1 <= b <= (D-1)*m and ceil(rem, m-1) <= f-N*a):
        return None
    assert n == N+b*W+rem
    return dict(levels=d, base=B, donors=N, tied_per_donor=a,
                free_per_donor=s, returns=W, units_per_return=b, remainder=rem)


def find_tree(n, m, D, u, p, f):
    # A finite set of sufficient parameter choices, never a necessity test.
    ratio = ceil(f, p)
    for mult in (4, 2, 1, 8, 16):
        B = max(2, ratio*mult)
        d, N = 0, 1
        while N*B <= min(u-2, p//2):
            d, N = d+1, N*B
        if d == 0:
            continue
        a, s = (7*f)//(8*N), p//N
        c = closable(n, m, D, u, p, f, B, d, a, s)
        if c:
            return c


def range_test(ell, D=2, L=1):
    """Compare strictly sufficient bounds with p below the earlier isolated cutoff."""
    n = 1 << ell
    m = 8*ell
    v = n//(32*(4*D*D)**4*ell**5)
    u = D*prior.prior.prior.bound(v, m, D)+2+L
    p = v//8
    assert 0 < p < prior.plan(u, m)['local']
    # Isolates alone are below the first threshold, even locally.
    assert D*prior.entropy(p, D, m) <= u-2-L
    ceiling = ceil(n, m-2)+2
    def obstruction(f):
        return min((blocked(p, f, D, m, j), j)
                   for j in range(1, (n//p).bit_length()+1))
    low, high = m+1, ceiling-p
    assert obstruction(low)[0] <= n-m-1 < obstruction(high)[0]
    while low+1 < high:
        mid = (low+high)//2
        if obstruction(mid)[0] <= n-m-1:
            low = mid
        else:
            high = mid
    H, j = obstruction(low)
    assert H <= n-m-1
    # The minimum over this fixed set of increasing bounds is nondecreasing.
    assert p+low*2 <= n and low > 3*p
    example = None
    for part in range(1, 101):
        f = (ceiling-p-1)*part//100
        plan = find_tree(n, m, D, u, p, f)
        if plan:
            assert low < f and 2*f+p <= n
            example = dict(f=f, p=p, q=p+f, percent=part,
                           smaller_than_old=round(ceiling/(f+p), 4),
                           strict_excluded=(strict_forest(p, f, D, m) <= n-m-1),
                           **plan)
            break
    assert example
    return dict(ell=ell, D=D, L=L, isolated=p, first_suffix=u, old_ceiling=ceiling,
                excluded_f=low, exponent=j, excluded_weight=H, all_one=example)


def formula_checks():
    cases = 0
    for B in range(2, 13):
        for d in range(1, 6):
            for a in range(2, 22):
                for s in range(1, a):
                    W = 0
                    end = a+s
                    for l in range(d):
                        h = B**l
                        for j in range(2, B+1):
                            start = j*h*a
                            assert start > end
                            width = min(j*h*s, h*a-1)
                            end = start+width
                            W += B**(d-1-l)*width
                    assert W == steps(B, d, a, s)
                    cases += 1
    return cases


if __name__ == "__main__":
    sizes = [range_test(e) for e in (180, 240, 512, 1024, 2048)]
    sizes += [range_test(512, 3, 2), range_test(1024, 4, 3)]
    print(json.dumps(dict(formula_examples=formula_checks(), bounds=sizes,
                          profiles=[prior.prior.profiles(r) for r in range(1, 7)]),
                     indent=2, sort_keys=True))
