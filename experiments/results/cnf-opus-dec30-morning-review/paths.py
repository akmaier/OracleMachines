"""Arithmetic and finite checks for the path bound on completed records.

Run python3 -B -m experiments.results.cnf-opus-dec30-morning-review.paths
from the repository root. No large formula is instantiated.
"""
from collections import Counter
from importlib import import_module
from itertools import combinations, product
import json

mid = import_module("experiments.results.cnf-opus-dec30-midnight-review.bounds")


def bound(t, m, D):
    if not t:
        return m
    return (2*t-1)*D*m + ((D-1)*m+3)*t*t.bit_length()


def fresh_limit(budget):
    # Largest p for which even including all signs fits the budget.
    p = 0
    while 2*(p+1)*3**(p+1) <= budget:
        p += 1
    return p


def check(L, D, r, n):
    k, ell, K = 1 << r, (n-1).bit_length(), 4*D*D
    m = 8*ell
    assert n >= 3*ell+1 and m >= max(2*ell, L, r+2, 3) and m+2 < n
    C, B = 4*L*n, 8*L*L*n*n
    assert 2**(m-1) >= C
    # Charge all new records as exceptions, up to n of them.
    assert C-1 > (L-1)*(3*n-1-m)
    assert B > (L-1)*((n-1-m)*C+2*n)
    q = [n//(32*K**k*ell**(k+1))]
    assert q[0] > 0
    u = []
    for _ in range(k):
        t = q[-1]
        T = D*bound(t, m, D)
        u.append(T+r+L)
        q.append((u[-1]+m-2)//(m-1))
        assert t < q[-1] <= K*ell*t
        assert T > m and 1+u[-1]-r-T > L
        assert (q[-1]-1)*(m-1) < u[-1] <= q[-1]*(m-1)
    assert 32*ell*q[-1] <= n and 4*u[-1] <= n
    assert n-u[-1] > m and n//2 >= max(2, L.bit_length())
    required, avail = sum(1+v-r for v in u), u[0]-r
    assert required <= B and (B-required+avail+1).bit_length() <= avail
    return dict(L=L, D=D, r=r, n_bits=n.bit_length(), ell=ell, m=m,
                q_bits=[v.bit_length() for v in q], last_suffix_bits=u[-1].bit_length(),
                all_equal_through=q[0], endpoints_suffice_through=q[1],
                positions_through=fresh_limit(q[1]))


def original_square():
    old = mid.parameters(1, 2, 2, 180, 9)
    T = old["suffixes"][1] - 3
    lo, hi = 0, old["n"]
    while hi-lo > 1:
        t = (lo+hi)//2
        if 2*bound(t, old["m"], 2) <= T:
            lo = t
        else:
            hi = t
    assert 2*bound(lo, old["m"], 2) <= T < 2*bound(lo+1, old["m"], 2)
    assert old["unit_tests"][0] < lo < old["unit_tests"][1]
    return dict(old_positions=old["p"], T2=T, old_first_test=old["unit_tests"][0],
                endpoints_suffice_through=lo, positions_through=fresh_limit(lo))


def old_constant():
    # The two numerical hypotheses in P30-02 section 4 alone are insufficient.
    D, m, q = 1024, 1040, 1040
    assert q >= m and q.bit_length() <= m//8+1 and (D-1)*m <= (D-1)*q
    value = (D*mid.isolated_limit(q, m, D)+2+m-2)//(m-1)
    estimate = 4*(D+1)*q*q
    assert value > estimate
    return dict(next=value, estimate=estimate)


def exposures():
    # The core has the force property. The small example tests only the
    # identity and its drift, without any occupancy hypothesis.
    X = {1, 2, 3}
    rows = [(i,) for i in range(1, 7)] + [(1, -2, -3), (1, 2), (-1, 4, 5),
                                          (-4, 6), (-1, -5, 6), (4, -6)]
    full = set(rows)
    states, counts = {}, Counter()
    for k in range(1, len(rows)+1):
        for block in combinations(rows, k):
            V = mid.morning.support(block)
            if len(V) <= 3:
                continue
            exterior = mid.morning.support(full-set(block))
            forced = set(mid.morning.UP(block).closure([]))
            W = {v for v in X if (v,) in block}
            w, delta = len(W), int(1 in forced-W)
            assert W <= X & forced <= W | {1}
            t = sum(abs(x) > 3 for c in block for x in c)
            s, z = len(X-V), len(V-X-forced)
            states[frozenset(block)] = (s, z, t, forced, V)
            optional = sorted(V-exterior)
            for mask in range(1 << len(optional)):
                E = (V & exterior) | {v for j, v in enumerate(optional) if mask >> j & 1}
                h = len(E)-3
                if h <= 0:
                    continue
                assert V-E <= forced and s+h <= t
                f = len(forced & E)
                assert w+s-z == f-h-delta
                counts["exposures"] += 1
                counts["extra_x"] += delta
                counts["hidden"] += bool(V-E)
                counts["unforced_fresh"] += z > 0
                counts["absent_core"] += s > 0
    for block, (s, z, t, forced, V) in states.items():
        for c in full-block:
            sp, zp, tp, fp, Vp = states[block | {c}]
            assert sp <= s and forced <= fp and t <= tp
            assert zp-z <= len(Vp-V-X)
            counts["inclusions"] += 1
            counts["offset_falls"] += sp-zp < s-z
            counts["offset_rises"] += sp-zp > s-z
    assert all(v > 0 for v in counts.values())
    return counts


def potential():
    # Abstract edges include negative offsets, delta switches and zero charges
    # at branching parents. Child weights are represented by their difference.
    checked = 0
    for B in range(1, 5):
        for centers in combinations(range(-3, 5), 3):
            J = {c-i for c in centers for i in range(B+1)}
            H = {x: sum(j <= x for j in J) for x in range(-4, 5)}
            assert len(J) <= (B+1)*len(centers)
            ends = [(c-delta) for c in centers for delta in (0, 1)]
            for yc, yp, drift in product(ends, ends, range(-6, 7)):
                gain = yp-yc+drift
                if gain < 0:
                    continue
                rhs = H[yp]-H[yc]+max(0, drift)
                assert 0 <= rhs
                if gain <= B:
                    assert gain <= rhs
                checked += 1
    # Worst sum of path-top masses on binary splits, including ties.
    costs = [0, 0]
    for t in range(2, 513):
        costs.append(max(costs[i]+costs[t-i]+i for i in range(1, t//2+1)))
        assert costs[t]+t <= t*t.bit_length()
    return dict(edges=checked, binary_masses=len(costs)-1)


def faces(r):
    # Each compatible pinned context through q1 can differ only at rank 1.
    order = [i ^ (i >> 1) for i in range(2**r)]
    hits, classes = Counter(), Counter()
    for face in product("01*", repeat=r):
        idx = [j for j, v in enumerate(order)
               if all(a in ("*", b) for a, b in zip(face, format(v, f"0{r}b")))]
        hits.update(idx)
        classes[idx[0], idx[-1]] += 1
        for first in (1, 2):
            answers = [first] + [2]*(len(order)-1)
            assert {answers[i] for i in idx} == {answers[idx[0]], answers[idx[-1]]}
    assert set(hits.values()) == {2**r} and sum(hits.values()) == 4**r
    assert sum(classes.values()) == 3**r and len(classes) == 2**r+r*2**(r-1)
    assert max(classes.values()) == classes[0, len(order)-1] == 2**(r-1)
    return dict(r=r, originals=sum(classes.values()), marked_pairs=sum(hits.values()),
                classes=len(classes), max_size=max(classes.values()))


if __name__ == "__main__":
    configs = [(1, 2, 1, 2**80), (1, 2, 2, 2**180), (2, 3, 2, 2**255+7),
               (3, 4, 3, 2**511+1), (6, 7, 4, 2**1024)]
    print(json.dumps(dict(old=original_square(), sizes=[check(*p) for p in configs],
                          controls=exposures(), potential=potential(), old_constant=old_constant(),
                          gray=[faces(r) for r in range(1, 8)]), indent=2, sort_keys=True))
