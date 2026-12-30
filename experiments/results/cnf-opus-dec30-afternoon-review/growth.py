"""Exact integer checks. See the December 30 afternoon proof for the asymptotics."""
from importlib import import_module
import json

prior = import_module("experiments.results.cnf-opus-dec30-noon-review.bounds")
ceil = prior.ceil


def plan(u, m):
    # At each doubling 2h, h-1 unary steps are available per block.
    # Omit the very last one to reserve an arity for the anchor.
    Q = 8
    while True:
        W = Q * (Q.bit_length()-3) // 2
        if Q + m*W >= u:
            break
        Q *= 2
    b, rem = divmod(u-Q, W)
    assert 1 <= b <= m and rem < W
    pads = ceil(rem, m-1)
    return dict(Q=Q, steps=W, block=b, remainder=rem, local=Q+pads)


def strict(I, D, m):
    if not I:
        return m
    return (2*I-1)*D*m + 4*I*(D-1)*m + 1


def entropy(I, D, m):
    if not I:
        return m
    return (2*I-1)*D*m + ((D-1)*m+3)*(I+ceil(I*I.bit_length(), 2))


def check(L, D, r, n):
    prior.check(L, D, r, n)
    ell = (n-1).bit_length()
    m = 8*ell
    k = 1 << r
    q = n//(32*(4*D*D)**k*ell**(k+1))
    out = []
    for i in range(k):
        previous = q
        T = D*prior.prior.bound(q, m, D)
        u = T+r+L
        q = ceil(u, m-1)
        p = plan(u, m)
        Q = p['Q']
        h = Q
        actual = 0
        while h > 1:
            actual += Q//h*(h//2-1)
            h //= 2
        assert actual-1 == p['steps']
        assert Q <= u-r and Q+p['steps']*p['block']+p['remainder'] == u
        # The very same isolated test accepts locally and fails strictly.
        gap = D*strict(p['local'], D, m) <= T
        sparse = ceil(u, m-2)+m+1
        if i+1 < k:
            nxt = D*prior.prior.bound(q, m, D)
            # If p isolated markers are insufficient and 4 I <= 7 p,
            # the entropy obstruction excludes every later mark.
            assert D*entropy(7*(sparse-1)//4, D, m) <= nxt
            assert 7*sparse//4 < n
            if (L, D) == (1, 2):
                size = 4*(u+1)
                assert size + nxt + 1 < n and 2*(6*size+(m+6)*(size//128)+1) <= nxt
                assert 2*(6*(3*(u+1)+1)+m+5) <= nxt
        row = dict(strict=q, local=p['local'], separated=gap, sparse=sparse)
        if n == 2**180:
            row.update(p, suffix=u, stars_low=previous//2,
                       stars_high=3*(u+1))
            assert 2*row['stars_low'] < n
            assert D*prior.prior.bound(2*row['stars_low'], m, D) <= T
        out.append(row)
    assert 4*u <= n
    return dict(L=L, D=D, r=r, ell=ell, ranks=out)


if __name__ == "__main__":
    configs = [(1, 2, 2, 2**180), (1, 2, 2, 2**240), (1, 2, 2, 3**120),
               (3, 2, 2, 2**200), (2, 3, 2, 5**100), (1, 2, 3, 2**1024),
               (2, 4, 1, 10**40), (1, 2, 1, 2**80+12345), (6, 7, 4, 2**1024)]
    results = [check(*args) for args in configs]
    print(json.dumps(dict(sizes=results, profiles=[prior.profiles(i) for i in range(1, 7)]),
                     indent=2, sort_keys=True))
