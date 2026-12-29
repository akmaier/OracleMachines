"""Integer checks for the context-size obstruction, plus small table controls.

The large sets of records are specified by counts, never materialized.
Run python3 -B -m experiments.results.cnf-opus-dec30-midnight-review.bounds
from the repository root.
"""
from importlib import import_module
from itertools import product
import json

prior = import_module("experiments.results.cnf-opus-dec29-afternoon-review.responses")
morning = prior.morning


def harmonic(q):
    """Sum floor(q/h) without looping over a potentially giant q.

    Only used on manageable q. For large q the construction uses an
    elementary upper bound, since grouped quotients can still be huge.
    """
    s, h = 0, 1
    while h <= q:
        d = q // h
        end = q // d
        s += d * (end-h+1)
        h = end+1
    return s


def upper(q):
    # For 2^j <= h < 2^(j+1) the sum of q/h is at most q.
    return q * q.bit_length()


def windows(p, m, D):
    h = D*m
    last = -1
    for _ in range(p):
        a = h + 2*p + 2
        assert h+p+1 < a+1-p
        assert h > last
        last, h = h, D*(a-1)
    assert h == D**(p+1)*m + (2*p+1)*D*((D**p-1)//(D-1))
    return h


def isolated_limit(q, m, D):
    assert q >= 1
    return 2*q*D*m + (q+(D-1)*m)*upper(q)


def parameters(L, D, r, exponent, denominator):
    """n = D^exponent and c = 1/denominator, with exact integer floors."""
    k = 2**r
    assert L >= 1 and D >= 2 and r >= 1 and denominator > 2**(k-1)
    n = D**exponent
    p = exponent // denominator
    ell = (n-1).bit_length()
    m = 8*ell
    assert n >= 3*ell+1 and m >= max(2*ell, L, r+2, 3) and m+2 < n
    assert (1 << (m-1)) >= 4*L*n
    lengths, tests = [], []
    limit = windows(p, m, D)
    for i in range(k):
        u = limit+r+L
        q = (u+m-2)//(m-1)
        assert 1+u-r-limit > L
        assert (tests[-1] if i else p) < q <= u and (q-1)*(m-1) < u <= q*(m-1)
        lengths.append(u)
        tests.append(q)
        if i+1 < k:
            limit = D*isolated_limit(q, m, D)
    assert 2*lengths[-1] <= n and n-lengths[-1] > m and tests[-1] < n
    assert (n//2) >= L.bit_length() and n//2 >= 2
    extra = max(3**(p+1), tests[-1])
    C, B = 4*L*n, 8*L*L*n*n
    assert C-1 > (L-1)*(2*n-1-m+extra)
    assert B > (L-1)*((n-1-m)*C+n+extra)
    required = sum(1+u-r for u in lengths)
    available = lengths[0]-r
    assert required <= B and (B-required+1+available).bit_length() <= available
    return dict(L=L, D=D, r=r, n=n, m=m, p=p, denominator=denominator,
                suffixes=lengths, unit_tests=tests, intermediate=C, full=B)


def controls():
    # The first block omits x=1 and is above core arity n=3. Fresh
    # variables 4,5 are shared with exterior units, hence still free.
    high = [(1,), (2,), (1, 2, 3), (-1, 4, 5)]
    xs = [2, 3, 4, 5]
    table = morning.tab(high, xs)
    assert table[len(table)//2] == (2,)
    forced = len(table[len(table)//2])
    assert forced == 2+1-2 < 2+1
    # At lower arity, every conflict due to the context is repeated
    # over all exposed core positions. Vary signs and the fresh support.
    checks = 0
    for free in range(1, 5):
        for fresh in range(1, 4):
            core = list(range(2, 2+free))
            new = list(range(2+free, 2+free+fresh))
            for signs in product((-1, 1), repeat=fresh):
                if 1 not in signs:
                    continue
                context = (-1,) + tuple(x*s for x, s in zip(new, signs))
                block = [(1,), (1, *core), context]
                up = morning.UP(block)
                failures = 0
                for mark in product((-1, 1), repeat=free+fresh):
                    pins = [v*s for v, s in zip(core+new, mark)]
                    failures += up.closure(pins) is None
                assert failures == 2**free
                checks += 1
    for q in range(1, 257):
        assert sum(q//h for h in range(1, q+1)) == harmonic(q) <= upper(q)
    return dict(high_forces=forced, core_units=2, fresh=2, hidden_checks=checks,
                divisor_sums=256, gap_trees=gap_controls())


def gap_controls():
    # The forced interfaces skip consecutive occupied widths 4,5 at once.
    counts = []
    for spoke in [(1, 3), (-1, 3)]:
        rows = [(i,) for i in range(1, 8)] + [
            (1, -2), spoke, (1, -4, -5, 6), (1, 4, 5, 6, 7), (-1, 5)]
        tree = ((((2, 8, "1"), 1, "1"), 3, "123"), 9, "123")
        for i, exposure in enumerate(("124", "145", "123456", "134567"), 4):
            tree = tree, i, exposure
        for i in range(10, 13):
            tree = tree, i, "134567" if i < 12 else ""
        report = prior.replay(rows, tree)
        assert not report["strict"]
        counts.append(report["partial_inputs"])
    return counts


if __name__ == "__main__":
    cases = [(1, 2, 1, 60, 3), (3, 3, 1, 30, 3), (3, 2, 2, 180, 9),
             (2, 3, 2, 144, 9), (1, 2, 3, 1024, 129)]
    data = dict(parameters=[parameters(*c) for c in cases], controls=controls(),
                projected=[prior.face_profiles(i) for i in range(1, 9)])
    print(json.dumps(data, sort_keys=True, indent=2))
